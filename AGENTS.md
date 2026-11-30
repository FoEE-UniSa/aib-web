# AGENTS.md

Static Hugo site for the AIB laboratory at the Faculty of Electrical Engineering,
University of Sarajevo.

## Commands

```sh
hugo server             # local preview
hugo --minify           # production build -> public/
python3 scripts/scholar.py  # refresh publications
./scripts/posters.sh        # generate poster thumbnails
```

## Structure

```
content/people/       individual person pages
content/projects/     project pages
content/publications/ publications page
content/news/         news
data/scholar.yaml
data/publications.yaml
data/world.json
layouts/              Hugo templates
static/               CSS, JS, fonts, Bootstrap, Leaflet, images, uploads
```

## Content

Markdown with YAML front matter.

People fields: `title`, `slug`, `url`, `group`, `role`, `photo`, `photo_alt`,
`weight`, `summary`, `affiliation`, optional `orcid`, `research_interests`,
`education`, `positions`, `awards`, `cv` and `links`.

Project fields: `code`, `document`, optional `period`, `funder`, `coordinator`
and `partners`.

Publications are in `data/publications.yaml`, generated from the Google Scholar
links on People pages.

Shortcodes: `person-meta`, `project-meta`, `publications`.

## Deployment

Push to `main`. `.github/workflows/deploy.yml` runs `scripts/scholar.py`, then
`hugo --minify`, and deploys `public/` to GitHub Pages.

## Commits

Conventional Commits. Author: `Ernedin Zajko <ezajko@root.ba>`.
