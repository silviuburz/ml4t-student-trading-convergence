"""Re-derive the paper's counted claims from paper_data.json.

Some sentences state a count or an ordering in words, for example "only one of
the five alternatives declines from outside that near-zero band". No single
number in the data holds such a tally, so each function below re-derives it and
returns two strings: the fact it found and the phrase the paper prints. A
function returns no phrase when the data contradict the claim outright.

The functions are the ones the paper build ran, copied from the authors'
pipeline without change. Only derive_all() at the end is new.
"""

from __future__ import annotations

import math
from typing import Any, Callable

NUMBER_WORDS = {
    0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven",
    12: "twelve", 13: "thirteen", 14: "fourteen",
}


def spell(n: int) -> str:
    return NUMBER_WORDS.get(n, str(n))


# ---------------------------------------------------------------------------
# the claims


def _alternatives(part3: dict[str, Any]) -> dict[str, dict[str, Any]]:
    by_symbol = part3["robustness"]["by_symbol"]
    # The instrument the assignment itself uses is the reference, not an
    # alternative to it.
    return {k: v["ensemble_sharpe"] for k, v in by_symbol.items() if k != "JPM"}


def alternatives_declining(part3: dict[str, Any]) -> tuple[str, str]:
    """Declines that mean anything: a fall from a base that had an edge."""
    alternatives = _alternatives(part3)
    real = [k for k, s in alternatives.items()
            if s["difference"] < 0 and not s["near_zero_base"]]
    if not real:
        phrase = (f"none of the {spell(len(alternatives))} alternatives "
                  "declines from outside that near-zero band")
    elif len(real) == 1:
        phrase = (f"only one of the {spell(len(alternatives))} alternatives "
                                    "declines from outside that near-zero band")
    else:
        phrase = (f"only {spell(len(real))} of the {spell(len(alternatives))} "
                                    "alternatives decline from outside that near-zero band")
    return (f"{len(real)} of {len(alternatives)} decline from a real base "
            f"({', '.join(sorted(real))})",
            phrase)


def alternatives_declining_quantile(part3: dict[str, Any]) -> tuple[str, str]:
    """Quantile-label declines from a profitable, non-negligible early result."""
    by_symbol = part3["robustness"]["by_symbol_quantile_labels"]
    alternatives = {
        key: value["ensemble_sharpe"]
        for key, value in by_symbol.items()
        if key != "JPM"
    }
    real = [key for key, result in alternatives.items()
            if result["early"] >= 0.25 and result["difference"] < 0]
    if not real:
        phrase = ("with quantile labels, no alternative declines from a "
              "profitable starting level")
    else:
        phrase = (f"with quantile labels, {spell(len(real))} "
                  f"{'alternative declines' if len(real) == 1 else 'alternatives decline'} "
                  "from a profitable starting level")
    return (f"{len(real)} of {len(alternatives)} quantile-label alternatives decline "
            f"from a profitable base ({', '.join(sorted(real)) or 'none'})",
            phrase)


def alternatives_no_edge(part3: dict[str, Any]) -> tuple[str, str]:
    """Instruments where the designs never had an edge to lose."""
    alternatives = _alternatives(part3)
    flat = [k for k, s in alternatives.items()
            if s["early"] <= 0 and s["late"] <= 0]
    return (f"{len(flat)} of {len(alternatives)} unprofitable in both periods "
            f"({', '.join(sorted(flat))})",
            f"{spell(len(flat)) if flat else 'none'} {'are' if len(flat) > 1 else 'is'} "
            "unprofitable in both periods")


def breadth_magnitude(part3: dict[str, Any]) -> tuple[str, str | None]:
    """Breadth in words: the unit interval that holds every value, if there is one.

    "About N" is kept for values on both sides of N, because "about one" would
    understate a breadth of 1.4 that rounds to one.
    """
    breadth = part3["fundamental_law"]["independent_equivalent_breadth"]
    lower = math.floor(min(breadth))
    upper = math.ceil(max(breadth))
    if upper - lower == 1:
        return (f"breadth {breadth[0]:.2f} and {breadth[1]:.2f} lie between "
                f"{lower} and {upper}",
                f"between {spell(lower)} and {spell(upper)} independent bets")
    rounded = {round(value) for value in breadth}
    if len(rounded) != 1:
        return f"breadth rounds to {sorted(rounded)}, not a single figure", None
    figure = rounded.pop()
    return (f"breadth {breadth[0]:.2f} and {breadth[1]:.2f} both round to {figure}",
            f"about {spell(figure)} independent bet{'' if figure == 1 else 's'}")


def replay_contrast_interval(part3: dict[str, Any]) -> tuple[str, str | None]:
    contrast = part3["crowd"]["spring_sharpe_contrast"]
    lower, upper = contrast["percentile_95_ci"]
    if lower > upper:
        return "replay contrast interval endpoints are reversed", None
    relation = "includes" if lower <= 0 <= upper else "excludes"
    return (f"replay contrast interval [{lower:.3f}, {upper:.3f}] {relation} zero",
            f"contrast interval {relation} zero")


def replay_direction_on_reference(part3: dict[str, Any]) -> tuple[str, str | None]:
    """Whether every replay change printed for the assignment's own stock is negative.

    The prose reads "no sign of better-performing designs" off this, so one
    estimate that is not negative removes the claim instead of changing a count.
    """
    crowd = part3["crowd"]
    first = crowd["per_term"]["Spring_2022"]
    last = crowd["per_term"]["Spring_2026"]
    estimates = {
        "spring single design": last["mean_member_sharpe"] - first["mean_member_sharpe"],
        "spring ensemble": crowd["spring_sharpe_contrast"]["late_minus_early"],
        "pooled 2022 and 2026 cohorts":
            part3["robustness"]["by_symbol"]["JPM"]["ensemble_sharpe"]["difference"],
    }
    rising = sorted(name for name, change in estimates.items() if change >= 0)
    if rising:
        return (f"{len(rising)} of {len(estimates)} estimates are not negative "
                f"({', '.join(rising)})", None)
    return (f"all {len(estimates)} estimates on the assignment's stock are negative",
            f"all {spell(len(estimates))} estimates of the change are negative")


def diversity_peak(part3: dict[str, Any]) -> tuple[str, str]:
    """Which term holds the most effective designs.

    The headline compares the first and last spring cohorts, but the series
    peaks between them, so the prose has to name the peak or it is choosing
    endpoints silently.
    """
    per_term = part3["crowd"]["per_term"]
    peak = max(part3["terms"], key=lambda t: per_term[t]["inverse_simpson"])
    season, year = peak.rsplit("_", 1)
    return (f"peak {per_term[peak]['inverse_simpson']:.1f} at {peak}",
            f"in {season.lower()} {year}")


SEASONS = {"Spring": 0, "Summer": 1, "Fall": 2}


def _term_order(term: str) -> tuple[int, int]:
    season, year = term.rsplit("_", 1)
    return int(year), SEASONS.get(season, 0)


def specification_stable(spec: dict[str, Any]) -> tuple[str, str]:
    """Clauses that hold in every term the assignment files were checked against."""
    clauses = spec["clauses"]
    terms = sorted(clauses, key=_term_order)
    names = list(clauses[terms[0]])
    universal = [n for n in names if all(clauses[t][n] for t in terms)]
    return (f"{len(universal)} of {len(names)} clauses hold in all "
            f"{len(terms)} checked terms",
            f"{spell(len(universal))} of them appear unchanged in every term")


def specification_exception(spec: dict[str, Any]) -> tuple[str, str | None]:
    """The one clause that moved, and whether it moved at the end of the window.

    The correctness argument rests on this requirement arriving late and staying,
    so a change to when it appears has to reach the prose.
    """
    clauses = spec["clauses"]
    terms = sorted(clauses, key=_term_order)
    names = list(clauses[terms[0]])
    partial = [n for n in names if not all(clauses[t][n] for t in terms)]
    if len(partial) != 1:
        return f"{len(partial)} clauses vary, not one: {partial}", None
    name = partial[0]
    present = [t for t in terms if clauses[t][name]]
    if present != terms[-len(present):]:
        return (f"{name} present in {len(present)} of {len(terms)} terms, "
                f"NOT the final {len(present)}"), None
    return (f"{name} present in {len(present)} of {len(terms)} terms, "
            f"the final {len(present)}",
            f"the last {spell(len(present))} terms")


def specification_coverage(spec: dict[str, Any]) -> tuple[str, str | None]:
    """How many terms the stability claim actually rests on."""
    files = spec["terms_from_files"]
    site = spec["terms_verified_from_course_site"]
    covered = set(files) | set(site)
    if len(covered) != len(files) + len(site):
        return "the two evidence sets overlap, so the terms are double counted", None
    return (f"{len(covered)} terms covered, {len(files)} from files and "
            f"{len(site)} from the course site",
            f"identical word for word across all {spell(len(covered))}")


def specification_boundary(spec: dict[str, Any]) -> tuple[str, str | None]:
    """Where the evidence changes hands, which is where the course changed platform.

    The generative-AI policy is dated to this term, so the two must not drift apart.
    """
    site = sorted(spec["terms_verified_from_course_site"], key=_term_order)
    files = sorted(spec["terms_from_files"], key=_term_order)
    if _term_order(site[-1]) >= _term_order(files[0]):
        return "the site-verified and file-verified terms overlap", None
    season, year = files[0].rsplit("_", 1)
    return (f"evidence changes hands after {site[-1]}; first file-verified term "
            f"is {files[0]}",
            f"from {season.lower()} {year}")


def designs_all_usable(designs: dict[str, Any]) -> tuple[str, str | None]:
    """Whether every observed design survived the replay.

    unique_baskets is counted after the unusable ones are discarded, so a drop
    shrinks the printed total to match and the claim would confirm itself.
    """
    crowd = designs["crowd"]
    total = crowd["unique_baskets"]
    if "designs_dropped" not in crowd:
        return ("designs_dropped is not recorded in this artefact, so the claim "
                "rests on a run log rather than on a measurement"), None
    dropped = crowd["designs_dropped"]
    if dropped:
        return (f"{dropped} designs dropped for non-finite equity, and the "
                f"printed total of {total} counts only the survivors"), None
    return (f"all {total} designs produced a usable equity path",
            "none were dropped")


FRACTIONS = {0.25: "a quarter", 0.5: "half", 0.75: "three quarters"}
def decomposition_share(results: dict[str, Any]) -> tuple[str, str | None]:
    """Which half of the excess statistic carries the change.

    Excess can rise because cohorts converge or because the control drifts. The
    prose commits to a split between the two, so the split is re-derived here.
    """
    five = results["convergence"]["5"]
    years = sorted(five["within_by_year"])
    first, last = years[0], years[-1]
    within = five["within_by_year"][last] - five["within_by_year"][first]
    cross = five["cross_term_by_year"][first] - five["cross_term_by_year"][last]
    share = within / (within + cross)
    nearest = min(FRACTIONS, key=lambda f: abs(share - f))
    if abs(share - nearest) > 0.05:
        return (f"within-term convergence carries {share:.0%}, which is not "
                "close to a simple fraction"), None
    return (f"within-term convergence carries {share:.0%} of the change",
            f"roughly {FRACTIONS[nearest]} of")


def benchmark_anchor(part3: dict[str, Any]) -> tuple[str, str | None]:
    """The positive control: every stated anchor is shared by another report."""
    per_term = part3["dispersion"]["per_term"]
    shares = [per_term[t]["anchor_share_shared"] for t in part3["terms"]]
    if min(shares) < 1.0:
        return f"lowest stated-anchor sharing is {min(shares):.4f}", None
    return (f"every stated anchor is shared in all {len(shares)} terms",
            "every stated accepted value also appears in another report")


def sparse_markers(corpus: dict[str, Any]) -> tuple[str, str]:
    """How many candidate marker words are too rare for the ranking."""
    rows = [row for row in corpus["lexicon"]["marker_ranks"]
            if not row.get("control", False)]
    below = sum(1 for row in rows if row.get("below_floor", False))
    return (f"{below} of {len(rows)} candidate markers fall below the document floor",
            f"{spell(below)} of the {spell(len(rows))} candidate marker words")


def marker_lexicon_listed(corpus: dict[str, Any]) -> tuple[str, str | None]:
    """Every candidate marker word and domain control must be named in the text."""
    rows = corpus["lexicon"]["marker_ranks"]
    above = [r["word"] for r in rows
             if not r.get("control", False) and not r.get("below_floor", False)]
    below = [r["word"] for r in rows
             if not r.get("control", False) and r.get("below_floor", False)]
    controls = [r["word"] for r in rows if r.get("control", False)]
    if not above or not below or not controls:
        return "marker_ranks lacks above-floor, below-floor, or control entries", None

    def fmt(words: list[str]) -> str:
        return ", ".join(f"`{w}`" for w in words)

    phrase = (
        f"| Candidate markers, at or above floor | {fmt(above)} | "
        f"| Candidate markers, below floor | {fmt(below)} | "
        f"| Domain controls | {fmt(controls)} |"
    )
    return (f"{len(above)} ranked markers, {len(below)} below-floor markers, "
            f"and {len(controls)} controls named",
            phrase)


def p6_flat_then_rise(part3: dict[str, Any]) -> tuple[str, str | None]:
    """The control series is flat while the clause is absent, then rises with it.

    The bounds have to be the real extremes of the flat stretch. Quoting the
    first and last terms of it instead would hide any term that ran above them.
    """
    per_term = part3["p6_correctness"]["per_term"]
    series = [per_term[t]["tos_hit_pct"] for t in part3["terms"]]
    if len(series) < 6:
        return f"only {len(series)} terms, too few to separate a flat stretch", None
    flat, rise = series[:-4], series[-4:]
    if any(rise[i] >= rise[i + 1] for i in range(len(rise) - 1)):
        return "the final four terms do not rise monotonically", None
    if min(rise) <= max(flat):
        return (f"the rise starts at {min(rise):.1f}, inside the earlier band "
                f"which reaches {max(flat):.1f}"), None
    return (f"flat within {min(flat):.1f}-{max(flat):.1f} for {len(flat)} terms, "
            f"then {rise[0]:.1f} to {rise[-1]:.1f}",
            f"between {min(flat):.1f}% and {max(flat):.1f}% for "
            f"{spell(len(flat))} terms")


def _sweep_clear(sweep: dict[str, Any], single_only: bool) -> tuple[int, int]:
    chosen = [s for s in sweep["settings"] if s["single_threshold"] or not single_only]
    clear = [s for s in chosen
             if s["post_minus_pre"] > 0 and s["post_minus_pre_ci"][0] > 0]
    return len(clear), len(chosen)


def sweep_single_threshold(sweep: dict[str, Any]) -> tuple[str, str]:
    """Whether every single-threshold setting keeps the five-gram rise above zero."""
    clear, total = _sweep_clear(sweep, single_only=True)
    if clear == total:
        return (f"all {total} single-threshold settings rise with intervals above zero",
                "every single-threshold setting has a student-resampled 95% interval "
                "above zero")
    return (f"{clear} of {total} single-threshold settings clear zero",
            f"{spell(clear)} of the {spell(total)} single-threshold settings "
            "have a student-resampled 95% interval above zero")


def sweep_full_grid(sweep: dict[str, Any]) -> tuple[str, str]:
    """Whether every floor-and-cap combination keeps the rise above zero too."""
    clear, total = _sweep_clear(sweep, single_only=False)
    if clear == total:
        return (f"all {total} combinations rise with intervals above zero",
                "every combination also has an interval above zero")
    return (f"{clear} of {total} combinations clear zero",
            f"{clear} of the {total} combinations have an interval above zero")


def sweep_floor_order(sweep: dict[str, Any]) -> tuple[str, str | None]:
    """A claim that the difference shrinks as the sharing floor rises."""
    cap = sweep["published"]["cap"]
    axis = sorted((s["floor"], s["post_minus_pre"]) for s in sweep["settings"]
                  if s["single_threshold"] and s["cap"] == cap)
    deltas = [delta for _floor, delta in axis]
    if len(deltas) > 1 and all(a > b for a, b in zip(deltas, deltas[1:])):
        return (f"difference falls from {deltas[0]:+.2f} to {deltas[-1]:+.2f} "
                "as the floor rises", "the difference is smaller at higher floors")
    return "the difference does not fall steadily as the floor rises", None


CLAIMS: dict[str, tuple[str, Callable[[dict[str, Any]], tuple[str, str | None]]]] = {
    "alternatives declining": ("designs", alternatives_declining),
    "quantile alternatives declining": ("designs", alternatives_declining_quantile),
    "alternatives without an edge": ("designs", alternatives_no_edge),
    "breadth magnitude": ("designs", breadth_magnitude),
    "replay contrast uncertainty": ("designs", replay_contrast_interval),
    "replay direction on the assignment's stock": ("designs",
                                                   replay_direction_on_reference),
    "diversity peak term": ("designs", diversity_peak),
    "benchmark anchor": ("designs", benchmark_anchor),
    "control series shape": ("designs", p6_flat_then_rise),
    "designs all usable": ("designs", designs_all_usable),
    "convergence decomposition": ("corpus", decomposition_share),
    "sparse markers": ("corpus", sparse_markers),
    "marker lexicon listed": ("corpus", marker_lexicon_listed),
    "specification clauses": ("spec", specification_stable),
    "specification exception": ("spec", specification_exception),
    "specification coverage": ("spec", specification_coverage),
    "specification boundary": ("spec", specification_boundary),
    "threshold sweep coverage": ("sweep", sweep_single_threshold),
    "threshold sweep grid coverage": ("sweep", sweep_full_grid),
    "threshold sweep floor order": ("sweep", sweep_floor_order),
}


def derive_all(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Run every claim against its section of paper_data.json["data"].

    A claim whose data are missing or malformed is reported with no phrase, so
    it fails the check instead of passing quietly.
    """
    results = []
    for label, (source, derive) in CLAIMS.items():
        try:
            fact, phrase = derive(data[source])
        except (KeyError, IndexError, TypeError, ValueError,
                ZeroDivisionError) as exc:
            fact, phrase = f"could not derive: {exc!r}", None
        results.append({"claim": label, "data": source, "fact": fact,
                        "phrase": phrase})
    return results
