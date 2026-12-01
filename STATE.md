# STATE.md — website modernization tracker

## Completed (prototype phase)

All four inner-page prototypes are done as standalone HTML files with inline CSS:

| File | Status | Notes |
|------|--------|-------|
| `prototype-v2.html` | ✅ Complete | Home page, hero scroll JS, sage-green design system |
| `prototype-v2-research.html` | ✅ Complete | 3-section alternating image layout, new content |
| `prototype-v2-publications.html` | ✅ Complete | Hero image, per-icon hover colors |
| `prototype-v2-about.html` | ✅ Complete | 4-image slideshow, correct social URLs, hero image |

### Research page sections (last edit)
1. **Marine plankton and ecosystem metabolism** (image left) — covers NatComm 2024 + PNAS submitted (both with Ghedini)
2. **Structure and stability of microbial communities** (image right) — Macocco+Grilli preprint + Mazzarisi+Droghetti preprint
3. **Stochasticity, dispersal, and the evolution of individual strategies** (image left) — PhysRevE 2023 + Hidalgo in-prep

### Key design decisions
- CSS custom properties: `--accent:#4a7c59`, `--bg:#f4f4f4`, `--nav-h:52px`, `--footer-h:56px`, `--max-w:900px`
- Nav inner padding: `0 max(1rem, calc((100% - var(--max-w)) / 2))` to align with 900px hero
- Icon hover: per-icon fill colors via `.icon-link.CLASS:hover svg path { fill: COLOR !important; }`
- ORCID SVG: no embedded `<style>` tag; CSS handles `path.st0` (circle) and `path.st1` (white letters)
- ResearchGate SVG: `style="fill-rule:evenodd;clip-rule:evenodd"` on `<svg>` element required

## Stylesheet refactor (done)

Created `dist/site.css` with all shared CSS (design tokens, reset, nav, hero, footer, icon hover states, responsive breakpoints). Each page now loads it via `<link rel="stylesheet" href="/dist/site.css">` and keeps only page-specific styles in a small inline `<style>` block. `404.html` was also rewritten to use the new design system (dropped old Tachyons-based markup). `dist/main.css` and `dist/enhancements.css` are no longer loaded by any page.

## Social link URLs (verified)
- Scholar: `https://scholar.google.com/citations?user=Fqnde5sAAAAJ`
- ORCID: `https://orcid.org/0000-0002-0258-1107`
- LinkedIn: `https://www.linkedin.com/in/lorenzo-fant`
- ResearchGate: `https://www.researchgate.net/profile/Lorenzo-Fant`
- Twitter: `https://twitter.com/lorenzo_fant`
- Strava: `https://www.strava.com/athletes/58651578`

## Publications auto-update (2026-11-30)
- Cause of stall at 2026-08-01: workflow state `disabled_inactivity` (GitHub disables cron after 60 days w/o repo activity; bot commits don't count). July run also failed (Scholar blocking).
- Fix: workflow now retries fetch 3×, and a final `if: always()` step calls the `.../enable` API to reset the inactivity timer (`actions: write`). Script exits 1 if 0 pubs fetched.
- Manual step needed once: re-enable workflow in GitHub Actions UI, then "Run workflow".

## About hero dark-mode toggle (2026-11-30)
- Click on about-page hero toggles dark mode (same JS as home). Day: `images/Panorama.jpg`, night: `images/about_night.png` (renamed from "Dramatic Lightning Over a Silhouetted Ridge.png").

## Dark-mode nav button (2026-11-30)
- `dist/theme.js` (loaded on all 5 pages before `</body>`) handles toggle: `.theme-toggle` nav button + click on any `.hero-img[data-night]` (night image URL in `data-night`). Replaced the inline copies on home + about.
- Nav markup: `.nav-links`, `.nav-menu-btn`, `.theme-toggle` now wrapped in `.nav-right` (all 5 pages, incl. 404).
- Icons `images/moon.svg`, `images/sun.svg` (renamed from svgrepo files), drawn via CSS mask: moon #222 in light, sun #fff in dark, accent on hover (`dist/site.css`).
- Initial mode: saved `localStorage.dark` if set, else device `prefers-color-scheme` (head script, all 5 pages).
- 2026-11-30: manual runs failed: scholarly 1.7.11 imports `bibtexparser.bibdatabase`, removed in bibtexparser 2.x → pinned `bibtexparser<2` in workflow (verified locally: 16 pubs). Bumped checkout@v5, setup-python@v6 (Node 24).
- Excluded junk Scholar entries via `EXCLUDE_TITLES` in fetch_scholar.py ("Bassi,.(2016)", "New Approaches To Nuclear Quantum Effects…"); also removed from data.json.

## Scholar fetch rewrite + research-page auto-update (2026-12-01)
- Google Scholar per-paper pages now sit behind a JS "Verifying…" wall (sgsync) → `scholarly.fill(pub)` fails. `fetch_scholar.py` now reads only the profile list: journal parsed from the `citation` string; authors kept from previous data.json (by scholar_url, then title), else Crossref exact-title lookup. No per-pub fill.
- `scripts/update_research.py` (stdlib): research/index.html links ending "&mdash; Preprint" → looks up published DOI via api.biorxiv.org/pubs (bioRxiv/medRxiv) or arXiv API `<arxiv:doi>` (fallback Crossref exact title); journal/year from Crossref; rewrites href to doi.org and text to "Journal, year". Workflow runs it with `if: always()` and commits research/index.html too.
- First run: Macocco/Grilli → PLOS Comp Biol 2026 (10.1371/journal.pcbi.1014437); Hidalgo et al. → PRX Life 2026 (10.1103/8hh4-2x4c).
- render.js: CONF_RE + "summit"; THESIS_RE hides "SISSA" (PhD thesis) — keeps publications page = same 7 entries as before.
