# AIB website

Static Hugo site for the AIB laboratory at the Faculty of Electrical Engineering,
University of Sarajevo.

<https://aib.etf.unsa.ba/>

## Build

```sh
hugo --minify
```

Output: `public/`.

## Structure

```
content/          Markdown pages
data/             publications.yaml, selected_references.yaml, world.json
layouts/          Hugo templates
static/           CSS, JS, fonts, Bootstrap, Leaflet, images, uploads
hugo.toml         Site configuration
```

## Deployment

Push to `main`. GitHub Actions builds and deploys `public/` to GitHub Pages.
