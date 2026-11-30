#!/usr/bin/env python3
"""Split the archived People page into one Markdown page per person.

Reads the original WordPress page from the SQL dump, extracts each person's
block (photo, bio/research areas, references) and writes:

  content/people/_index.md       group intro (image + quote)
  content/people/<slug>.md       one page per person

Run after scripts/extract.py. Requires beautifulsoup4 and pandoc.
"""
from __future__ import annotations

import os
import re
import sys

import yaml
from bs4 import BeautifulSoup, Tag

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extract  # noqa: E402

CONTENT = os.path.join(extract.ROOT, "content", "people")
PAGE_ID = "11"

PEOPLE = [
    {
        "key": "Prof. Zikrija Avdagic",
        "name": "Zikrija Avdagić",
        "slug": "zikrija-avdagic",
        "role": "Professor and head of the AIB research group",
        "group": "leadership",
        "weight": 1,
        "photo": "/uploads/2013/11/zikrija_avdagic.png",
        "summary": "Professor at the Faculty of Electrical Engineering, University of Sarajevo, and founder of the AIB research group.",
        "cv": "/zikrija-avdagic-cv/",
        "links": [
            ("Official website", "https://people.etf.unsa.ba/~zavdagic/"),
            ("Biography", "https://people.etf.unsa.ba/~zavdagic/Biography.html"),
            ("Google Scholar", "https://scholar.google.com/citations?user=fhbn5fMAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Samir Omanović",
        "name": "Samir Omanović",
        "slug": "samir-omanovic",
        "role": "Professor",
        "group": "research-staff",
        "weight": 2,
        "photo": "/uploads/2014/06/samir_omanovic.jpg",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=hG8--j0AAAAJ&hl=en"),
        ],
    },
    {
        "key": "Dušanka Bošković",
        "name": "Dušanka Bošković",
        "slug": "dusanka-boskovic",
        "role": "Professor",
        "group": "research-staff",
        "weight": 3,
        "photo": "/uploads/2014/06/dusanka_boskovic.jpg",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=nJgWCXoAAAAJ&hl=en"),
            ("ORCID", "https://orcid.org/0000-0002-7535-4693"),
        ],
    },
    {
        "key": "Emir Buza",
        "name": "Emir Buza",
        "slug": "emir-buza",
        "role": "Associate Professor",
        "group": "research-staff",
        "weight": 4,
        "photo": "/uploads/2014/06/emir_buza.jpg",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=R21x0DEAAAAJ&hl=en"),
            ("ORCID", "https://orcid.org/0000-0001-8074-2757"),
        ],
    },
    {
        "key": "Muamer Kafadar",
        "name": "Muamer Kafadar",
        "slug": "muamer-kafadar",
        "role": "Research Assistant",
        "group": "research-staff",
        "weight": 5,
        "photo": "/uploads/2014/06/muamer_kafadar.jpg",
        "links": [],
    },
    {
        "key": "Ingmar Bešić",
        "name": "Ingmar Bešić",
        "slug": "ingmar-besic",
        "role": "Associate Professor",
        "group": "research-staff",
        "weight": 6,
        "photo": "/uploads/2014/06/ingmar_besic.jpg",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=L2KbDNkAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Amila Akagić",
        "name": "Amila Akagić",
        "slug": "amila-akagic",
        "role": "Professor",
        "group": "research-staff",
        "weight": 7,
        "photo": "/uploads/2014/06/amila_akagic.png",
        "links": [
            ("Homepage", "https://sites.google.com/etf.unsa.ba/aakagic/home"),
            ("Google Scholar", "https://scholar.google.com/citations?user=zHE5tRMAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Vedad Letić",
        "name": "Vedad Letić",
        "slug": "vedad-letic",
        "role": "Research Assistant",
        "group": "research-staff",
        "weight": 8,
        "photo": "/uploads/2014/06/vedad_letic.jpg",
        "links": [
            ("ResearchGate", "https://www.researchgate.net/profile/Vedad-Letic-2"),
        ],
    },
    {
        "key": "Lejla Begić Fazlić",
        "name": "Lejla Begić Fazlić",
        "slug": "lejla-begic-fazlic",
        "role": "Senior Researcher",
        "group": "research-staff",
        "weight": 9,
        "photo": "/uploads/2014/06/lejla-begic.jpg",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=xO6cbCgAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Sabina Dacić",
        "name": "Sabina Dacić",
        "slug": "sabina-dacic",
        "role": "Research Assistant",
        "group": "research-staff",
        "weight": 10,
        "photo": "/uploads/2014/06/sabina_dacic.png",
        "links": [],
    },
    {
        "key": "Tamer Bego",
        "name": "Tamer Bego",
        "slug": "tamer-bego",
        "role": "Professor",
        "group": "research-staff",
        "weight": 11,
        "photo": "/uploads/2014/06/tamer_bego.jpg",
        "cv": "https://en.ffsa.unsa.ba/podaci/CV/Tamer_Bego_CV_engl.docx",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=WKv93LsAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Orhan Lepara",
        "name": "Orhan Lepara",
        "slug": "orhan-lepara",
        "role": "Professor",
        "group": "research-staff",
        "weight": 12,
        "photo": "/uploads/2014/06/orhan_lepara.png",
        "cv": "https://fasto.unsa.ba/wp-content/uploads/2026/01/CV_EN_Orhan-Lepara.pdf",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=fQjwaukAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Aida Saračević",
        "name": "Aida Saračević",
        "slug": "aida-saracevic",
        "role": "Assistant Professor",
        "group": "research-staff",
        "weight": 13,
        "photo": "/uploads/2014/06/aida_saracevic.png",
        "links": [
            ("Google Scholar", "https://scholar.google.com/citations?user=nVeyzmkAAAAJ&hl=en"),
        ],
    },
    {
        "key": "Aja Avdagić",
        "name": "Aja Avdagić",
        "slug": "aja-avdagic",
        "role": "MSc, Researcher",
        "group": "research-staff",
        "weight": 14,
        "photo": "/uploads/2016/05/aja-avdagic.png",
        "links": [],
    },
    {
        "key": "Jaume Gimeneze",
        "name": "Jaume Gimeneze",
        "slug": "jaume-gimeneze",
        "role": "Telecommunications Engineer",
        "group": "research-staff",
        "weight": 15,
        "photo": "/uploads/2016/05/jaume-gimeneze.png",
        "links": [],
    },
    {
        "key": "Kora Avdagić",
        "name": "Kora Avdagić",
        "slug": "kora-avdagic",
        "role": "Doctor of Pharmacy",
        "group": "research-staff",
        "weight": 16,
        "photo": "/uploads/2016/05/kora-avdagic.png",
        "links": [],
    },
    {
        "key": "Zoran Čoralić",
        "name": "Zoran Čoralić",
        "slug": "zoran-coralic",
        "role": "Doctor of Pharmacy",
        "group": "research-staff",
        "weight": 17,
        "photo": "/uploads/2016/05/zoran-coralic.png",
        "links": [],
    },
    {
        "key": "Sabina Muratović",
        "name": "Sabina Muratović",
        "slug": "sabina-muratovic",
        "role": "Research Assistant",
        "group": "research-staff",
        "weight": 18,
        "photo": "/uploads/2016/05/sabina-muratovic.png",
        "links": [],
    },
]


def norm(text: str) -> str:
    return " ".join(text.split())


def is_person_heading(tag: Tag, keys: list[str]) -> bool:
    text = norm(tag.get_text(" ", strip=True)).lower()
    return any(key.lower() in text for key in keys)


def person_photo(heading: Tag, fallback: str) -> str:
    img = heading.find("img") or heading.find_previous("img")
    if not img:
        return fallback
    src = img.get("src", "")
    return extract.rewrite_urls(src)


def content_markdown(heading: Tag, keys: list[str]) -> str:
    pieces: list[str] = []
    for sibling in heading.next_siblings:
        if isinstance(sibling, Tag):
            if sibling.name == "h3":
                if is_person_heading(sibling, keys):
                    break
                continue
        pieces.append(str(sibling))

    fragment = BeautifulSoup("".join(pieces), "lxml")
    for tag in fragment.find_all(["img", "h3", "ul"]):
        tag.decompose()
    body_html = str(fragment)

    md = extract.pandoc(body_html)
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    md = re.sub(r"\*{4,}", "**", md)
    md = re.sub(r"\*\*\s*\*\*", "**", md)
    # Unwrap bold labels, then remove every leftover "**" marker.
    md = re.sub(
        r"\*\*\s*(Research Areas?|Latest three references|References)\s*:?\s*\*\*\s*:?",
        r"\1:",
        md,
        flags=re.I,
    )
    md = md.replace("**", "")
    # Rebuild the labels as HTML so the rest of the text can stay plain.
    md = re.sub(
        r"(?i)\bResearch Areas?\s*:\s*",
        "<strong>Research areas:</strong> ",
        md,
    )
    md = re.sub(
        r"(?i)\b(?:Latest three references|References)\s*:\s*",
        "\n\n<strong>Selected references:</strong>\n\n",
        md,
    )
    md = md.replace("</strong> :", "</strong>")
    md = re.sub(r"(</strong>)[ \t]+", r"\1 ", md)
    md = re.sub(
        r"(<strong>Selected references:</strong>\s*\n+)\s*:?\s*-\s*",
        r"\1- ",
        md,
    )
    marker = "<strong>Selected references:</strong>"
    if marker in md:
        head, refs = md.split(marker, 1)
        refs = re.sub(r"\s+-\s+(?=[A-ZČĆŠŽĐ(])", "\n- ", refs)
        md = head + marker + refs
    md = md.replace(
        "<strong>Selected references:</strong>\n- ",
        "<strong>Selected references:</strong>\n\n- ",
    )
    md = re.sub(r"\[\]\([^)]*\)", "", md)
    md = re.sub(r"!\[\]\([^)]*\)", "", md)
    md = re.sub(r"<a\b[^>]*>\s*</a>", "", md, flags=re.I)
    md = re.sub(r"[ \t]+$", "", md, flags=re.M)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def parse_references(text: str) -> list[str]:
    text = re.sub(r"\s+-\s+(?=[A-ZČĆŠŽĐ(])", "\n- ", text)
    bullets = re.findall(r"^-\s+(.+)$", text, re.M)
    if not bullets and text.strip():
        bullets = [text]
    refs = []
    for bullet in bullets:
        bullet = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", bullet)
        bullet = re.sub(r"<[^>]+>", " ", bullet)
        bullet = re.sub(r"\s+", " ", bullet).strip().strip("-").strip()
        if bullet:
            refs.append(bullet)
    return refs


def make_summary(body: str) -> str:
    if "<strong>Research areas:</strong>" in body:
        text = body.split("<strong>Research areas:</strong>", 1)[1]
        text = text.split("<strong>Selected references:</strong>", 1)[0]
    else:
        text = body
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 180:
        text = text[:177].rsplit(" ", 1)[0].rstrip(".,;") + "…"
    return text


def add_person(page: dict, soup: BeautifulSoup, keys: list[str]) -> list[str]:
    heading = None
    for h3 in soup.find_all("h3"):
        if page["key"].lower() in norm(h3.get_text(" ", strip=True)).lower():
            heading = h3
            break
    if heading is None:
        raise SystemExit(f"heading not found: {page['key']}")

    md = content_markdown(heading, keys)
    marker = "<strong>Selected references:</strong>"
    if marker in md:
        body, refs_text = md.split(marker, 1)
        refs = parse_references(refs_text)
    else:
        body, refs = md, []
    body = body.strip()
    photo = page.get("photo") or person_photo(heading, "")

    front: dict[str, object] = {
        "title": page["name"],
        "url": f"/people/{page['slug']}/",
        "slug": page["slug"],
        "description": f"{page['name']} - {page['role']} at the AIB laboratory.",
        "group": page["group"],
        "role": page["role"],
        "photo": photo,
        "photo_alt": page["name"],
        "weight": page["weight"],
        "summary": page.get("summary") or make_summary(body),
    }
    if page.get("cv"):
        front["cv"] = page["cv"]
    if page["links"]:
        front["links"] = [{"label": label, "url": url} for label, url in page["links"]]

    front_text = yaml.safe_dump(front, sort_keys=False, allow_unicode=True, default_flow_style=False)
    path = os.path.join(CONTENT, f"{page['slug']}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("---\n" + front_text + "---\n\n" + body + "\n")
    print(f"people: {page['slug']} ({len(body)} chars, {len(refs)} refs)")
    return refs


def main() -> None:
    sql = extract.read_sql()
    posts = extract.rows_for_table(sql, "wp_posts")
    row = next((row for row in posts if row[0] == PAGE_ID), None)
    if not row:
        raise SystemExit("People page not found in the SQL dump")

    soup = BeautifulSoup(extract.rewrite_urls(extract.unescape(row[4])), "lxml")
    keys = [person["key"] for person in PEOPLE]

    os.makedirs(CONTENT, exist_ok=True)
    legacy: list[dict] = []
    for person in PEOPLE:
        refs = add_person(person, soup, keys)
        for citation in refs:
            years = re.findall(r"\b(?:19|20)\d{2}\b", citation)
            url_match = re.search(r"https?://[^\s)]+", citation)
            url = url_match.group(0).rstrip(".,;") if url_match else ""
            if url_match:
                tail = citation[url_match.end():]
                if tail.startswith(" ") and len(tail) > 1 and tail[1].islower():
                    url = ""
            legacy.append(
                {
                    "citation": citation,
                    "person": person["name"],
                    "slug": person["slug"],
                    "weight": person["weight"],
                    "year": years[-1] if years else "",
                    "url": url,
                }
            )
    legacy.sort(key=lambda item: (-int(item["year"] or 0), item["weight"], item["citation"]))
    data_dir = os.path.join(extract.ROOT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "legacy_publications.yaml"), "w", encoding="utf-8") as fh:
        yaml.safe_dump(legacy, fh, allow_unicode=True, sort_keys=False, default_flow_style=False)
    print(f"legacy publications: {len(legacy)}")

    group_image = soup.find("img", alt="people")
    image_src = extract.rewrite_urls(group_image.get("src", "")) if group_image else ""
    intro = f"""---
title: "People"
url: "/people/"
description: "Researchers, staff and collaborators of the AIB laboratory."
---

<img src="{image_src}" class="size-full wp-image-177" width="888" height="878" alt="AIB research group structure: management, laboratory and extended research groups" />

> The fight against cancer is a marathon and requires the integration of multidisciplinary knowledge and involvement of various scientists
"""
    with open(os.path.join(CONTENT, "_index.md"), "w", encoding="utf-8") as fh:
        fh.write(intro)
    print("people: _index.md")


if __name__ == "__main__":
    main()
