# Project landing page

This directory holds the static GitHub Pages site for
**ML4T Student Trading Convergence**. It summarizes the LAK27 / *Journal of
Learning Analytics* paper and links to the replication materials in this
repository. It contains no manuscript PDF, no student reports, and no backend.

The author line numbers the institutions, not the manuscript's author contact
notes. Georgia Institute of Technology is 1 and National University of Science
and Technology POLITEHNICA Bucharest is 2. Burz lists both; Bryant and Joyner
list only 1, as in the camera-ready manuscript's affiliation addresses.

**Website:** [silviuburz.github.io/ml4t-student-trading-convergence](https://silviuburz.github.io/ml4t-student-trading-convergence/)

## Publication update

Keep the accepted status until JLA posts the article. Then link to its DOI and
update the citation on the project page, in [citation.bib](./citation.bib),
and in the [repository citation](../CITATION.cff) and [README](../README.md).
Use only the publication details that JLA has assigned.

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

The page and all links work without JavaScript; `site.js` only adds the
**Copy BibTeX** button and status text.

## Files

- [index.html](./index.html) — title, authors, figures, main findings,
  abstract, replication links, and citation.
- [styles.css](./styles.css) — desktop, mobile, and print styling.
- [site.js](./site.js) — clipboard copy action only (no tracking or external
  scripts).
- [citation.bib](./citation.bib) — downloadable BibTeX entry.
- [assets/icon.svg](./assets/icon.svg) — favicon.
- [assets/prose.png](./assets/prose.png) and
  [assets/crowd.png](./assets/crowd.png) — Figures 1 and 4 from the paper.

## GitHub Pages setup

In repository **Settings → Pages**, set the source to **Deploy from a branch**,
branch **main**, folder **/docs**. The `.nojekyll` file serves the directory as
plain static files.
