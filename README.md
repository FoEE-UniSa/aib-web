# aib.etf.unsa.ba — static Hugo rebuild

Static rebuild of the AIB laboratory website. The content was extracted from the
archived WordPress database and rebuilt with Hugo, Bootstrap 5 and Leaflet. No
PHP and no WordPress code from the old site is used or deployed.

This repository contains the generated Markdown, media and Hugo templates. The
WordPress SQL dump is **not** committed; the migration scripts are only needed
when re-extracting from the archive.

## Build

```sh
hugo --minify
```

Output is written to `public/`. The GitHub Actions workflow
`.github/workflows/deploy.yml` builds the same output and deploys it to GitHub
Pages on every push to `main`.

## Migration from the WordPress archive

Only needed when re-extracting from `../ARCH/aibdb.sql`:

```sh
python3 scripts/extract.py       # pages + uploads + data/world.json
python3 scripts/split_people.py  # one Markdown page per person
hugo --minify
```

Requirements: Python 3, Pandoc, `beautifulsoup4`, `PyYAML` and `lxml`.

`scripts/extract.py` overwrites the migrated pages in `content/`. Do not run it
again after editing content by hand. `content/zikrija-avdagic-cv.md` is
maintained manually.

## Structure

```
content/
  about.md, contact.md, courses.md, aib-in-world.md, ...
  people/            section index + one Markdown page per person
  projects/          section + one page per project
  posters/           section index
  news/              empty news content type, ready for posts
data/world.json      map categories and locations
layouts/             Hugo templates
static/              CSS, JS, Bootstrap, Bootstrap Icons, Leaflet, media
scripts/             WordPress SQL -> Markdown migration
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
- Projects, People and Posters are Hugo sections/content types. People are split
  into individual pages with photo, role, research areas, selected references
  and verified profile links.
- News is an empty content type. Add `content/news/<slug>.md` with `date`,
  `title` and body; the list and home page pick it up automatically.

## Online references recovered

- The missing photo of Prof. Zikrija Avdagić was recovered from his official
  website (`people.etf.unsa.ba/~zavdagic`) and saved as
  `uploads/2013/11/zikrija_avdagic.png`.
- Verified Google Scholar, ORCID, personal homepage and ResearchGate links were
  added where available.
- CV links: local CV for Zikrija Avdagić, external CVs for Tamer Bego and Orhan
  Lepara.

## Notes and known gaps

- Project detail pages embed Google Docs documents from the original site. Some
  of those documents have since been deleted by their owner; the page shows a
  notice and a direct link.
- The Gallery page was empty in the archive and is not linked from the main
  navigation.
- Map tiles require internet access. No tile API key is used; OpenStreetMap
  attribution is included. Leaflet is vendored locally.
- The site is configured for the custom domain `aib.etf.unsa.ba` (`static/CNAME`).
  If Pages is served from a different domain or a project path, adjust the
  `baseURL` in `hugo.toml`; the Actions build also passes the Pages base URL.

## Security

The source archive (`ARCH/`) is compromised: it contains WSO/ALFA web shells,
a Tiny File Manager backdoor and injected spam links. Only media files and
database text were reused. Never deploy `ARCH/aib_etf_unsa_ba` or restore the
old MySQL dump as-is.

## Third-party assets

- Bootstrap 5.3.3 — MIT
- Bootstrap Icons 1.11.3 — MIT
- Leaflet 1.9.4 — BSD-2-Clause
- OpenStreetMap tile data — ODbL, © OpenStreetMap contributors
