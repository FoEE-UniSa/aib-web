#!/usr/bin/env python3
"""Fetch publication lists from Google Scholar profiles and cache them.

This is a maintenance script, not part of the normal build. Google Scholar does
not provide an API, blocks aggressive clients and rate-limits requests. Run it
occasionally (or from the scheduled workflow) and commit data/scholar.yaml.
If a profile cannot be fetched, the previous cached profile is kept.
"""
from __future__ import annotations

import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date

import yaml
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "scholar.yaml")
CACHE = os.path.join(ROOT, "data", "scholar.yaml")
BASE = "https://scholar.google.com"
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

PROFILES = {
    "zikrija-avdagic": ("Zikrija Avdagić", "fhbn5fMAAAAJ"),
    "samir-omanovic": ("Samir Omanović", "hG8--j0AAAAJ"),
    "dusanka-boskovic": ("Dušanka Bošković", "nJgWCXoAAAAJ"),
    "emir-buza": ("Emir Buza", "R21x0DEAAAAJ"),
    "ingmar-besic": ("Ingmar Bešić", "L2KbDNkAAAAJ"),
    "amila-akagic": ("Amila Akagić", "zHE5tRMAAAAJ"),
    "lejla-begic-fazlic": ("Lejla Begić Fazlić", "xO6cbCgAAAAJ"),
    "tamer-bego": ("Tamer Bego", "WKv93LsAAAAJ"),
    "orhan-lepara": ("Orhan Lepara", "fQjwaukAAAAJ"),
    "aida-saracevic": ("Aida Saračević", "nVeyzmkAAAAJ"),
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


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
        url = (
            f"{BASE}/citations?user={scholar_id}&hl=en"
            f"&cstart={start}&pagesize=100"
        )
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


def main() -> None:
    cache = load_cache()
    result = []
    for slug, (name, scholar_id) in PROFILES.items():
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

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        yaml.safe_dump(result, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    total = sum(len(entry["publications"]) for entry in result)
    print(f"scholar cache: {len(result)} profiles, {total} publications -> {OUT}")


if __name__ == "__main__":
    main()
