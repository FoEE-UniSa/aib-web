# AIB website

Static Hugo site for the AIB laboratory at the Faculty of Electrical Engineering,
University of Sarajevo.

<https://aib.etf.unsa.ba/>

## Build

```sh
hugo --minify
```

Output: `public/`. The GitHub Actions workflow refreshes publications from Google
Scholar and generates poster thumbnails before building.

Local poster thumbnails:

```sh
./scripts/posters.sh
```

Manual publications refresh:

```sh
python3 scripts/scholar.py
```

## Structure

```
content/          Markdown pages
data/             scholar.yaml, publications.yaml, world.json
layouts/          Hugo templates
static/           CSS, JS, fonts, Bootstrap, Leaflet, images, uploads
scripts/          Scholar refresh
hugo.toml         Site configuration
```

## Content types

- People: role, affiliation, profile links, optional education, positions and awards.
- Projects: code, period, funder, coordinator, partners and documentation URL.
- Publications: authors, venue, year, citations and Google Scholar link.
- News: date and optional author.

Shortcodes: `person-meta`, `project-meta`, `publications`.

## Deployment

Push to `main`. GitHub Actions builds and deploys `public/` to GitHub Pages.
