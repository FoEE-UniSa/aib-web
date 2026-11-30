#!/usr/bin/env python3
"""Refresh publications from the Google Scholar profiles linked on People pages."""
from __future__ import annotations

import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

import yaml
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PEOPLE = os.path.join(ROOT, "content", "people")
CACHE = os.path.join(ROOT, "data", "scholar.yaml")
OUT = os.path.join(ROOT, "data", "publications.yaml")
BASE = "https://scholar.google.com"
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

ALIASES = {
    "aida-saracevic": ["hajdarpasic"],
    "lejla-begic-fazlic": ["begic"],
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def strip_accents(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )


def normal(text: str) -> str:
    text = strip_accents(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def front_matter(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if not text.startswith("---"):
        return {}
    _, fm, _ = text.split("---", 2)
    return yaml.safe_load(fm) or {}


def discover_profiles() -> dict[str, tuple[str, str]]:
    profiles = {}
    for name in sorted(os.listdir(PEOPLE)):
        if not name.endswith(".md") or name == "_index.md":
            continue
        data = front_matter(os.path.join(PEOPLE, name))
        slug = data.get("slug") or name[:-3]
        person = data.get("title") or name[:-3]
        for link in data.get("links") or []:
            url = link.get("url") or ""
            if "scholar.google." not in url or "user=" not in url:
                continue
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            scholar_id = (query.get("user") or [""])[0]
            if scholar_id:
                profiles[slug] = (person, scholar_id)
                break
    return profiles


def fetch(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_profile(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    rows = soup.select("tr.gsc_a_tr")
    publications = []
    for row in rows:
        title_tag = row.select_one("a.gsc_a_at")
        if not title_tag:
            continue
        grays = row.select(".gs_gray")
        year_tag = row.select_one(".gsc_a_h")
        cited_tag = row.select_one(".gsc_a_ac")
        year = clean(year_tag.get_text(" ", strip=True)) if year_tag else ""
        venue = clean(grays[1].get_text(" ", strip=True)) if len(grays) > 1 else ""
        if year:
            venue = re.sub(rf",\s*{re.escape(year)}\s*$", "", venue).strip(" ,")
        publications.append(
            {
                "title": clean(title_tag.get_text(" ", strip=True)),
                "authors": clean(grays[0].get_text(" ", strip=True)) if grays else "",
                "venue": venue,
                "year": year,
                "cited_by": clean(cited_tag.get_text(" ", strip=True)) if cited_tag else "",
                "scholar_url": BASE + title_tag.get("href", ""),
            }
        )
    return publications


def fetch_profile(scholar_id: str) -> list[dict]:
    all_publications: list[dict] = []
    start = 0
    for _ in range(6):
        url = f"{BASE}/citations?user={scholar_id}&hl=en&cstart={start}&pagesize=100"
        html = fetch(url)
        if "unusual traffic" in html.lower() or "not a robot" in html.lower():
            raise RuntimeError("Google Scholar blocked the request")
        page = parse_profile(html)
        if not page:
            break
        all_publications.extend(page)
        if len(page) < 100:
            break
        start += 100
        time.sleep(2)
    return all_publications


def load_cache() -> dict:
    if not os.path.exists(CACHE):
        return {}
    with open(CACHE, encoding="utf-8") as fh:
        return {entry["slug"]: entry for entry in yaml.safe_load(fh) or []}


def refresh_profiles() -> list[dict]:
    profiles = discover_profiles()
    if not profiles:
        sys.exit("no Google Scholar links found on People pages")
    cache = load_cache()
    result = []
    for slug, (name, scholar_id) in profiles.items():
        print(f"scholar: {slug} ({scholar_id}) ...", end=" ", flush=True)
        try:
            publications = fetch_profile(scholar_id)
            result.append(
                {
                    "slug": slug,
                    "name": name,
                    "scholar_id": scholar_id,
                    "fetched": date.today().isoformat(),
                    "publications": publications,
                }
            )
            print(f"{len(publications)} publications")
        except (urllib.error.URLError, RuntimeError, TimeoutError) as error:
            old = cache.get(slug)
            if old:
                result.append(old)
                print(f"failed ({error}); kept cached {len(old.get('publications', []))}")
            else:
                print(f"failed ({error}); skipped")
        time.sleep(2)
    if not any(entry.get("publications") for entry in result):
        sys.exit("no publications fetched and no cache available")
    with open(CACHE, "w", encoding="utf-8") as fh:
        yaml.safe_dump(result, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    return result


def load_people() -> list[dict]:
    people = []
    for name in sorted(os.listdir(PEOPLE)):
        if not name.endswith(".md") or name == "_index.md":
            continue
        data = front_matter(os.path.join(PEOPLE, name))
        url = data.get("url") or f"/people/{name[:-3]}/"
        slug = url.strip("/").split("/")[-1]
        full_name = data.get("title") or name[:-3]
        parts = normal(full_name).split()
        if not parts:
            continue
        surnames = {parts[-1], *ALIASES.get(slug, [])}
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


def normalize(profiles: list[dict]) -> list[dict]:
    people = load_people()
    weights = {person["slug"]: person["weight"] for person in people}
    entries: dict[str, dict] = {}
    for profile in profiles:
        owner = profile["slug"]
        for publication in profile.get("publications", []):
            title = clean(publication.get("title") or "")
            if not title:
                continue
            key = normal(title)
            if not key:
                continue
            year_text = str(publication.get("year") or "")
            year = int(year_text) if year_text.isdigit() else 0
            cited_text = str(publication.get("cited_by") or "0")
            cited = int(cited_text) if cited_text.isdigit() else 0
            venue = re.sub(
                r"[,\s·]*\b(?:19|20)\d{2}\s*$", "", publication.get("venue") or ""
            ).strip(" ,·")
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
                "url": publication.get("scholar_url") or "",
                "people": sorted(matched, key=lambda slug: (weights.get(slug, 999), slug)),
            }

    used: dict[str, int] = {}
    result = []
    for entry in sorted(entries.values(), key=lambda item: (-item["year"], normal(item["title"]))):
        base = entry["id"]
        used[base] = used.get(base, 0) + 1
        if used[base] > 1:
            entry["id"] = f"{base}-{used[base]}"
        result.append(entry)
    return result


def main() -> None:
    if "--cache-only" in sys.argv:
        profiles = list(load_cache().values())
        if not profiles:
            sys.exit("no Scholar cache available")
    else:
        profiles = refresh_profiles()
    publications = normalize(profiles)
    with open(OUT, "w", encoding="utf-8") as fh:
        yaml.safe_dump(publications, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    print(f"publications: {len(publications)} unique entries from {len(profiles)} profiles")


if __name__ == "__main__":
    main()
