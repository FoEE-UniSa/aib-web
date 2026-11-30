# aib.etf.unsa.ba — static Hugo rebuild

Static rebuild of the AIB laboratory website. The content was extracted from the
archived WordPress database and rebuilt with Hugo, Bootstrap 5 and Leaflet. No
PHP and no WordPress code from the old site is used or deployed.

This repository contains the generated Markdown, media and Hugo templates. The
WordPress SQL dump is **not** committed; the migration scripts are only needed
when re-extracting from the archive.

Agent and contributor instructions: `AGENTS.md` and `docs/EDITING.md`.

## Build

```sh
npm ci         # once, for HTML validation
make build     # hugo --minify
make check     # internal links + HTML validation
make scholar   # refresh Google Scholar publication cache
```

Output is written to `public/`. The GitHub Actions workflow
`.github/workflows/deploy.yml` builds, checks and deploys the site to GitHub
Pages on every push to `main`.

`docs/EDITING.md` explains how to add news, people, publications and projects.

## Migration from the WordPress archive

Only needed when re-extracting from `../ARCH/aibdb.sql`:

```sh
python3 scripts/extract.py          # pages + uploads + data/world.json
python3 scripts/split_people.py     # one Markdown page per person
python3 scripts/fetch_scholar.py    # optional: refresh Scholar cache
python3 scripts/build_publications.py
python3 scripts/prune_media.py      # remove unreferenced media
python3 scripts/optimize_media.py   # resize/compress large images
hugo --minify
```

`extract.py` copies all media from the archive, so run the prune and optimize
scripts after it.

Requirements: Python 3, Pandoc, `beautifulsoup4`, `PyYAML` and `lxml`.

`scripts/extract.py` overwrites the migrated pages in `content/`. Do not run it
again after editing content by hand. `content/zikrija-avdagic-cv.md` and the
publications data are maintained separately.

## Structure

```
content/
  about.md, contact.md, courses.md, aib-in-world.md, ...
  people/            section index + one Markdown page per person
  projects/          section + archived project pages
  posters/           section index
  publications/      section index built from data/publications.yaml
  news/              empty news content type, ready for posts
data/
  world.json                map categories and locations
  scholar.yaml              cached Google Scholar profiles
  publications.yaml         normalized publications
  legacy_publications.yaml  selected references from the archive
  manual_publications.yaml   optional manual publications
layouts/             Hugo templates
static/              CSS, JS, Bootstrap, Bootstrap Icons, Leaflet, media
scripts/             migration, publication and media maintenance scripts
docs/                editing guide
```

URLs from the old site are preserved through `url` front matter.

## Features

- Bootstrap 5.3 and Bootstrap Icons, vendored locally.
- Light/dark theme with a toggle, `prefers-color-scheme` support and a stored
  preference.
- Responsive navigation, skip link, semantic landmarks, visible focus styles,
  labelled forms and iframes, alt text and reduced-motion support.
- Client-side site search at `/search/` using a generated `/index.json`.
- AIB in the World map with Leaflet and OpenStreetMap tiles, with a text list of
  all locations as the accessible alternative.
- Projects, People, Posters and Publications are Hugo sections/content types.
- People are split into individual pages with photo, role, research areas,
  selected references and verified profile links.
- Publications are indexed from Google Scholar profiles, normalized,
  deduplicated and distributed to people by author matching. The cache is
  refreshed by a scheduled workflow (`make scholar` locally).
- Archived project pages explain that the original Google Docs are unavailable
  and link to a Google Scholar title search instead of showing a dead embed.
- News is an empty content type. Add `content/news/<slug>.md` with `date`,
  `title` and body; the list and home page pick it up automatically.
- JSON-LD for the organization and people, Open Graph/Twitter metadata and a
  1200×630 social preview image.
- `security.txt` at `/.well-known/security.txt`.
- GitHub Actions: link/HTML checks on pull requests and before every deploy;
  Dependabot for actions and npm.

## Online references recovered

- The missing photo of Prof. Zikrija Avdagić was recovered from his official
  website (`people.etf.unsa.ba/~zavdagic`) and saved as
  `uploads/2013/11/zikrija_avdagic.png`.
- Verified Google Scholar, ORCID, personal homepage and ResearchGate links were
  added where available.
- CV links: local CV for Zikrija Avdagić, external CVs for Tamer Bego and Orhan
  Lepara.

## Media

`static/uploads` contains only referenced media after
`scripts/prune_media.py`; large images were resized/compressed with
`scripts/optimize_media.py`. The remaining weight is mostly the original poster
PDFs.

## Notes and known gaps

- The original project documents were hosted on Google Docs and are no longer
  available. The project pages preserve the titles and codes, and link to a
  Google Scholar search. Add real summaries when documentation is recovered.
- The Gallery page was empty in the archive and is not linked from the main
  navigation.
- Map tiles require internet access. No tile API key is used; OpenStreetMap
  attribution is included. Leaflet is vendored locally.
- The site is configured for the custom domain `aib.etf.unsa.ba` (`static/CNAME`)
  and `hugo.toml`. The Actions build uses that `baseURL`; it does not override it
  with the GitHub Pages project URL.
- The archive `ARCH/` is compromised (WSO/ALFA shells, Tiny File Manager,
  injected spam). Only media and database text were reused. Never deploy it.

## Third-party assets

- Bootstrap 5.3.3 — MIT
- Bootstrap Icons 1.11.3 — MIT
- Leaflet 1.9.4 — BSD-2-Clause
- OpenStreetMap tile data — ODbL, © OpenStreetMap contributors
