# Project landing page

The [project page](https://silviuburz.github.io/ml4t-student-trading-convergence/)
explains the LAK27 study and links to the public results. It does not host
the manuscript or any student reports.

## Page conventions

The author line numbers the institutions, not the manuscript's author contact
notes. Georgia Institute of Technology is 1 and National University of Science
and Technology POLITEHNICA Bucharest is 2. Burz lists both; Bryant and Joyner
list only 1, as in the camera-ready manuscript's affiliation addresses.

Keep the ORCID links and affiliations above the opening question. Follow the
lead figure and findings with expandable methods, the verbatim abstract,
materials, citation and licenses. Preserve `#strategy-diversity`,
`#trading-performance` and `#cross-stock-results`. Keep this page's own
canonical URL.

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
root to check the six stock rows against the supplied aggregate results.

## Files

- [index.html](./index.html) contains the article details and results.
- [styles.css](./styles.css) controls screen and print layouts.
- [site.js](./site.js) handles panel selection and BibTeX copying.
- [Figure 1](./assets/prose.png) compares phrases of different lengths.
  [Figure 4](./assets/crowd.png) compares strategies across classes.

## GitHub Pages setup

In repository **Settings → Pages**, set the source to **Deploy from a branch**,
branch **main**, folder **/docs**. The `.nojekyll` file serves the directory as
plain static files.
