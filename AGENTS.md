# AGENTS.md

Static Hugo site for the AIB laboratory at the Faculty of Electrical Engineering,
University of Sarajevo.

## Commands

```sh
hugo server     # local preview
hugo --minify   # production build -> public/
```

## Structure

```
content/people/       individual person pages
content/projects/     project pages
content/publications/ publications page
content/news/         news
data/publications.yaml
data/selected_references.yaml
data/world.json
layouts/              Hugo templates
static/               CSS, JS, fonts, Bootstrap, Leaflet, images, uploads
```

## Content

Markdown with YAML front matter.

People fields: `title`, `slug`, `url`, `group`, `role`, `photo`, `photo_alt`,
`weight`, `summary`, optional `cv` and `links`.

Project pages contain the original Google Docs URLs in `document`.

Publications are in `data/publications.yaml`. Selected references are in
`data/selected_references.yaml`.

## Deployment

Push to `main`. `.github/workflows/deploy.yml` runs `hugo --minify` and deploys
`public/` to GitHub Pages.

## Commits

Conventional Commits. Author: `Ernedin Zajko <ezajko@root.ba>`.
