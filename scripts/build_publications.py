#!/usr/bin/env python3
"""Build data/publications.yaml from the selected references on People pages."""
from __future__ import annotations

import html
import os
import re

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PEOPLE = os.path.join(ROOT, "content", "people")
OUT = os.path.join(ROOT, "data", "publications.yaml")


def front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    return yaml.safe_load(fm) or {}, body


def clean(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def references(body: str) -> list[str]:
    marker = "<strong>Selected references:</strong>"
    if marker not in body:
        return []
    section = body.split(marker, 1)[1]
    bullets = re.findall(r"^-\s+(.+)$", section, re.M)
    if not bullets:
        bullets = [section]
    return [clean(b) for b in bullets if clean(b)]


def main() -> None:
    entries: list[dict] = []
    seen: set[str] = set()
    for name in sorted(os.listdir(PEOPLE)):
        if not name.endswith(".md") or name == "_index.md":
            continue
        path = os.path.join(PEOPLE, name)
        with open(path, encoding="utf-8") as fh:
            data, body = front_matter(fh.read())
        slug = (data.get("url") or f"/people/{name[:-3]}/").strip("/").split("/")[-1]
        person = data.get("title") or name[:-3]
        weight = data.get("weight") or 999
        for citation in references(body):
            key = re.sub(r"\s+", " ", citation).lower()
            if key in seen:
                continue
            seen.add(key)
            url_match = re.search(r"https?://[^\s)]+", citation)
            url = url_match.group(0).rstrip(".,;") if url_match else ""
            if url_match:
                tail = citation[url_match.end():]
                if tail.startswith(" ") and len(tail) > 1 and tail[1].islower():
                    url = ""
            years = re.findall(r"\b(?:19|20)\d{2}\b", citation)
            entries.append(
                {
                    "citation": citation,
                    "person": person,
                    "slug": slug,
                    "weight": int(weight),
                    "year": years[-1] if years else "",
                    "url": url,
                }
            )

    entries.sort(key=lambda e: (-int(e["year"] or 0), e["weight"], e["citation"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        yaml.safe_dump(entries, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    print(f"publications: {len(entries)} entries -> {OUT}")


if __name__ == "__main__":
    main()
