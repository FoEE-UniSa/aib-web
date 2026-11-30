#!/usr/bin/env python3
"""Normalize cached Google Scholar publications and attach them to people."""
from __future__ import annotations

import os
import re
import sys
import unicodedata

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PEOPLE = os.path.join(ROOT, "content", "people")
SCHOLAR = os.path.join(ROOT, "data", "scholar.yaml")
MANUAL = os.path.join(ROOT, "data", "manual_publications.yaml")
OUT = os.path.join(ROOT, "data", "publications.yaml")

ALIASES = {
    "aida-saracevic": ["hajdarpasic"],
    "lejla-begic-fazlic": ["begic"],
}


def strip_accents(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )


def normal(text: str) -> str:
    text = strip_accents(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_people() -> list[dict]:
    people = []
    for name in sorted(os.listdir(PEOPLE)):
        if not name.endswith(".md") or name == "_index.md":
            continue
        path = os.path.join(PEOPLE, name)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if not text.startswith("---"):
            continue
        _, fm, _ = text.split("---", 2)
        data = yaml.safe_load(fm) or {}
        url = data.get("url") or f"/people/{name[:-3]}/"
        slug = url.strip("/").split("/")[-1]
        full_name = data.get("title") or name[:-3]
        parts = normal(full_name).split()
        if not parts:
            continue
        surname = parts[-1]
        surnames = {surname, *ALIASES.get(slug, [])}
        people.append(
            {
                "slug": slug,
                "name": full_name,
                "initial": parts[0][0],
                "surnames": {normal(s) for s in surnames},
                "weight": int(data.get("weight") or 999),
            }
        )
    return people


def match_people(authors: str, people: list[dict], owner: str) -> list[str]:
    found = {owner}
    for chunk in authors.split(","):
        tokens = re.findall(r"[A-Za-zÀ-ž.]+", chunk)
        if len(tokens) < 2:
            continue
        initial = strip_accents(tokens[0])[0].lower()
        surname = normal(tokens[-1])
        for person in people:
            if initial == person["initial"] and surname in person["surnames"]:
                found.add(person["slug"])
    return [p["slug"] for p in people if p["slug"] in found]


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", strip_accents(text).lower()).strip("-")
    return slug[:80] or "publication"


def main() -> None:
    if not os.path.exists(SCHOLAR):
        sys.exit(f"missing {SCHOLAR}; run scripts/fetch_scholar.py first")
    with open(SCHOLAR, encoding="utf-8") as fh:
        profiles = yaml.safe_load(fh) or []
    people = load_people()
    weights = {person["slug"]: person["weight"] for person in people}

    entries: dict[str, dict] = {}
    for profile in profiles:
        owner = profile["slug"]
        for publication in profile.get("publications", []):
            title = re.sub(r"\s+", " ", publication.get("title") or "").strip()
            if not title:
                continue
            key = normal(title)
            if not key:
                continue
            year_text = str(publication.get("year") or "")
            year = int(year_text) if year_text.isdigit() else 0
            cited_text = str(publication.get("cited_by") or "0")
            cited = int(cited_text) if cited_text.isdigit() else 0
            venue = re.sub(r"[,\s·]*\b(?:19|20)\d{2}\s*$", "", publication.get("venue") or "").strip(" ,·")
            matched = match_people(publication.get("authors") or "", people, owner)
            if key in entries:
                existing = entries[key]
                existing["people"] = sorted(
                    set(existing["people"]) | set(matched),
                    key=lambda slug: (weights.get(slug, 999), slug),
                )
                existing["cited_by"] = max(existing["cited_by"], cited)
                continue
            entries[key] = {
                "id": slugify(f"{title} {year}") if year else slugify(title),
                "title": title,
                "authors": publication.get("authors") or "",
                "venue": venue,
                "year": year,
                "cited_by": cited,
                "scholar_url": publication.get("scholar_url") or "",
                "url": publication.get("scholar_url") or "",
                "people": sorted(matched, key=lambda slug: (weights.get(slug, 999), slug)),
            }

    if os.path.exists(MANUAL):
        with open(MANUAL, encoding="utf-8") as fh:
            manual = yaml.safe_load(fh) or []
        for publication in manual:
            title = re.sub(r"\s+", " ", publication.get("title") or "").strip()
            if not title:
                continue
            key = normal(title)
            year_text = str(publication.get("year") or "")
            year = int(year_text) if year_text.isdigit() else 0
            cited_text = str(publication.get("cited_by") or "0")
            cited = int(cited_text) if cited_text.isdigit() else 0
            venue = re.sub(r"[,\s·]*\b(?:19|20)\d{2}\s*$", "", publication.get("venue") or "").strip(" ,·")
            manual_people = [slug for slug in (publication.get("people") or []) if slug in weights]
            url = publication.get("url") or publication.get("scholar_url") or ""
            if key in entries:
                existing = entries[key]
                existing["people"] = sorted(
                    set(existing["people"]) | set(manual_people),
                    key=lambda slug: (weights.get(slug, 999), slug),
                )
                if venue:
                    existing["venue"] = venue
                if year:
                    existing["year"] = year
                if url:
                    existing["url"] = url
                continue
            entries[key] = {
                "id": slugify(f"{title} {year}") if year else slugify(title),
                "title": title,
                "authors": publication.get("authors") or "",
                "venue": venue,
                "year": year,
                "cited_by": cited,
                "scholar_url": publication.get("scholar_url") or "",
                "url": url,
                "people": sorted(manual_people, key=lambda slug: (weights.get(slug, 999), slug)),
            }

    used: dict[str, int] = {}
    result = []
    for entry in sorted(entries.values(), key=lambda item: (-item["year"], normal(item["title"]))):
        base = entry["id"]
        used[base] = used.get(base, 0) + 1
        if used[base] > 1:
            entry["id"] = f"{base}-{used[base]}"
        result.append(entry)

    with open(OUT, "w", encoding="utf-8") as fh:
        yaml.safe_dump(result, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    print(f"publications: {len(result)} unique entries from {len(profiles)} Scholar profiles")


if __name__ == "__main__":
    main()
