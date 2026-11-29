# ML4T Student Trading Convergence

Replication materials for **Convergence Without More Verbatim Reuse: What
Changed in 55,809 Student Reports Across Fourteen Terms, and What Did Not**, by
[Silviu Burz](https://orcid.org/0009-0007-3074-8414) ([website](https://silviuburz.com/)),
[Steven Bryant](https://orcid.org/0000-0003-0517-7035) and
[David Joyner](https://orcid.org/0000-0003-0537-6229). Accepted full research
paper at **LAK27**, to appear in the *Journal of Learning Analytics*.

**Project website:** [silviuburz.github.io/ml4t-student-trading-convergence](https://silviuburz.github.io/ml4t-student-trading-convergence/)

When thousands of students complete the same recurring course projects across
four and a half years, does their writing or technical work grow more alike,
and would ordinary grades or similarity checks notice?

## Main findings at a glance

Across **55,809 reports** from **15,238 students** over fourteen consecutive
terms (spring 2022 to summer 2026) of Georgia Tech's online graduate course
*Machine Learning for Trading* (CS7646), reported technical choices narrowed by
**67.1%** and replayed group trading performance on the assignment's stock (JPM)
fell **18.6%** (95% interval `[−0.258, −0.147]` in Sharpe; mixed across five
other stocks), while grades, accepted benchmark reporting, verbatim-copying
screens, and sourcing diversity all looked better:

| Measure | 2022 | 2026 | Takeaway |
|---|---:|---:|---|
| Effective distinct indicator designs\* | 54.6 | 18.0 | Reported technical choices narrowed by **67.1%** (raw distinct designs barely moved: 304 to 292) |
| Combined trading replay Sharpe ratio (JPM)\* | 1.096 | 0.892 | Dropped **18.6%** (`−0.204`, 95% interval `[−0.258, −0.147]`, 40 learner draws; year-mean drop `−0.254`, `[−0.311, −0.197]`); cohorts acted like fewer than two independent strategies in both years; five other stocks are mixed |
| Five-word phrase excess overlap | 0.27 pp | 2.95 pp | Short-range phrasing converged (`+2.68` pp, 95% interval `[2.23, 3.15]`) |
| Exact-sentence sharing (within term) | 1.80% | 0.51% | Verbatim reuse fell; cross-term sharing fell too, leaving excess near zero |
| Citations to the ten most cited works | 44.1% | 34.5% | Citations, vocabulary and headings became more varied |
| Full credit, Project 6 report | 51.1% | 59.2% | Grades and accepted benchmark reporting (42.8% → 79.0%) rose without showing the narrowing |

*\*Spring 2022 vs. spring 2026 endpoints.*

**Scope:** Every measure is a descriptive cohort-level shift in one online
graduate course. The trading-replay decline is established on the assignment's
own stock (JPM) under one fixed learner and out-of-sample window, and does not
generalize consistently across five other stocks. Individual tool use was not
observed; generative-AI availability is one possible explanation rather than an
established cause.

## Abstract

> Grades and similarity screens can miss whether a cohort's wording or technical
> choices grow more alike, and task changes can confound comparisons across
> cohorts. We analyze 55,809 reports from fourteen terms (spring 2022 to summer
> 2026) of a graduate machine learning for trading course. All four report
> projects kept core design and benchmark rules fixed; robustness checks address
> later wording edits. We measure excess overlap, meaning phrase sharing inside
> one project and term minus sharing with other terms. From 2022 to 2026,
> five-word phrase excess overlap rose from 0.27 to 2.95 percentage points
> (+2.68, 95% interval [2.23, 3.15]), with smaller gains at longer spans.
> Exact-sentence sharing fell from 1.80% to 0.51%, and sharing with other terms
> fell too, so sentence excess stayed near zero. Citations, vocabulary and
> headings grew more varied. Reported trading-indicator designs narrowed:
> effective variety fell 67.1% from spring 2022 to spring 2026. Re-running them
> on the assignment's trading test showed a drop of 18.6% in group performance,
> and in both 2022 and 2026 a cohort behaved like fewer than two independent
> strategies. Full-credit grades and accepted benchmark reporting rose without
> showing this narrowing. Generative-AI availability is one possible
> explanation; tool use was not observed.

## What you can check here (and what is not included)

- **Check every number and claim offline:** [paper_data.json](./paper_data.json)
  holds the aggregate derived data behind all **201** printed numbers, **20**
  counted prose claims, and **5** figures.
- **Redraw every figure pixel for pixel:** [figures.py](./figures.py) rebuilds
  all five figures offline and verifies exact pixel identity against the
  published images.
- **Re-run the full trading replay:** [replay](./replay/) contains the declared
  indicator designs per term and the course price files, so
  [replay/replay.py](./replay/replay.py) re-runs all 1,499 trading strategies,
  each with 40 learner draws, and all 11 robustness configurations, with 20,
  from scratch.
- **Read the full methods specification:** [METHODS.md](./METHODS.md) documents
  every rule, indicator formula, random-draw order, and post-inspection choice
  in enough detail to re-implement the pipeline independently.
- **Not included:** The **55,809 student reports** and **grading workbooks** are
  not included because they are protected student coursework containing worked
  solutions to assignments that recur every term. You cannot repeat the step
  from raw student PDFs to the derived counts in this repository. The authors'
  full analysis code and complete result files are available on request.

## Quick start: verify numbers, claims, and figures

Use Python 3.12 or later in a virtual environment. Install the
[pinned requirements](./requirements.txt), then run from the repository root:

```bash
python -m pip install -r requirements.txt
python reproduce.py
python figures.py
python test_reproduce.py
```

Expected output:

- **201 of 201** printed numbers and **20 of 20** counted claims reproduced
  (`reproduce.log`)
- **5 of 5** figures redrawn with decoded pixels identical to the published
  images (`figures.log`)
- **7 of 7** tests passed

Verified on Windows (Python 3.13) and Linux (Python 3.12) in fresh environments
with the pinned package versions.

## Re-running the trading replay

The quick-start commands check the stored replay results inside
[paper_data.json](./paper_data.json). To re-run the trading replay itself from
the declared designs and price files, run:

```bash
python replay/replay.py
```

This backtests all 1,499 declared designs on JPMorgan Chase (JPM), the
assignment's stock, plus 11 robustness runs (five alternative stocks, and
quantile labels on all six) on the 770 designs of the pooled 2022 and 2026
terms. Each design runs with many learner seeds, 1 to 40 on JPM with fixed
labels and 1 to 20 in the other runs, and its replay path is the mean of its
daily returns over the draws, because one draw of the learner is mostly noise
([METHODS.md](./METHODS.md), Sections 5.4 and 5.7). That is about 230,000
backtests, roughly 15 CPU-hours: about 8 hours on two cores, or about 2 hours
with `--workers 8`. `--only jpm` runs the assignment's stock alone (about
60,000 backtests), and `--seeds 13` runs one draw per design, as the replay did
before the averaging.

The script writes `replay/replay_results.json` and `replay/replay.log`, compares
every re-run value against `paper_data.json`, substitutes the re-run values, and
re-checks every printed number and claim. Expected result: **184 of 184** replay
values identical (maximum difference `0`), with zero number or claim mismatches.
[replay/replay.py](./replay/replay.py) was written directly from
[METHODS.md](./METHODS.md) (Section 5.11 documents the exact order of operations
and random draws). The authors checked it against their own pipeline in parts.
Given the authors' saved draws, its averaging and intervals reproduce all 184
values exactly, with no number or claim mismatch. Its backtests reproduce the
saved daily returns exactly for a fixed sample of 335 designs and new seeds, and
for every design in a full run of the earlier single-draw replay.

## Tracing any number in the paper

Every number printed in the paper has an entry in `paper_data.json`. Search for
any printed value from the command line:

```bash
python reproduce.py --show 67.1
```

Example output:

```text
crowd.eff_drop
  printed:   67.1
  where:     Abstract, Notes for Practice, Section 4.4
  from:      100 * (1 - designs:/crowd/per_term/Spring_2026/inverse_simpson / designs:/crowd/per_term/Spring_2022/inverse_simpson)
  raw value: 67.06324453348125
```

References such as `designs:/crowd/per_term/Spring_2022/inverse_simpson` are
JSON pointers into `data` (`data` → `designs` → `crowd` → `per_term` →
`Spring_2022` → `inverse_simpson`). Each entry's `format` (and `scale`, when
present) turns the raw value into the printed string.

## Figures

`figures.py` writes each figure to `figures/` and compares decoded pixels
against the published image hashes (pixel comparison avoids harmless PNG byte
differences across platforms). Generated images are not committed to this
repository.

| Figure | What it shows | Function in `figures.py` | Output file |
|---|---|---|---|
| 1 | Excess n-gram overlap by term (5-, 8-, and 12-word spans) | `figure_1_prose` | `prose.png` |
| 2 | Document features (citations, sentences, headings) vs. cross-term controls | `figure_2_features` | `convergence_features.png` |
| 3 | Declared indicator shares, free-slot use, and extraction health | `figure_3_design` | `design.png` |
| 4 | Effective design variety, pairwise correlation, ensemble Sharpe, and cohort size | `figure_4_crowd` | `crowd.png` |
| 5 | Pooled 2026-minus-2022 Sharpe changes across stocks and label rules, with 95% intervals | `figure_5_robustness` | `robustness.png` |

## Repository guide

### Key files

- [paper_data.json](./paper_data.json) — single data bundle containing `about`
  (provenance and scope), `numbers` (201 printed values), `claims` (20 counted
  prose claims), `literals` (19 fixed non-measurement numbers), `figures` and
  `tables` (captions and pixel hashes), and `data` (the six derived data
  sections: `corpus`, `designs`, `spec`, `grades`, `phrases`, `sweep`).
- [reproduce.py](./reproduce.py) — recomputes every printed number and counted
  claim from `paper_data.json` using an arithmetic-only expression evaluator.
- [claims.py](./claims.py) — derives the 20 counted prose claims from the
  derived data.
- [figures.py](./figures.py) — draws all five figures and checks pixel hashes.
- [test_reproduce.py](./test_reproduce.py) — verifies tamper detection,
  safe formula evaluation, figure regeneration, and reference replay outputs.
- [replay/](./replay/) — `replay.py` (standalone backtester), `designs.json`
  (per-term counts of each declared indicator set), `prices/` (course CSV price
  files for the seven symbols), and `reference.json` (reference test designs).
- [METHODS.md](./METHODS.md) — complete specification of corpus eligibility,
  text measures, indicator extraction, benchmark and grade checks, specification
  audit, and trading replay, including choices made after inspection.
- [docs/](./docs/) — static GitHub Pages project website
  ([silviuburz.github.io/ml4t-student-trading-convergence](https://silviuburz.github.io/ml4t-student-trading-convergence/)).

### Provenance and omitted records

`about.provenance` inside [paper_data.json](./paper_data.json) records the
source commit, SHA-256 hashes of every full result file, and the SHA-256 hash of
the camera-ready upload package. The builder automatically selected only the
JSON paths read by the scripts in this repository (no paths were hand-picked)
and verified exact number, claim, and pixel matches before writing the file.

Omitted by design: the 55,809 student reports, grading workbooks, raw assignment
texts/answer keys (only the four published benchmark values appear), daily
replay return series (regenerated by `replay/replay.py`), and any single-student
or single-report records. (`replay/designs.json` counts how many students chose
each indicator combination per term; an indicator set identifies no student.)

## Cite this work

Citation metadata is also provided in [CITATION.cff](./CITATION.cff).

```bibtex
@article{BurzBryantJoynerLAK27,
  author  = {Burz, Silviu and Bryant, Steven and Joyner, David},
  title   = {Convergence Without More Verbatim Reuse: What Changed in 55,809 Student Reports Across Fourteen Terms, and What Did Not},
  journal = {Journal of Learning Analytics},
  note    = {Accepted full research paper, LAK27. Year, volume, and DOI to be added on publication}
}
```

## Licenses

- [LICENSE-code](./LICENSE-code) (MIT) covers all code in this repository.
- [LICENSE-data](./LICENSE-data) (CC BY 4.0) covers `paper_data.json`,
  `replay/designs.json`, `replay/reference.json`, and the documentation.
- Files in `replay/prices/` are the course's publicly posted price files and
  retain their original source terms.
