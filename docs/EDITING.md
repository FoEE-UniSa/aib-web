# Editing the AIB website

The site is built with Hugo. Content lives in `content/`, images and PDFs in
`static/uploads/`, and the templates in `layouts/`. No database or CMS is
required.

## Local preview

```sh
hugo server
```

Open <http://localhost:1313/>. The site rebuilds automatically when you save a
file.

## Add a news item

```sh
hugo new content news/my-news-title.md
```

Edit the generated file:

```yaml
---
title: "My news title"
date: 2026-12-01
description: "One sentence for search engines and social previews."
draft: false
---

Write the text here. Use Markdown.
```

The item appears on `/news/` and in the latest-news block on the home page.

## Add a person

```sh
hugo new content people/first-last.md
```

Fill in the front matter:

- `title` — the person's name.
- `url` — `/people/first-last/`.
- `group` — `leadership` or `research-staff`.
- `role` — current position.
- `photo` — `/uploads/YYYY/MM/photo.jpg`.
- `weight` — ordering inside the group.
- `summary` — one or two sentences for the People cards.
- `links` — Google Scholar, ORCID, homepage, etc.
- `cv` — optional local path or external CV URL.

Put the photo in `static/uploads/YYYY/MM/` and reference it in front matter.

The body uses two labels:

```md
<strong>Research areas:</strong> ...

<strong>Selected references:</strong>

- Citation one.
- Citation two.
```

## Add or refresh a publication

Publications are fetched from Google Scholar profiles and cached in
`data/scholar.yaml`. The normalized list is `data/publications.yaml`.

```sh
make scholar   # refresh the Scholar cache + rebuild normalized data
```

Google Scholar has no API and may block automated requests, so the refresh is a
maintenance/scheduled job, not part of the deploy build.

To add a publication that is missing from Scholar, add it to
`data/manual_publications.yaml`:

```yaml
- title: "Paper title"
  authors: "A. Author, B. Author"
  venue: "Conference or journal"
  year: 2024
  cited_by: 0
  url: "https://doi.org/..."
  people: ["samir-omanovic"]
```

Then run:

```sh
python3 scripts/build_publications.py
```

Person pages automatically show the publications assigned to their slug.

## Add or edit a project

Project pages live in `content/projects/`. They are archived pages that preserve
the original project title and code. To add a new project:

1. Create `content/projects/my-project.md`.
2. Set `title`, `url`, `code`, `weight`, and `status` in front matter.
3. Add a short description in the body.

The project list is generated from this section and ordered by `weight`.

## Images and media

- Put images and PDFs in `static/uploads/`.
- In front matter use `/uploads/...`.
- In Markdown content use `uploads/...` (the site uses a `<base>` element for
  the deployment path).
- Keep photos reasonably small (max 900 px wide is enough for this site).
- Remove unused media with:

```sh
python3 scripts/prune_media.py
python3 scripts/optimize_media.py
```

## Build and check

```sh
make build     # hugo --minify -> public/
make check     # internal links, HTML validation
make scholar   # refresh Google Scholar publication cache
```

`make check` needs Node.js and runs `npm ci`? Install the tooling once with:

```sh
npm install
```

## Deployment

Push to `main`. GitHub Actions builds the site, runs the checks, and deploys to
GitHub Pages at <https://aib.etf.unsa.ba/>.
