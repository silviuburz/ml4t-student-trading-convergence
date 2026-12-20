# ML4T Student Trading Convergence

Replication materials for **Convergence Without More Verbatim Reuse: What
Changed in 55,809 Student Reports Across Fourteen Terms, and What Did Not**, by
[Silviu Burz](https://orcid.org/0009-0007-3074-8414) ([website](https://silviuburz.com/)),
[Steven Bryant](https://orcid.org/0000-0003-0517-7035) and
[David Joyner](https://orcid.org/0000-0003-0537-6229). Accepted full research
paper at **LAK27**, to appear in the *Journal of Learning Analytics*.

**Project website:** [silviuburz.github.io/ml4t-student-trading-convergence](https://silviuburz.github.io/ml4t-student-trading-convergence/)

Can students describe the same trading strategy without writing the same
sentence? The study compares 55,809 reports from 15,238 students in Georgia
Tech's online graduate course *Machine Learning for Trading* (CS7646).
It covers fourteen terms from spring 2022 to summer 2026.

## Main findings at a glance

Students chose more similar sets of trading indicators. Grades rose and
students shared fewer exact sentences. The trading replay, meaning a backtest
of the reported indicator sets with one fixed learning algorithm, tested
whether the choices made a difference on the assignment's stock, JPMorgan
Chase (JPM). The Sharpe ratio, which is the portfolio's return per unit of
risk, fell by 18.6% on JPM.

| Measure | 2022 | 2026 | Takeaway |
|---|---:|---:|---|
| Indicator variety, adjusted for popularity\* | 54.6 | 18.0 | Down **67.1%**, although the count of distinct sets changed little (304 to 292) |
| Combined Sharpe on JPM\* | 1.096 | 0.892 | Change: `−0.204` (95% interval `[−0.258, −0.147]`) |
| Extra sharing of five-word phrases within a class | 0.27 pp | 2.95 pp | Up 2.68 percentage points (95% interval `[2.23, 3.15]`) |
| Exact sentences shared within a term | 1.80% | 0.51% | Sharing fell across terms too, so the gap stayed near zero |
| Citations to the ten most cited works | 44.1% | 34.5% | Citations, vocabulary and headings became more varied |
| Full credit, Project 6 report | 51.1% | 59.2% | Grades and accepted benchmark reporting (42.8% → 79.0%) rose without showing the narrowing |

The first two rows compare spring 2022 with spring 2026. The other rows
compare yearly means. The phrase measure subtracts sharing in other terms
of the same project. The unit is percentage points (pp).

The change in yearly mean Sharpe on JPM was `−0.254` (95% interval
`[−0.311, −0.197]`). The five other stocks gave mixed results. The study
describes one course. It did not track individual use of AI tools and cannot
establish what caused the changes.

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

## What you can reproduce

The public summaries let you check every printed number and counted claim,
redraw the figures and rerun the trading tests. [METHODS.md](./METHODS.md)
gives the formulas, the order of random draws and the choices made after
examining the results.

Student reports and grading workbooks are private. The reports also contain
solutions to recurring assignments. This release does not reconstruct the
summaries from student PDFs. The authors can provide the full analysis code
and result files on request.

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

The main test runs all 1,499 designs on JPM with fixed thresholds and seeds
1 to 40. Eleven additional tests use the 770 designs from the 2022 and 2026
terms. Five test other stocks. Six set the trading thresholds from the
distribution of training returns for each stock. These tests use seeds 1 to
20. Each design's daily return is the average across its runs. Sections 5.4
and 5.7 of the methods explain why one training run can give a misleading result.

The full run takes about 230,000 backtests, or 15 CPU-hours. Allow roughly
eight hours on two cores or two hours with `--workers 8`. Use `--only jpm`
for about 60,000 backtests on JPM alone. Use `--seeds 13` to run each design
once, as in the earlier test.

The script writes `replay/replay_results.json` and `replay/replay.log`.
It compares the new results with `paper_data.json`, then substitutes them
to check the printed numbers and claims again. A full run should match all
184 values exactly, with no number or claim mismatches.

The authors tested the steps separately. Starting from the saved draws,
the averaging and interval calculations reproduced all 184 results.
The new backtester matched the daily returns on 335 designs with new seeds.
It also matched every design in the earlier single-run test.

## Tracing any number in the paper

Every number printed in the paper has an entry in `paper_data.json`. Search for
any printed value from the command line:

```bash
python reproduce.py --show 67.1
```

Two entries round to 67.1. For the change in indicator variety, use this one:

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

`figures.py` writes to `figures/` and checks the decoded pixels against the
reference images. This avoids differences in PNG encoding across systems.
Keep these generated files out of the repository.

| Figure | What it shows | Function in `figures.py` | Output file |
|---|---|---|---|
| 1 | Excess n-gram overlap by term (5-, 8-, and 12-word spans) | `figure_1_prose` | `prose.png` |
| 2 | Document features (citations, sentences, headings) vs. cross-term controls | `figure_2_features` | `convergence_features.png` |
| 3 | Declared indicator shares, free-slot use, and extraction health | `figure_3_design` | `design.png` |
| 4 | Effective design variety, pairwise correlation, ensemble Sharpe, and cohort size | `figure_4_crowd` | `crowd.png` |
| 5 | Pooled 2026-minus-2022 Sharpe changes across stocks and label rules, with 95% intervals | `figure_5_robustness` | `robustness.png` |

## Repository guide

### Key files

- `paper_data.json` holds the source record, 201 measurements, 20 claims,
  19 fixed numbers, figure and table records and six sets of derived data.
- [reproduce.py](./reproduce.py) evaluates the formulas. [claims.py](./claims.py)
  checks the 20 statements based on the results.
- [figures.py](./figures.py) draws the five figures and checks their pixels.
- [test_reproduce.py](./test_reproduce.py) checks changes to the inputs,
  formula evaluation, figure generation and reference trading results.
- [replay/](./replay/) contains the backtester, counts of indicator sets by
  term, course price files for seven symbols and the reference designs.
- [docs/](./docs/) holds the project website. Run `python test_site.py`
  to check its stock table against the public results.

### Provenance and omitted records

`about.provenance` records the source commit and SHA-256 checksums of the
full result files and camera-ready upload. The builder kept only the JSON
paths that the scripts read. Before saving, it checked every number, claim
and figure against the originals.

The bundle contains no individual student or report records. It excludes
assignment texts and answer keys except for the four published benchmark
values. `replay/designs.json` counts students by indicator set and term
without names or identifiers. Run the backtester to regenerate daily returns.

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
