#!/usr/bin/env bash
set -euo pipefail

mkdir -p static/images/posters
shopt -s nullglob
for pdf in static/files/posters/*.pdf; do
  name=$(basename "$pdf" .pdf)
  pdftoppm -f 1 -l 1 -singlefile -jpeg -scale-to-x 420 -scale-to-y -1 "$pdf" "static/images/posters/$name" >/dev/null 2>&1 || echo "thumbnail failed: $pdf"
done
