# Project landing page

The [project page](https://silviuburz.github.io/ml4t-student-trading-convergence/)
explains the LAK27 study and links to the public results. It does not host
the manuscript or any student reports.

## Page conventions

The author line numbers the institutions, not the manuscript's author contact
notes. Georgia Institute of Technology is 1 and National University of Science
and Technology POLITEHNICA Bucharest is 2. The first author lists both
institutions. The other authors list only Georgia Tech, as in the
camera-ready manuscript.

Describe what the study tested and what the software did. Keep author
names in the byline, citations and metadata rather than repeating them
in the methods and findings. Place the website link beside the first
author's name. Label the footer link **Research overview**.

Keep the ORCID links and affiliations above the opening question. Follow the
lead figure and findings with expandable questions, the verbatim abstract,
materials, citation and licenses. Start `#methods` with the assignment's
market dates and stock, then explain why the reports cannot establish who
used generative AI. Preserve `#strategy-diversity`,
`#trading-performance` and `#cross-stock-results`. Keep this page's own
canonical URL.

## Indicator choices

Open `#demo` to choose five indicators and compare any two terms. The
starting set matches 2 of 893 students in spring 2022 and 165 of 1,164
in spring 2026. Replace the relative strength index (RSI) with the simple
moving average (SMA) and the counts change to 37 and 51. The assignment
allows at most two of Bollinger Bands, RSI and SMA.

All ten choices stay available. A sixth pick replaces the oldest selection.
If a pick would break the two-indicator limit, it replaces the oldest choice
in that group instead. The page names the indicator it removed.

The builder and the trading replay, meaning the backtest of students'
indicator choices, use the same [counts by term](../replay/designs.json).
**All five** requires the same five names in any order, with no extras.
**At least four** also counts sets that contain other indicators. For the starting set, this
gives 130 of 893 students in spring 2022 and 607 of 1,164 in spring 2026.
Both comparisons use all contributors as the denominator. Neither compares
code, trading rules or returns.

The optional experiment removes the most popular designs from each class.
For the remaining designs, divide the square of the student count by the
sum of the squared counts per design. The result is the number of equally
popular sets that would give the same concentration. In spring 2026, removing
the three most popular sets leaves 724 students and 289 distinct sets.
The effective count rises from 18.0 to 58.8. The paper reports the starting
value, not the result of this experiment.

If the source counts change, run `python build_site_data.py` from the
repository root. It writes [design-counts.js](./assets/design-counts.js)
with class totals and both counts for the 231 choices. Update the file's
`?v=` value like the other scripts. No network request or build is needed
to open the saved page.

## Temporary layout until JLA publishes

The Journal of Learning Analytics (JLA) has not yet issued a publication
record. Use **Code & replication**, **Read the methods** and **Cite this work**
until it does. Then match the other published papers:

1. Verify the DOI, publication date and any volume or page numbers. Replace
   the accepted status with the confirmed details.
2. Use **Read the paper** (DOI), **Code & replication**, **Cite this work**.
   Move the methods link to Materials. Add the journal's article license.
3. Update the citation metadata, displayed BibTeX, [citation.bib](./citation.bib),
   [repository citation](../CITATION.cff) and [README](../README.md).
4. Update the homepage and research overview on silviuburz.com, including
   the structured article record. Do not change the replication licenses.

[JLA's policies](https://learning-analytics.info/index.php/JLA/policies) allow
preprints and license published articles under CC BY 4.0. The project's code
and replication data keep their existing licenses. Link to the journal's
version of record; do not add manuscript PDFs or protected student material
as part of the publication update.

## Local preview

From the repository root, run:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8765/`. Stop the server with Ctrl+C. No build step or
package installation is required.

Check each panel with the keyboard and on a narrow screen. With JavaScript
off, readers can still scroll the figures, expand the methods and download
the citation. Print the entire figure without the selection. For each CSS
or JavaScript change, update `?v=` in `index.html` with the first seven
characters of the file's SHA-256 checksum.

The `#cross-stock-results` table uses the fixed-label, pooled changes and 95%
intervals from `data.designs.robustness.by_symbol` in
[paper_data.json](../paper_data.json). These are not the spring-only percentage
change. The `#trace-a-number` example identifies `crowd.eff_drop` because two
different results round to 67.1. Run `python test_site.py` from the repository
root to check the indicator choices, the exclusions and the six stock rows
against the supplied counts and results.
To include the selection and replacement test, use Python with Playwright
and set `$env:SITE_BROWSER = "msedge"` before running the command on a
machine with Edge.

## Files

- [index.html](./index.html) contains the article details and results.
- [styles.css](./styles.css) controls screen and print layouts.
- [site.js](./site.js) handles the indicator builder, panel selection and BibTeX copying.
- [Figure 1](./assets/prose.png) compares phrases of different lengths.
  [Figure 4](./assets/crowd.png) compares strategies across classes.

## GitHub Pages setup

In repository **Settings → Pages**, set the source to **Deploy from a branch**,
branch **main**, folder **/docs**. The `.nojekyll` file serves the directory as
plain static files.
