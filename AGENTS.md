# AGENTS.md — aib.etf.unsa.ba

Project-specific instructions for agents working on this repository.

## What this is

A static Hugo site for the AIB laboratory at the Faculty of Electrical
Engineering, University of Sarajevo. Content was migrated from an archived
WordPress database. There is no PHP, no WordPress runtime and no database in
production.

Stack: Hugo (extended), Bootstrap 5, Bootstrap Icons, Leaflet + OpenStreetMap,
vanilla JavaScript. Deployed by GitHub Actions to GitHub Pages on
`https://aib.etf.unsa.ba/`.

## Commands

```sh
hugo server          # local preview
make build           # hugo --minify -> public/
make check           # internal links + HTML validation
npm ci               # once, for HTML validation
```

`make check` builds an unminified copy in `public-check/` and runs
`scripts/check_site.py` plus `html-validate`.

## Structure

```
content/people/       one Markdown page per person; _index.md is the section intro
content/projects/     archived project pages; _index.md is the section
content/posters/      section intro
content/publications/ section intro; data comes from data/publications.yaml
content/news/         news content type
data/scholar.yaml     cached Google Scholar profiles (maintenance data)
data/publications.yaml normalized publications (generated)
data/legacy_publications.yaml raw references from the archive (generated)
layouts/              Hugo templates
scripts/              migration, Scholar, publication and media tooling
static/               vendored CSS/JS, images and uploads
docs/EDITING.md       content editing guide
```

## Content rules

- All content is Markdown (`.md`). Do not reintroduce WordPress HTML pages.
- Keep the original project titles and people names. Do not invent people,
  publications, project partners, dates, results or DOI links.
- Person front matter: `title`, `slug`, `url`, `group`, `role`, `photo`,
  `photo_alt`, `weight`, `summary`, optional `cv`, optional `links`.
- Person pages display normalized publications from
  `data/publications.yaml`. Legacy references for members without a Scholar
  profile come from `data/legacy_publications.yaml`.
- Project pages are archived pages. The original Google Docs are unavailable;
  do not add a fake summary. Use the title, code and Google Scholar search.
- Use sentence case for headings unless the source is an acronym or a proper
  title.

## URLs and paths

- The site is served at the domain root (`https://aib.etf.unsa.ba/`).
- Template URLs must use Hugo `relURL` or `site.BaseURL`. Never hardcode
  `/aib-web/` or `https://foee-unisa.github.io/aib-web/`.
- The `<base href="{{ site.BaseURL }}">` element in `layouts/partials/head.html`
  is required for relative content URLs.
- Content images and media use `uploads/...` (relative) or front matter
  `/uploads/...`; templates convert them with `relURL`.
- Do not add fragment links (`href="#..."`) in templates without prefixing the
  current page URL; `<base>` changes how fragments resolve.

## Publications pipeline

```
scripts/fetch_scholar.py   -> data/scholar.yaml      (cached scrape, maintenance only)
scripts/build_publications.py -> data/publications.yaml (normalized, deduplicated)
```

- Google Scholar has no API, rate-limits clients and may block CI. Never scrape
  Scholar in the deploy workflow. Run `python3 scripts/fetch_scholar.py`
  manually or via the scheduled workflow, review the cache, and commit it.
- The scraper maps Scholar profile IDs to person slugs and merges co-authors
  into the `people` list. Matching uses surname + first initial; keep the alias
  map in `build_publications.py` accurate.
- Missing publications can be added to `data/manual_publications.yaml`; they are
  merged into `data/publications.yaml` on the next build.
- Do not edit `data/scholar.yaml` or `data/publications.yaml` by hand unless
  correcting a known parser problem. Regenerate them.
- If scraping fails, keep the previous cached profile rather than deleting it.

## Migration scripts

- `scripts/extract.py` regenerates pages from `../ARCH/aibdb.sql`, copies all
  media and overwrites migrated content. Do not run it after manual edits.
- `scripts/split_people.py` regenerates `content/people/*.md` and
  `data/legacy_publications.yaml`. Manual edits to those files are overwritten.
- `scripts/prune_media.py` and `scripts/optimize_media.py` run after extraction.
  `extract.py` re-copies all media, so prune/optimize again after it.
- `content/zikrija-avdagic-cv.md` is maintained manually.

## Security

- The source archive `ARCH/` is compromised: WSO/ALFA web shells, Tiny File
  Manager and injected spam. It is not part of this repository and must never be
  deployed.
- Do not copy PHP, `.htaccess` or executable files into `static/`.
- Do not add secrets or tokens. The site is fully static.
- External publications and Scholar data are untrusted input; do not execute or
  render raw HTML from them. Links get `rel="noopener"` when `target="_blank"`.
- Keep `static/.well-known/security.txt` current.

## Quality and accessibility

- Bootstrap 5 only; no jQuery, no additional CSS frameworks.
- Every page: one `h1`, semantic landmarks, labelled forms, alt text on images,
  title on iframes, visible focus, reduced-motion support.
- Prefer relative units and the existing `.prose` styles.
- Keep the site usable without JavaScript except for search filtering, theme
  toggle and the map.
- Run `make check` before declaring work complete.

## Deployment

- Push to `main`; `.github/workflows/deploy.yml` builds, checks and deploys.
- `.github/workflows/quality.yml` runs checks on pull requests.
- `static/CNAME` and `hugo.toml` define the custom domain.
- Dependabot updates actions and npm dependencies; review its PRs.

## Commits

Conventional Commits. Author: `Ernedin Zajko <ezajko@root.ba>`.
