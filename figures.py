"""Redraw the five figures in the paper from paper_data.json.

    python figures.py            writes figures/prose.png ... figures/robustness.png
    python figures.py --out DIR  writes them somewhere else

The drawing code is the code that drew the published figures, copied from the
authors' pipeline. Each function reads one section of paper_data.json["data"].
With the pinned versions in requirements.txt, each image should have the same
pixels as the published one; the script reports this for every figure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "paper_data.json"
OUT = ROOT / "figures"
LOG_FILE = ROOT / "figures.log"

log = logging.getLogger("figures")


def _term_label(term: str) -> str:
    """Short axis label: "Spring_2022" or "Spring 2022" becomes "Sp22"."""
    season, year = term.replace("_", " ").split()
    return f"{season[:2]}{year[2:]}"


def _save(fig, path: Path, plt, dpi: float | None = 150) -> None:
    fig.tight_layout()
    if dpi is None:
        fig.savefig(path)
    else:
        fig.savefig(path, dpi=dpi)
    plt.close(fig)


def figure_1_prose(designs: dict[str, Any], plt, path: Path) -> None:
    """Excess n-gram overlap by term at three span lengths."""
    labels = [t.replace("_", " ") for t in designs["terms"]]
    prose = designs["prose_significance"]
    # Printed at full text width, so a narrower canvas keeps the text legible.
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.08))
    for ax, size in zip(axes, ("5gram", "8gram", "12gram")):
        entry = prose[size]
        y = np.array(entry["excess_by_term"])
        se = np.array(entry["standard_error_by_term"])
        x = np.arange(len(y))
        ax.errorbar(x, y, yerr=1.96 * se, marker="o", capsize=3, color="#1f4e79", lw=1.6)
        ax.axhline(0, color="#999", lw=0.8)
        ax.axvspan(-0.4, 2.4, color="#2a9d8f", alpha=0.12, label="pre-release cohorts")
        ax.axvspan(11.6, len(y) - 0.6, color="#c1121f", alpha=0.10, label="2026 cohorts")
        ax.set_title(f"{size.replace('gram', '-gram')} excess overlap\n"
                     f"{entry['post_minus_pre']:+.2f} points   permutation p = "
                     f"{entry['permutation_p']:.4f}", fontsize=9.5, loc="left")
        ax.set_ylabel("percentage points", fontsize=9.5)
        ax.set_xticks(x)
        ax.set_xticklabels([_term_label(t) for t in labels], rotation=90, fontsize=9)
        ax.tick_params(axis="y", labelsize=9)
        ax.grid(alpha=0.25)
        if size == "5gram":
            ax.legend(fontsize=8, loc="upper center")
    _save(fig, path, plt)


# The corpus figures were drawn under these settings.
CORPUS_STYLE = {"figure.dpi": 200, "font.size": 9, "axes.grid": True,
                "grid.alpha": 0.25, "axes.spines.top": False,
                "axes.spines.right": False}


def figure_2_features(corpus: dict[str, Any], plt, path: Path) -> None:
    """Within-term sharing of three document features against the cross-term control."""
    with plt.rc_context(CORPUS_STYLE):
        feats = corpus["features"]
        names = [n for n in ("citation", "heading", "sentence") if n in feats]
        fig, axes = plt.subplots(1, len(names), figsize=(3.2 * len(names), 3.5))
        axes = axes if len(names) > 1 else [axes]
        for ax, name in zip(axes, names):
            rs = feats[name]["by_term"]
            ts = [r["term"] for r in rs]
            ax.plot(range(len(ts)), [100 * r["within"] for r in rs], "o-",
                    color="#1f4e9c", lw=1.6, ms=3.5, label="same term")
            ax.plot(range(len(ts)), [100 * r["cross_term"] for r in rs], "s-",
                    color="#888888", lw=1.3, ms=3, label="control")
            ax.set_xticks(range(len(ts)))
            ax.set_xticklabels([_term_label(t) for t in ts], rotation=90, fontsize=8.5)
            ax.set_title(f"{name}s shared", fontsize=9.5, loc="left")
        axes[0].set_ylabel("% shared with other students")
        axes[0].legend(fontsize=7.5, frameon=False)
        _save(fig, path, plt, dpi=None)


def figure_3_design(designs: dict[str, Any], plt, path: Path) -> None:
    """Declared technique use, free-choice use and extraction health by term."""
    design = designs["design"]
    terms = [t for t in designs["terms"] if t in design]
    x = np.arange(len(terms))
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.23))

    for key, colour in (("sma", "#1f4e79"), ("rsi", "#c1121f"),
                        ("macd", "#2a9d8f"), ("cci", "#f0a500")):
        axes[0].plot(x, [design[t]["canonical_pct"][key] for t in terms],
                     marker="o", label=key.upper(), color=colour)
    axes[0].set_title("Listed-indicator use (% of reports)", fontsize=9.5, loc="left")
    axes[0].set_ylim(top=92)
    axes[0].legend(fontsize=8, ncol=4, loc="upper left", handlelength=1.5,
                   columnspacing=1.0)

    axes[1].plot(x, [design[t]["free_slot_pct"] for t in terms], marker="o",
                 color="#6a4c93", label="used a free slot")
    axes[1].plot(x, [design[t]["composite_pct"] for t in terms], marker="s",
                 color="#e07a5f", label="defined a composite")
    axes[1].set_title("Exploration of the two free choices (%)", fontsize=9.5, loc="left")
    axes[1].legend(fontsize=8, loc="upper right")

    axes[2].plot(x, [design[t]["segmented_pct"] for t in terms], marker="o",
                 color="#457b9d", label="segmented %")
    axes[2].plot(x, [20 * design[t]["named_per_report"] for t in terms], marker="s",
                 color="#2a9d8f", label="named/report x20")
    axes[2].plot(x, [design[t]["unnamed_pct"] for t in terms], marker="^",
                 color="#c1121f", label="unnamed %")
    axes[2].set_title("Extraction health (must be flat)", fontsize=9.5, loc="left")
    axes[2].legend(fontsize=8)

    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels([_term_label(t) for t in terms], rotation=90, fontsize=9)
        ax.tick_params(axis="y", labelsize=9)
        ax.grid(alpha=0.25)
    _save(fig, path, plt)


def figure_4_crowd(designs: dict[str, Any], plt, path: Path) -> None:
    """Effective designs, member correlation, crowd Sharpe and cohort size by term."""
    crowd = designs["crowd"]
    terms = list(crowd["per_term"])
    x = np.arange(len(terms))
    short = [_term_label(t) for t in terms]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.15))
    panels = [
        ("inverse_simpson", "Effective distinct designs (inverse Simpson)", "#1f4e79"),
        ("mean_pairwise_correlation", "Mean pairwise correlation between members", "#c1121f"),
        ("ensemble_sharpe", "Crowd portfolio Sharpe (out-of-sample)", "#2a9d8f"),
        ("students", "Contributors in cohort", "#6a4c93"),
    ]
    for ax, (key, title, colour) in zip(axes.ravel(), panels):
        values = [crowd["per_term"][t][key] for t in terms]
        ax.plot(x, values, marker="o", color=colour)
        ci = [crowd["per_term"][t].get("bootstrap_ci", {}).get(key) for t in terms]
        # Resampling the learner draws adds noise, and noise lowers a correlation, so
        # its percentile interval falls below the estimate and is not drawn.
        if key == "mean_pairwise_correlation" and crowd.get("learner_draws", 1) > 1:
            ci = [None]
        if all(c for c in ci):
            ax.fill_between(x, [c[0] for c in ci], [c[1] for c in ci],
                            color=colour, alpha=0.18)
        ax.set_title(title, fontsize=11, loc="left")
        ax.set_xticks(x)
        ax.set_xticklabels(short, rotation=90, fontsize=9)
        ax.tick_params(axis="y", labelsize=9)
        ax.grid(alpha=0.25)
    _save(fig, path, plt)


def figure_5_robustness(designs: dict[str, Any], plt, path: Path) -> None:
    """Pooled 2026-minus-2022 change in crowd Sharpe by instrument and label rule."""
    rob = designs["robustness"]
    names, values, below, above, colours = [], [], [], [], []
    for group, rule, colour in (("by_symbol", "fixed", "#1f4e79"),
                                ("by_symbol_quantile_labels", "quantile", "#2a9d8f")):
        for symbol, payload in rob.get(group, {}).items():
            change = payload["ensemble_sharpe"]
            value = change.get("difference", 0.0)
            low, high = change.get("percentile_95_ci") or (value, value)
            names.append(f"{symbol} ({rule})")
            values.append(value)
            below.append(value - low)
            above.append(high - value)
            colours.append(colour)

    reach = [abs(v) + max(b, a) for v, b, a in zip(values, below, above)]
    limit = 1.05 * max(reach)
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    rows = range(len(values))
    ax.barh(rows, values, color=colours, xerr=[below, above],
            error_kw={"ecolor": "#333", "elinewidth": 1, "capsize": 2.5})
    ax.axvline(0, color="#333", lw=1)
    ax.set_yticks(list(rows))
    ax.set_yticklabels(names, fontsize=10.5)
    ax.invert_yaxis()
    ax.tick_params(axis="x", labelsize=10)
    ax.set_xlim(-limit, limit)
    ax.grid(alpha=0.25, axis="x")
    ax.set_xlabel("absolute change in crowd Sharpe (late minus early), with 95% intervals",
                  fontsize=10)
    fig.suptitle("Crowd Sharpe robustness: mean of 2026 terms minus mean of 2022 terms",
                 fontsize=11, x=0.06, ha="left")
    _save(fig, path, plt)


# Figure number in the paper: (file name, data section, drawing function).
FIGURES: dict[int, tuple[str, str, Callable[..., None]]] = {
    1: ("prose.png", "designs", figure_1_prose),
    2: ("convergence_features.png", "corpus", figure_2_features),
    3: ("design.png", "designs", figure_3_design),
    4: ("crowd.png", "designs", figure_4_crowd),
    5: ("robustness.png", "designs", figure_5_robustness),
}


def draw(data: dict[str, Any], out: Path) -> list[Path]:
    """Draw every figure from the data sections and return the files written."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.mkdir(parents=True, exist_ok=True)
    written = []
    for number, (name, section, function) in FIGURES.items():
        path = out / name
        function(data[section], plt, path)
        log.info("Figure %d -> %s", number, path)
        written.append(path)
    return written


def pixel_hash(path: Path) -> str:
    """SHA-256 of an image's decoded RGBA pixels and size.

    PNG files with the same pixels can differ in bytes, because zlib versions
    compress differently, so figures are compared by their pixels.
    """
    from PIL import Image
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        digest = hashlib.sha256(f"{rgba.width}x{rgba.height}".encode())
        digest.update(rgba.tobytes())
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT,
                        help="directory for the images (default: figures/)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(LOG_FILE, mode="w",
                                                      encoding="utf-8")])
    paper = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    written = draw(paper["data"], args.out)
    published = {f["file"]: f["published_pixels_sha256"] for f in paper["figures"]}
    same = 0
    for path in written:
        if pixel_hash(path) == published[path.name]:
            same += 1
            log.info("%s has the same pixels as the published image", path.name)
        else:
            log.info("%s differs from the published image; other matplotlib, "
                     "FreeType or font versions can cause this", path.name)
    log.info("wrote %d figures to %s; %d of %d identical, pixel for pixel, to the "
             "published images", len(written), args.out, same, len(written))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
