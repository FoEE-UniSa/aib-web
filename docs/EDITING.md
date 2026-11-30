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

## Add a publication

Publications are compiled automatically from the `Selected references` lists
on People pages:

```sh
python3 scripts/build_publications.py
```

Add the citation as a bullet under `Selected references` on the person page,
then run the command. The Publications page reads `data/publications.yaml`.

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
make build   # hugo --minify -> public/
make check   # internal links, HTML validation
```

`make check` needs Node.js and runs `npm ci`? Install the tooling once with:

```sh
npm install
```

## Deployment

Push to `main`. GitHub Actions builds the site, runs the checks, and deploys to
GitHub Pages at <https://aib.etf.unsa.ba/>.
