# Project landing page

This directory holds the static GitHub Pages site for
**ML4T Student Trading Convergence**. It summarizes the LAK27 / *Journal of
Learning Analytics* paper and links to the replication materials in this
repository. It contains no manuscript PDF, no student reports, and no backend.

**Website:** [silviuburz.github.io/ml4t-student-trading-convergence](https://silviuburz.github.io/ml4t-student-trading-convergence/)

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
