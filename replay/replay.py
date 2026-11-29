"""Re-run the trading replay from the declared designs and the course price files.

    python replay/replay.py                every run: 40 learner draws on JPM, 20 on the others
    python replay/replay.py --only jpm     the assignment's stock only, for a quicker check
    python replay/replay.py --workers 8    use eight processes
    python replay/replay.py --seeds 13     one learner draw, as in the submitted paper

One draw of the learner is mostly noise, so each design is run with many learner seeds,
1 to 40 on JPM with fixed labels and 1 to 20 in the other runs, and its replay path is the
mean of its daily returns over the draws. Every statistic is computed from these mean paths,
and its interval resamples both the draws and the students (METHODS.md 5.7). The full run is
about 230,000 backtests, roughly 15 CPU-hours; --only jpm is about 60,000.

This script was written from METHODS.md (Section 5 and Appendix B). It does not
copy the authors' pipeline. It writes replay/replay_results.json. It then compares
every replay value that paper_data.json holds, and recomputes every printed number
and counted claim from the re-run values. Progress goes to the console and to
replay/replay.log.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import copy
import json
import logging
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PRICES = HERE / "prices"
DESIGNS_FILE = HERE / "designs.json"
RESULTS_FILE = HERE / "replay_results.json"
LOG_FILE = HERE / "replay.log"
PAPER_DATA = ROOT / "paper_data.json"

TRAIN = (pd.Timestamp("2008-01-01"), pd.Timestamp("2009-12-31"))
TEST = (pd.Timestamp("2010-01-01"), pd.Timestamp("2011-12-31"))
WARMUP_DAYS = 90
HORIZON = 10
MOVE = 0.02
IMPACT = 0.005
QUANTILES = (0.376, 0.610)
TREES = 20
LEAF_ROWS = 5
SPLIT_TRIES = 10
SEED = 13
DEFAULT_SEEDS = "1-20"
# The precision rule added seeds 21 to 40 for JPM with fixed labels (METHODS.md 5.11, step 18).
JPM_SEEDS = "1-40"
RESAMPLE_DRAWS = [13, 1]
RESAMPLE_POOLED = [13, 2]
SHARES = 1000
START_CASH = 100_000
BOOTSTRAP = 500
CROWD_SIZES = (1, 2, 5, 10, 25, 50, 100, 200, 400)
CROWD_DRAWS = 200
TERMS = ["Spring_2022", "Summer_2022", "Fall_2022", "Spring_2023", "Summer_2023",
         "Fall_2023", "Spring_2024", "Summer_2024", "Fall_2024", "Spring_2025",
         "Summer_2025", "Fall_2025", "Spring_2026", "Summer_2026"]
EARLY = ["Spring_2022", "Summer_2022", "Fall_2022"]
LATE = ["Spring_2026", "Summer_2026"]
OTHER_STOCKS = ["AAPL", "MSFT", "XOM", "JNJ", "WMT"]
SPRING = ("Spring_2022", "Spring_2026")
STATS = ("ensemble_sharpe", "mean_pairwise_correlation", "inverse_simpson")

log = logging.getLogger("replay")


# ---------------------------------------------------------------------------
# prices (METHODS.md 5.1 and 5.11, steps 1 and 2)

def read_prices(symbol: str) -> pd.DataFrame:
    return pd.read_csv(PRICES / f"{symbol}.csv", index_col="Date", parse_dates=True,
                       na_values=["nan"]).sort_index()


def price_frame(symbol: str) -> pd.DataFrame:
    spy = read_prices("SPY").index
    window = spy[(spy >= TRAIN[0]) & (spy <= TEST[1])]
    calendar = spy[spy < TRAIN[0]][-WARMUP_DAYS:].append(window)
    raw = read_prices(symbol).reindex(calendar).ffill().bfill()
    factor = raw["Adj Close"] / raw["Close"]
    frame = pd.DataFrame(index=raw.index)
    frame["close"] = raw["Adj Close"]
    frame["open"] = raw["Open"] * factor
    frame["high"] = raw["High"] * factor
    frame["low"] = raw["Low"] * factor
    frame["volume"] = raw["Volume"] / factor.replace(0, np.nan)
    return frame.ffill().bfill()


# ---------------------------------------------------------------------------
# indicators (METHODS.md Appendix B)

def sma(x, n):
    return x.rolling(n, min_periods=1).mean()


def ema(x, n):
    return x.ewm(span=n, adjust=False).mean()


def wma(x, n):
    weights = np.arange(1, n + 1, dtype=float)
    return x.rolling(n, min_periods=1).apply(
        lambda w: float(np.dot(w, weights[-len(w):]) / weights[-len(w):].sum()), raw=True)


def rolling_sd(x, n):
    return x.rolling(n, min_periods=1).std()


def nonzero(x):
    return x.replace(0, np.nan)


def true_range(f):
    previous = f["close"].shift(1)
    return pd.concat([f["high"] - f["low"], (f["high"] - previous).abs(),
                      (f["low"] - previous).abs()], axis=1).max(axis=1)


def typical(f):
    return (f["high"] + f["low"] + f["close"]) / 3


def bollinger(f, n=20):
    c = f["close"]
    sd = nonzero(rolling_sd(c, n))
    return (c - (sma(c, n) - 2 * sd)) / (4 * sd)


def price_over_sma(f, n=20):
    return f["close"] / sma(f["close"], n) - 1.0


def price_over_ema(f, n=20):
    return f["close"] / ema(f["close"], n) - 1.0


def price_over_wma(f, n=20):
    return f["close"] / wma(f["close"], n) - 1.0


def dema(f, n=20):
    e = ema(f["close"], n)
    return f["close"] / (2 * e - ema(e, n)) - 1.0


def tema(f, n=20):
    e = ema(f["close"], n)
    return f["close"] / (3 * e - 3 * ema(e, n) + ema(ema(e, n), n)) - 1.0


def rsi(f, n=14):
    change = f["close"].diff()
    gains = ema(change.clip(lower=0), n)
    losses = nonzero(ema(-change.clip(upper=0), n))
    return 100 - 100 / (1 + gains / losses)


def momentum(f, n=10):
    return f["close"] / f["close"].shift(n) - 1.0


def roc(f, n=12):
    return (f["close"] / f["close"].shift(n) - 1.0) * 100


def stochastic(f, n=14):
    low = f["low"].rolling(n, min_periods=1).min()
    high = f["high"].rolling(n, min_periods=1).max()
    return 100 * (f["close"] - low) / nonzero(high - low)


def ppo(f, fast=12, slow=26):
    e_fast, e_slow = ema(f["close"], fast), ema(f["close"], slow)
    return 100 * (e_fast - e_slow) / nonzero(e_slow)


def cci(f, n=20):
    tp = typical(f)
    average = sma(tp, n)
    gap = nonzero((tp - average).abs().rolling(n, min_periods=1).mean())
    return (tp - average) / (0.015 * gap)


def macd(f, fast=12, slow=26, signal=9):
    line = ema(f["close"], fast) - ema(f["close"], slow)
    return line - ema(line, signal)


def mfi(f, n=14):
    tp = typical(f)
    flow = tp * f["volume"]
    rising = flow.where(tp.diff() > 0, 0.0).rolling(n, min_periods=1).sum()
    falling = nonzero(flow.where(tp.diff() < 0, 0.0).rolling(n, min_periods=1).sum())
    return 100 - 100 / (1 + rising / falling)


def obv(f):
    return (np.sign(f["close"].diff()).fillna(0) * f["volume"]).cumsum()


def tsi(f, long=25, short=13):
    change = f["close"].diff()
    return 100 * ema(ema(change, long), short) / nonzero(ema(ema(change.abs(), long), short))


def atr(f, n=14):
    return ema(true_range(f), n) / f["close"]


def adx(f, n=14):
    up, down = f["high"].diff(), -f["low"].diff()
    plus = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=f.index)
    minus = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=f.index)
    range_average = nonzero(ema(true_range(f), n))
    plus_di = 100 * ema(plus, n) / range_average
    minus_di = 100 * ema(minus, n) / range_average
    dx = 100 * (plus_di - minus_di).abs() / nonzero(plus_di + minus_di)
    return ema(dx, n)


def williams_r(f, n=14):
    high = f["high"].rolling(n, min_periods=1).max()
    low = f["low"].rolling(n, min_periods=1).min()
    return -100 * (high - f["close"]) / nonzero(high - low)


def aroon(f, n=25):
    up = f["high"].rolling(n, min_periods=1).apply(
        lambda w: float(np.argmax(w)) / len(w), raw=True)
    down = f["low"].rolling(n, min_periods=1).apply(
        lambda w: float(np.argmin(w)) / len(w), raw=True)
    return 100 * (up - down)


def cmf(f, n=20):
    span = nonzero(f["high"] - f["low"])
    flow_volume = ((f["close"] - f["low"]) - (f["high"] - f["close"])) / span * f["volume"]
    return (flow_volume.rolling(n, min_periods=1).sum()
            / nonzero(f["volume"].rolling(n, min_periods=1).sum()))


def bop(f):
    return (f["close"] - f["open"]) / nonzero(f["high"] - f["low"])


def vwap(f, n=20):
    weighted = (typical(f) * f["volume"]).rolling(n, min_periods=1).sum()
    return f["close"] / (weighted / nonzero(f["volume"].rolling(n, min_periods=1).sum())) - 1


def volume_ratio(f, n=20):
    return f["volume"] / nonzero(sma(f["volume"], n)) - 1


def ad_line(f):
    span = nonzero(f["high"] - f["low"])
    return (((f["close"] - f["low"]) - (f["high"] - f["close"])) / span * f["volume"]).cumsum()


def zscore(f, n=20):
    c = f["close"]
    return (c - sma(c, n)) / nonzero(rolling_sd(c, n))


def trix(f, n=15):
    return 100 * ema(ema(ema(f["close"], n), n), n).pct_change()


def hma(f, n=20):
    inner = 2 * wma(f["close"], max(n // 2, 1)) - wma(f["close"], n)
    return f["close"] / wma(inner, max(int(np.sqrt(n)), 1)) - 1


def ichimoku(f, conversion=9, base=26):
    def midpoint(k):
        return (f["high"].rolling(k, min_periods=1).max()
                + f["low"].rolling(k, min_periods=1).min()) / 2
    return (midpoint(conversion) - midpoint(base)) / f["close"]


def force_index(f, n=13):
    return ema(f["close"].diff() * f["volume"], n)


def eom(f, n=14):
    span = nonzero(f["high"] - f["low"])
    move = ((f["high"] + f["low"]) / 2).diff() * span / nonzero(f["volume"])
    return sma(move, n)


def dpo(f, n=20):
    return f["close"] - sma(f["close"], n).shift(n // 2 + 1)


def cmo(f, n=14):
    change = f["close"].diff()
    up = change.clip(lower=0).rolling(n, min_periods=1).sum()
    down = (-change.clip(upper=0)).rolling(n, min_periods=1).sum()
    return 100 * (up - down) / nonzero(up + down)


INDICATORS = {
    "ad_line": ad_line, "adx": adx, "aroon": aroon, "atr": atr, "bollinger": bollinger,
    "bop": bop, "cci": cci, "cmf": cmf, "cmo": cmo, "dema": dema, "dpo": dpo,
    "ema": price_over_ema, "eom": eom, "force_index": force_index, "hma": hma,
    "ichimoku": ichimoku, "macd": macd, "mfi": mfi, "momentum": momentum,
    "moving_average_generic": price_over_sma, "obv": obv, "ppo": ppo, "roc": roc,
    "rsi": rsi, "sma": price_over_sma, "stochastic": stochastic, "tema": tema, "trix": trix,
    "tsi": tsi, "volume_ratio": volume_ratio, "vwap": vwap, "williams_r": williams_r,
    "wma": price_over_wma, "zscore": zscore,
}


# ---------------------------------------------------------------------------
# bag of random trees (METHODS.md 5.4 and 5.11, steps 6 to 8)

def majority(labels: np.ndarray) -> float:
    values, counts = np.unique(labels, return_counts=True)
    return float(values[np.argmax(counts)])


def grow(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, nodes: list) -> int:
    """Append the subtree for these rows to `nodes` and return its root's position."""
    here = len(nodes)
    if x.shape[0] <= LEAF_ROWS or np.all(y == y[0]):
        nodes.append(("leaf", majority(y)))
        return here
    for _ in range(SPLIT_TRIES):
        feature = int(rng.integers(x.shape[1]))
        pair = rng.choice(x.shape[0], size=2, replace=False)
        split = float(np.mean(x[pair, feature]))
        left = x[:, feature] <= split
        if left.any() and not left.all():
            break
    else:
        nodes.append(("leaf", majority(y)))
        return here
    nodes.append(None)
    left_root = grow(x[left], y[left], rng, nodes)
    right_root = grow(x[~left], y[~left], rng, nodes)
    nodes[here] = ("split", feature, split, left_root, right_root)
    return here


def predict_tree(nodes: list, x: np.ndarray) -> np.ndarray:
    out = np.empty(x.shape[0])
    for row in range(x.shape[0]):
        node = nodes[0]
        while node[0] == "split":
            _, feature, split, left_root, right_root = node
            node = nodes[left_root] if x[row, feature] <= split else nodes[right_root]
        out[row] = node[1]
    return out


def fit_and_predict(x_train, y_train, x_test, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = x_train.shape[0]
    votes = []
    for _ in range(TREES):
        rows = rng.integers(0, n, size=n)
        nodes: list = []
        grow(x_train[rows], y_train[rows], rng, nodes)
        votes.append(predict_tree(nodes, x_test))
    votes = np.stack(votes)
    labels = np.array([-1.0, 0.0, 1.0])
    tally = np.stack([(votes == label).sum(axis=0) for label in labels])
    return labels[tally.argmax(axis=0)]


# ---------------------------------------------------------------------------
# one design (METHODS.md 5.2, 5.3, 5.5 and 5.11, steps 3 to 9)

def design_returns(design: tuple, frame: pd.DataFrame, cache: dict, seed: int,
                   labels: str) -> np.ndarray | None:
    keys = [key for key in design if key in INDICATORS]
    if not keys:
        return None
    columns = []
    for key in keys:
        if key not in cache:
            values = INDICATORS[key](frame).replace([np.inf, -np.inf], np.nan)
            cache[key] = values.ffill().bfill().fillna(0.0)
        columns.append(cache[key])
    features = pd.concat(columns, axis=1, keys=keys)

    dates = features.index
    train = (dates >= TRAIN[0]) & (dates <= TRAIN[1])
    test = (dates >= TEST[0]) & (dates <= TEST[1])
    mean = features[train].mean()
    sd = features[train].std().replace(0, 1.0)
    scaled = ((features - mean) / sd).to_numpy()

    close = frame["close"]
    forward = close.shift(-HORIZON) / close - 1.0
    end = pd.Series(dates, index=dates).shift(-HORIZON)
    eligible = train & end.notna() & (end <= TRAIN[1]) & np.isfinite(forward)
    if labels == "quantile":
        low, high = np.quantile(forward[eligible], QUANTILES)
        target = np.where(forward > high, 1.0, np.where(forward < low, -1.0, 0.0))
    else:
        threshold = MOVE + IMPACT
        target = np.where(forward > threshold, 1.0, np.where(forward < -threshold, -1.0, 0.0))

    eligible = np.asarray(eligible)
    signal = fit_and_predict(scaled[eligible], target[eligible], scaled[test], seed)

    prices = close[test]
    position = pd.Series(signal * SHARES, index=prices.index)
    trades = position.diff().fillna(position.iloc[0])
    cash = START_CASH + (-(trades * prices)).cumsum()
    value = cash + trades.cumsum() * prices
    return value.pct_change().fillna(0.0).to_numpy()


def _run_chunk(job: tuple) -> list:
    designs, symbol, seed, labels = job
    frame = price_frame(symbol)
    cache: dict = {}
    return [(design, design_returns(design, frame, cache, seed, labels)) for design in designs]


def run_draws(designs: list, symbol: str, seeds: list[int], labels: str,
              workers: int) -> np.ndarray:
    """Backtest every design with every learner seed: an array [draws, designs, days].

    NaN marks a path that is not usable (Section 5.11, step 10). The result does not
    depend on the number of workers.
    """
    size = max(1, math.ceil(len(designs) / max(workers, 1)))
    jobs = [(designs[i:i + size], symbol, seed, labels)
            for seed in seeds for i in range(0, len(designs), size)]
    length = len(price_frame(symbol).loc[TEST[0]:TEST[1]])
    paths = np.full((len(seeds), len(designs), length), np.nan)
    row = {design: i for i, design in enumerate(designs)}
    draw = {seed: k for k, seed in enumerate(seeds)}
    chunks = math.ceil(len(designs) / size)
    started = time.time()

    def store(number: int, job: tuple, chunk: list) -> None:
        for design, returns in chunk:
            if returns is not None and len(returns) == length and np.isfinite(returns).all():
                paths[draw[job[2]], row[design]] = returns
        if (number + 1) % chunks == 0:
            done = (number + 1) // chunks
            elapsed = time.time() - started
            log.info("  %s %s labels, seed %3d: draw %d of %d, %d usable designs, "
                     "%.0f s so far, about %.0f s left", symbol, labels, job[2], done,
                     len(seeds), int(np.isfinite(paths[draw[job[2]]]).all(axis=1).sum()),
                     elapsed, elapsed / done * (len(seeds) - done))

    if workers <= 1:
        for number, job in enumerate(jobs):
            store(number, job, _run_chunk(job))
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            for number, (job, chunk) in enumerate(zip(jobs, pool.map(_run_chunk, jobs))):
                store(number, job, chunk)
    return paths


class DrawPaths:
    """One run's paths over the learner draws (Section 5.11, step 16)."""

    def __init__(self, paths: np.ndarray):
        self.usable = np.isfinite(paths).all(axis=2).astype(float)
        self.filled = np.where(self.usable[..., None] > 0, paths, 0.0)
        self.count = paths.shape[0]

    def mean(self, weights) -> np.ndarray:
        """Each design's mean path over the weighted draws in which it is usable."""
        weights = np.asarray(weights, dtype=float)
        total = np.tensordot(weights, self.filled, axes=1)
        count = weights @ self.usable
        out = np.full_like(total, np.nan)
        ok = count > 0
        out[ok] = total[ok] / count[ok, None]
        return out

    def draw(self, k: int) -> np.ndarray:
        """Draw k alone, with NaN where its path is not usable."""
        return np.where(self.usable[k][:, None] > 0, self.filled[k], np.nan)


def parse_seeds(text: str) -> list[int]:
    """'1-20', '13' or '1-10,13' -> a sorted list without duplicates."""
    seeds: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if "-" in part:
            low, high = (int(x) for x in part.split("-", 1))
            if low > high:
                raise ValueError(f"empty seed range {part!r}")
            seeds.update(range(low, high + 1))
        elif part:
            seeds.add(int(part))
    if not seeds:
        raise ValueError("no seeds given")
    return sorted(seeds)


def draw_counts(draws: int) -> np.ndarray:
    """Replicate b's resample of the draws, as counts per draw (METHODS.md 5.11, step 17)."""
    picks = np.random.default_rng(RESAMPLE_DRAWS).integers(0, draws, size=(BOOTSTRAP, draws))
    return np.stack([np.bincount(p, minlength=draws) for p in picks]).astype(float)


# ---------------------------------------------------------------------------
# cohort statistics (METHODS.md 5.6 to 5.8 and 5.11, steps 11 to 18)

def sharpe(series: np.ndarray) -> float:
    sd = series.std()
    return float(np.sqrt(252) * series.mean() / sd) if sd else 0.0


def usable_rows(matrix: np.ndarray, designs: list) -> dict:
    return {design: i for i, design in enumerate(designs) if np.isfinite(matrix[i]).all()}


def member_rows(cohort: list, usable: dict) -> tuple[np.ndarray, np.ndarray]:
    """Rows and student counts of a cohort's usable designs, in the order of designs.json."""
    kept = [(usable[tuple(design)], count) for design, count in cohort
            if tuple(design) in usable]
    return (np.array([r for r, _ in kept], dtype=int),
            np.array([c for _, c in kept], dtype=float))


def keep(matrix: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Drop designs with no usable draw in this replicate, with their weights."""
    ok = np.isfinite(matrix).all(axis=1)
    return (matrix, weights) if ok.all() else (matrix[ok], weights[ok])


def percentiles(values) -> list[float]:
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    return [float(x) for x in np.percentile(values, [2.5, 97.5])] if values.size else []


def mean_correlation(weights: np.ndarray, correlation: np.ndarray) -> float:
    pair = np.outer(weights, weights)
    np.fill_diagonal(pair, 0.0)
    total = pair.sum()
    return float((pair * correlation).sum() / total) if total else 1.0


def correlations(matrix: np.ndarray) -> np.ndarray:
    return np.nan_to_num(np.corrcoef(matrix)) if matrix.shape[0] > 1 else np.ones((1, 1))


def cohort_statistics(matrix: np.ndarray, weights: np.ndarray) -> dict:
    ensemble = weights @ matrix
    member_variance = float(weights @ matrix.var(axis=1))
    ensemble_variance = float(ensemble.var())
    return {
        "ensemble_sharpe": sharpe(ensemble),
        "mean_member_sharpe": float(weights @ np.array([sharpe(r) for r in matrix])),
        "mean_pairwise_correlation": mean_correlation(weights, correlations(matrix)),
        "inverse_simpson": float(1.0 / np.sum(weights ** 2)),
        "diversification_ratio": (float(np.sqrt(member_variance / ensemble_variance))
                                  if ensemble_variance else 0.0),
    }


def resampled_statistics(matrix: np.ndarray, draw: np.ndarray) -> tuple:
    """Ensemble Sharpe, mean pairwise correlation and effective designs for new weights."""
    if draw.sum() == 0:
        return math.nan, math.nan, math.nan
    w = draw / draw.sum()
    return (sharpe(w @ matrix), mean_correlation(w, correlations(matrix)),
            float(1.0 / np.sum(w ** 2)))


def jpm_crowd(cohorts: dict, paths: DrawPaths, designs: list, counts: np.ndarray) -> dict:
    """Per-term statistics and the spring contrast on JPM, from the mean paths."""
    full = paths.mean(np.ones(paths.count))
    usable = usable_rows(full, designs)
    rng = np.random.default_rng(SEED)
    plan = {}
    for term in TERMS:
        rows, observed = member_rows(cohorts[term], usable)
        if not rows.size:
            continue
        weights = observed / observed.sum()
        # Crowd-size draws: not reported, but they come first from the same generator.
        for size in CROWD_SIZES:
            for _ in range(CROWD_DRAWS):
                rng.choice(rows.size, size=size, replace=True, p=weights)
        plan[term] = (rows, observed, [rng.multinomial(int(observed.sum()), weights)
                                       .astype(float) for _ in range(BOOTSTRAP)])
    rng = np.random.default_rng(SEED)
    spring = {}
    for term in SPRING:
        observed = plan[term][1]
        spring[term] = [rng.multinomial(int(observed.sum()), observed / observed.sum())
                        .astype(float) for _ in range(BOOTSTRAP)]

    per_term = {}
    for term, (rows, observed, _) in plan.items():
        stats = cohort_statistics(full[rows], observed / observed.sum())
        stats["students"] = int(observed.sum())
        stats["distinct_baskets"] = int(rows.size)
        per_term[term] = stats
        log.info("  %-12s students %5d designs %4d  ensemble Sharpe %.6f", term,
                 stats["students"], stats["distinct_baskets"], stats["ensemble_sharpe"])

    boot: dict = {term: [] for term in plan}
    contrast: dict = {term: [] for term in SPRING}
    draws_only = []
    for b in range(BOOTSTRAP):
        resampled = paths.mean(counts[b])
        for term, (rows, _, students) in plan.items():
            boot[term].append(resampled_statistics(*keep(resampled[rows], students[b])))
        fixed = {}
        for term in SPRING:
            rows, observed, _ = plan[term]
            matrix, draw = keep(resampled[rows], spring[term][b])
            contrast[term].append(sharpe((draw / draw.sum()) @ matrix))
            matrix, weight = keep(resampled[rows], observed)
            fixed[term] = sharpe((weight / weight.sum()) @ matrix)
        draws_only.append(fixed[SPRING[1]] - fixed[SPRING[0]])
    for term, stats in per_term.items():
        stats["bootstrap_ci"] = {key: percentiles([v[i] for v in boot[term]])
                                 for i, key in enumerate(STATS)}
    students_only = {term: [sharpe((draw / draw.sum()) @ full[plan[term][0]])
                            for draw in spring[term]] for term in SPRING}
    single = paths.count == 1
    return {"per_term": per_term,
            "spring_sharpe_contrast": {
                "late_minus_early": (per_term[SPRING[1]]["ensemble_sharpe"]
                                     - per_term[SPRING[0]]["ensemble_sharpe"]),
                "percentile_95_ci": percentiles(np.subtract(contrast[SPRING[1]],
                                                            contrast[SPRING[0]])),
                "students_only_ci": percentiles(np.subtract(students_only[SPRING[1]],
                                                            students_only[SPRING[0]])),
                "monte_carlo_se": 0.0 if single else float(np.nanstd(draws_only, ddof=1)),
                "replicates": BOOTSTRAP, "seed": SEED, "learner_draws": paths.count},
            "unique_baskets": len(usable), "designs_dropped": len(designs) - len(usable),
            "learner_draws": paths.count}


def breadth(per_term: dict) -> dict:
    ends = [per_term["Spring_2022"], per_term["Spring_2026"]]
    designs = [s["inverse_simpson"] for s in ends]
    rho = [s["mean_pairwise_correlation"] for s in ends]
    equivalent = [d / (1.0 + (d - 1.0) * r) if d > 1 else d for d, r in zip(designs, rho)]
    return {"effective_designs": designs, "mean_pairwise_correlation": rho,
            "independent_equivalent_breadth": equivalent}


def early_late(series: dict, key: str) -> dict:
    early = float(np.mean([series[t][key] for t in EARLY]))
    late = float(np.mean([series[t][key] for t in LATE]))
    change = 100 * (late - early) / early if abs(early) > 1e-9 else float("nan")
    return {"early": early, "late": late, "difference": late - early,
            "change_pct": change, "near_zero_base": bool(abs(early) < 0.25)}


def endpoint_series(matrix: np.ndarray, cohorts: dict, usable: dict) -> dict:
    series = {}
    for term in EARLY + LATE:
        rows, observed = member_rows(cohorts[term], usable)
        if rows.size:
            stats = cohort_statistics(matrix[rows], observed / observed.sum())
            series[term] = {key: stats[key] for key in STATS}
    return series


def robustness_entry(cohorts: dict, paths: DrawPaths, designs: list,
                     counts: np.ndarray) -> dict:
    """Pooled 2022 against pooled 2026 from the mean paths, with a 95% interval."""
    full = paths.mean(np.ones(paths.count))
    usable = usable_rows(full, designs)
    series = endpoint_series(full, cohorts, usable)
    entry: dict = {"series": series, **{key: early_late(series, key) for key in STATS}}
    rng = np.random.default_rng(RESAMPLE_POOLED)
    plan = {}
    for term in EARLY + LATE:
        rows, observed = member_rows(cohorts[term], usable)
        if rows.size:
            plan[term] = (rows, observed, [rng.multinomial(int(observed.sum()),
                                                           observed / observed.sum())
                                           .astype(float) for _ in range(BOOTSTRAP)])
    two_way, draws_only = [], []
    for b in range(BOOTSTRAP):
        resampled = paths.mean(counts[b])
        student, fixed = {}, {}
        for term, (rows, observed, draws) in plan.items():
            matrix, draw = keep(resampled[rows], draws[b])
            student[term] = sharpe((draw / draw.sum()) @ matrix)
            matrix, weight = keep(resampled[rows], observed)
            fixed[term] = sharpe((weight / weight.sum()) @ matrix)
        for target, values in ((two_way, student), (draws_only, fixed)):
            target.append(float(np.mean([values[t] for t in LATE])
                                - np.mean([values[t] for t in EARLY])))
    entry["ensemble_sharpe"]["percentile_95_ci"] = percentiles(two_way)
    entry["ensemble_sharpe"]["monte_carlo_se"] = (
        0.0 if paths.count == 1 else float(np.nanstd(draws_only, ddof=1)))
    entry["designs_dropped"] = len(designs) - len(usable)
    entry["learner_draws"] = paths.count
    return entry


def spread(values) -> dict:
    values = np.asarray(values, dtype=float)
    return {"mean": float(values.mean()),
            "sd": float(values.std(ddof=1)) if values.size > 1 else 0.0,
            "percentile_2_5": float(np.percentile(values, 2.5)),
            "percentile_97_5": float(np.percentile(values, 97.5)),
            "min": float(values.min()), "max": float(values.max()),
            "draws_below_zero": int((values < 0).sum()), "draws": int(values.size)}


def single_draws(cohorts: dict, paths: DrawPaths, designs: list, spring: bool) -> list:
    """Each draw's own values, before any averaging: context, not the result."""
    out = []
    for k in range(paths.count):
        matrix = paths.draw(k)
        usable = usable_rows(matrix, designs)
        item = {"series": endpoint_series(matrix, cohorts, usable)}
        if spring:
            for term in SPRING:
                rows, observed = member_rows(cohorts[term], usable)
                item[term] = cohort_statistics(matrix[rows], observed / observed.sum())
        out.append(item)
    return out


def per_draw_section(single: dict) -> dict:
    out: dict = {"pooled_ensemble_sharpe_difference": {
        key: spread([early_late(i["series"], "ensemble_sharpe")["difference"]
                     for i in items]) for key, items in single.items()}}
    items = single["JPM_fixed_all"]
    out["spring_contrast"] = spread([i[SPRING[1]]["ensemble_sharpe"]
                                     - i[SPRING[0]]["ensemble_sharpe"] for i in items])
    for term in SPRING:
        for key in ("ensemble_sharpe", "mean_member_sharpe", "mean_pairwise_correlation"):
            out[f"{term}_{key}"] = spread([i[term][key] for i in items])
    return out


# ---------------------------------------------------------------------------
# comparison with paper_data.json

def compare(published: Any, rerun: Any, path: str, report: dict) -> None:
    """Walk the published values and compare each one the re-run also produced."""
    if isinstance(published, dict):
        for key, value in published.items():
            if isinstance(rerun, dict) and key in rerun:
                compare(value, rerun[key], f"{path}/{key}", report)
            elif isinstance(rerun, list) and key.isdigit() and int(key) < len(rerun):
                compare(value, rerun[int(key)], f"{path}/{key}", report)
    elif isinstance(published, list) and isinstance(rerun, list):
        for i, (a, b) in enumerate(zip(published, rerun)):
            compare(a, b, f"{path}/{i}", report)
    elif isinstance(published, bool) or isinstance(rerun, bool):
        report["checked"] += 1
        if published != rerun:
            report["differ"].append((path, published, rerun))
        else:
            report["identical"] += 1
    elif isinstance(published, (int, float)) and isinstance(rerun, (int, float)):
        report["checked"] += 1
        if published == rerun or (math.isnan(published) and math.isnan(rerun)):
            report["identical"] += 1
        else:
            gap = abs(published - rerun)
            report["max_gap"] = max(report["max_gap"], gap)
            if gap > 1e-9 * max(1.0, abs(published)):
                report["differ"].append((path, published, rerun))


def overlay(published: Any, rerun: Any) -> None:
    """Replace each published value with the re-run value at the same place."""
    if not isinstance(published, dict):
        return
    for key in list(published):
        if isinstance(rerun, dict) and key in rerun:
            source = rerun[key]
        elif isinstance(rerun, list) and key.isdigit() and int(key) < len(rerun):
            source = rerun[int(key)]
        else:
            continue
        if isinstance(published[key], dict):
            overlay(published[key], source)
        else:
            published[key] = copy.deepcopy(source)


def check_against_paper(results: dict) -> int:
    paper = json.loads(PAPER_DATA.read_text(encoding="utf-8"))
    report = {"checked": 0, "identical": 0, "max_gap": 0.0, "differ": []}
    published = paper["data"]["designs"]
    for section in ("crowd", "fundamental_law", "robustness", "replay_draws"):
        if section in published and section in results:
            compare(published[section], results[section], f"designs:/{section}", report)
    log.info("compared %d replay values with paper_data.json: %d identical, "
             "largest difference %.3g", report["checked"], report["identical"],
             report["max_gap"])
    for path, a, b in report["differ"]:
        log.error("DIFFERS %s: paper %r, re-run %r", path, a, b)

    # Put the re-run values in place of the published ones, then recompute the paper.
    sys.path.insert(0, str(ROOT))
    import reproduce
    rerun_paper = copy.deepcopy(paper)
    overlay(rerun_paper["data"]["designs"], results)
    numbers = reproduce.check_numbers(rerun_paper)
    claims = reproduce.check_claims(rerun_paper)
    for failure in numbers + claims:
        log.error("PRINTED VALUE CHANGES %s", failure)
    log.info("printed numbers and counted claims from the re-run: %d number and %d "
             "claim mismatches", len(numbers), len(claims))
    return len(report["differ"]) + len(numbers) + len(claims)


# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", choices=["jpm"], help="run the assignment's stock only")
    parser.add_argument("--seeds", help="learner draws for every run, for example 13 (one "
                        f"draw); default: the paper's, {JPM_SEEDS} on JPM with fixed labels "
                        f"and {DEFAULT_SEEDS} in the other runs")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--limit", type=int, default=0,
                        help="test only: keep the first N designs of each run")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")])

    cohorts = json.loads(DESIGNS_FILE.read_text(encoding="utf-8"))["terms"]
    designs = sorted({tuple(design) for entries in cohorts.values() for design, _ in entries})
    endpoint = sorted({tuple(design) for term in EARLY + LATE for design, _ in cohorts[term]})
    if args.limit:
        designs, endpoint = designs[:args.limit], endpoint[:args.limit]
    jpm_seeds = parse_seeds(args.seeds or JPM_SEEDS)
    seeds = parse_seeds(args.seeds or DEFAULT_SEEDS)
    runs = [] if args.only == "jpm" else (
        [("by_symbol", s, "fixed") for s in OTHER_STOCKS]
        + [("by_symbol_quantile_labels", s, "quantile") for s in ["JPM"] + OTHER_STOCKS])
    backtests = len(jpm_seeds) * len(designs) + len(seeds) * len(runs) * len(endpoint)
    log.info("JPM with fixed labels on %d designs with %d learner draws, then %d other runs "
             "on the %d designs of the 2022 and 2026 terms with %d draws each: %d backtests, "
             "%d workers", len(designs), len(jpm_seeds), len(runs), len(endpoint), len(seeds),
             backtests, args.workers)
    counts = draw_counts(len(seeds))

    started = time.time()
    jpm = DrawPaths(run_draws(designs, "JPM", jpm_seeds, "fixed", args.workers))
    jpm_counts = draw_counts(jpm.count)
    log.info("JPM, fixed labels: %d draws in %.0f s", jpm.count, time.time() - started)
    crowd = jpm_crowd(cohorts, jpm, designs, jpm_counts)
    spring = crowd["spring_sharpe_contrast"]
    log.info("spring ensemble Sharpe contrast %+.6f, 95%% interval %s, Monte Carlo SE %.4f",
             spring["late_minus_early"], spring["percentile_95_ci"], spring["monte_carlo_se"])
    robust: dict = {"by_symbol": {"JPM": robustness_entry(cohorts, jpm, designs, jpm_counts)},
                    "by_symbol_quantile_labels": {}}
    single = {"JPM_fixed_all": single_draws(cohorts, jpm, designs, spring=True)}
    for number, (group, symbol, labels) in enumerate(runs, start=1):
        run_started = time.time()
        paths = DrawPaths(run_draws(endpoint, symbol, seeds, labels, args.workers))
        robust[group][symbol] = robustness_entry(cohorts, paths, endpoint, counts)
        single[f"{symbol}_{labels}_endpoints"] = single_draws(cohorts, paths, endpoint,
                                                              spring=False)
        summary = robust[group][symbol]["ensemble_sharpe"]
        log.info("run %2d/%d %-26s %-4s: %.3f -> %.3f, 95%% interval %s (%d dropped) "
                 "in %.0f s", number, len(runs), group, symbol, summary["early"],
                 summary["late"], summary["percentile_95_ci"],
                 robust[group][symbol]["designs_dropped"], time.time() - run_started)
    results = {"crowd": crowd, "fundamental_law": breadth(crowd["per_term"]),
               "robustness": robust, "replay_draws": {"per_draw": per_draw_section(single)}}

    RESULTS_FILE.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    log.info("wrote %s after %.0f s", RESULTS_FILE, time.time() - started)
    return 1 if check_against_paper(results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
