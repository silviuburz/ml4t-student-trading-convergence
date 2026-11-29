"""Tests for reproduce.py and figures.py.

    python test_reproduce.py          (pytest can also run this file)

The checks must pass on the supplied data and must fail when the data change,
so each failure case below changes one value and expects the check to catch it.
The last two tests re-run three designs of the trading replay, with one learner
draw and with 20, which takes about 15 seconds; replay/replay.py re-runs all of them.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import traceback
from pathlib import Path

import figures
import reproduce

PAPER = json.loads(reproduce.DATA_FILE.read_text(encoding="utf-8"))


def test_every_printed_number_and_claim_reproduces():
    assert reproduce.check_numbers(PAPER) == []
    assert reproduce.check_claims(PAPER) == []


def test_a_changed_data_value_changes_the_printed_number():
    paper = copy.deepcopy(PAPER)
    paper["data"]["designs"]["crowd"]["per_term"]["Spring_2026"]["inverse_simpson"] *= 1.01
    failures = reproduce.check_numbers(paper)
    assert any(f.startswith("crowd.eff_drop:") for f in failures)


def test_a_changed_data_value_breaks_a_counted_claim():
    paper = copy.deepcopy(PAPER)
    paper["data"]["designs"]["robustness"]["by_symbol"]["JPM"]["ensemble_sharpe"]["difference"] = 0.1
    failures = reproduce.check_claims(paper)
    assert any(f.startswith("replay direction on the assignment's stock:") for f in failures)


def test_formulas_cannot_run_code():
    for expression in ("__import__('os').system('echo')", "open('x')", "(1).__class__"):
        try:
            reproduce.evaluate(expression)
        except reproduce.ReproductionError:
            continue
        raise AssertionError(f"{expression!r} was evaluated")


def test_every_figure_is_redrawn_from_the_data():
    with tempfile.TemporaryDirectory() as out:
        written = figures.draw(PAPER["data"], Path(out))
        assert [p.name for p in written] == [f["file"] for f in PAPER["figures"]]
        assert all(p.stat().st_size > 10_000 for p in written)


def test_the_replay_reproduces_three_reference_designs():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "replay"))
    import replay
    reference = json.loads((replay.HERE / "reference.json").read_text(encoding="utf-8"))
    frame, cache = replay.price_frame("JPM"), {}
    for entry in reference["designs"]:
        returns = replay.design_returns(tuple(entry["design"]), frame, cache,
                                        entry["seed"], entry["labels"])
        assert abs(replay.sharpe(returns) - entry["sharpe"]) < 1e-9, entry["design"]


def test_the_replay_averages_three_reference_designs_over_twenty_draws():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "replay"))
    import numpy as np
    import replay
    reference = json.loads((replay.HERE / "reference.json").read_text(encoding="utf-8"))
    frame = replay.price_frame("JPM")
    for entry in reference["mean_of_draws"]:
        seeds = replay.parse_seeds(entry["seeds"])
        paths = np.stack([[replay.design_returns(tuple(entry["design"]), frame, {}, seed,
                                                 entry["labels"])] for seed in seeds])
        mean = replay.DrawPaths(paths).mean(np.ones(len(seeds)))[0]
        assert abs(replay.sharpe(mean) - entry["sharpe"]) < 1e-9, entry["design"]


if __name__ == "__main__":
    tests = [test for name, test in list(globals().items()) if name.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL  {test.__name__}")
            traceback.print_exc()
    print(f"{len(tests) - failed} of {len(tests)} tests passed")
    sys.exit(1 if failed else 0)
