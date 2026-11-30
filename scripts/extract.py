#!/usr/bin/env python3
"""Build Hugo content from the archived WordPress dump.

Reads   ../ARCH/aibdb.sql
Writes  content/**/*.md        (Markdown, pandoc for HTML pages)
        data/world.json        (map locations for the Leaflet shortcode)
Copies  uploads/               (media only, the "-" malware folders are skipped)

Run from the Hugo project root:  python3 scripts/extract.py
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARCH = os.path.normpath(os.path.join(ROOT, "..", "ARCH"))
SQL_PATH = os.path.join(ARCH, "aibdb.sql")
UPLOADS_SRC = os.path.join(ARCH, "aib_etf_unsa_ba", "wp-content", "uploads")
CONTENT = os.path.join(ROOT, "content")
DATA = os.path.join(ROOT, "data")
UPLOADS_DST = os.path.join(ROOT, "static", "uploads")
STATIC_IMG = os.path.join(ROOT, "static", "img")

SAFE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".pdf", ".doc", ".docx", ".zip"}

PAGE_STATUS = {"publish", "trash"}

# page id -> (url, output path, kind)
# kind: page | project | section
LAYOUT = {
    "2": ("/sample-page/", "sample-page.md", "page"),
    "5": ("/about/", "about.md", "page"),
    "7": ("/contact/", "contact.md", "page"),
    "9": ("/courses/", "courses.md", "page"),
    "11": ("/people/", "people/_index.md", "section"),
    "14": ("/zikrija-avdagic-cv/", "zikrija-avdagic-cv.md", "page"),
    "19": ("/projects/", "projects/_index.md", "section"),
    "61": ("/projects/posters/", "posters/_index.md", "section"),
    "77": ("/aib-in-world/", "aib-in-world.md", "page"),
    "307": ("/gallery/", "gallery.md", "page"),
}

# WordPress project pages, in the order they were listed on the Projects page.
PROJECT_ORDER = ["37", "39", "21", "23", "25", "27", "29", "31", "33", "35", "210"]

# Iframes are kept as raw HTML. Pandoc tries to read their remote content, so
# never convert these pages with pandoc.
IFRAME_PAGES = set(PROJECT_ORDER) | {"14"}

MAP_PAGE = "77"

SKIP_PAGES = {"2", "11", "14"}  # Sample Page, People and CV (split/managed separately)

DESCRIPTIONS = {
    "5": "AIB is a research laboratory at the Faculty of Electrical Engineering, University of Sarajevo, working on artificial intelligence, bioinformatics and biomedical engineering.",
    "7": "Address, email and phone contacts of the AIB laboratory.",
    "9": "Courses in artificial intelligence, bioinformatics and related fields.",
    "11": "Researchers, staff and collaborators of the AIB laboratory.",
    "14": "Curriculum vitae of Prof. Zikrija Avdagic.",
    "19": "Research and academic projects of the AIB laboratory.",
    "61": "Conference posters presented by AIB researchers.",
    "77": "Map of AIB research and academic collaborations around the world.",
    "307": "Photo gallery of the AIB laboratory.",
}

COURSES_MD = """\
## BSC

- [Artificial Intelligence](http://c2.etf.unsa.ba/course/view.php?id=120)

## MSC

- [Methods and Applications of Artificial Intelligence](http://c2.etf.unsa.ba/course/view.php?id=221)
- [Decision Support Systems](http://c2.etf.unsa.ba/course/view.php?id=224)
- [Computing Algorithms in Bioinformatics](http://c2.etf.unsa.ba/course/view.php?id=226)
- [Computer Systems in Real Time](http://c2.etf.unsa.ba/course/view.php?id=220)

## DSC

- [Advanced Methods in Artificial Intelligence](http://c2.etf.unsa.ba/course/view.php?id=289)
- Bioinformatics
- GIS (Geographic Information Systems)
"""

CONTACT_MD = """\
**Address:** Elektrotehnički fakultet Sarajevo, Zmaja od Bosne bb, Kampus Univerziteta u Sarajevu, 71000 Sarajevo

**Email:** [zikrija.avdagic@etf.unsa.ba](mailto:zikrija.avdagic@etf.unsa.ba)

**Mobile:** [+387&nbsp;61&nbsp;726&nbsp;288](tel:+38761726288)

**Phone:** [+387&nbsp;33&nbsp;250&nbsp;737](tel:+38733250737)

**Fax:** +387 33 250 725
"""


def read_sql() -> str:
    with open(SQL_PATH, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def split_tuples(block: str):
    i = block.index("(")
    depth = 0
    cur: list[str] = []
    in_str = False
    esc = False
    for ch in block[i:]:
        if in_str:
            cur.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == "'":
                in_str = False
            continue
        if ch == "'":
            in_str = True
            cur.append(ch)
        elif ch == "(":
            depth += 1
            if depth > 1:
                cur.append(ch)
        elif ch == ")":
            depth -= 1
            if depth == 0:
                yield "".join(cur)
                cur = []
            else:
                cur.append(ch)
        elif depth >= 1:
            cur.append(ch)


def parse_fields(t: str) -> list[str]:
    fields: list[str] = []
    cur: list[str] = []
    in_str = False
    esc = False
    for ch in t:
        if in_str:
            if esc:
                cur.append("\\")
                cur.append(ch)
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == "'":
                in_str = False
            else:
                cur.append(ch)
        else:
            if ch == "'":
                in_str = True
            elif ch == ",":
                fields.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
    fields.append("".join(cur))
    return fields


def unescape(s: str) -> str:
    table = {
        "0": "\0",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "b": "\b",
        "Z": "\x1a",
        "\\": "\\",
        "'": "'",
        '"': '"',
    }
    out: list[str] = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            out.append(table.get(s[i + 1], s[i + 1]))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def rows_for_table(sql: str, table: str) -> list[list[str]]:
    marker = f"INSERT INTO `{table}` VALUES "
    rows: list[list[str]] = []
    pos = 0
    while True:
        found = sql.find(marker, pos)
        if found < 0:
            break
        start = found + len(marker)
        end = sql.index(";\n", start)
        for t in split_tuples(sql[start:end]):
            fields = parse_fields(t)
            if len(fields) >= 23:
                rows.append(fields)
        pos = end
    return rows


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def rewrite_urls(content: str) -> str:
    content = content.replace("http://aib.etf.unsa.ba/wp-content/uploads/", "uploads/")
    content = content.replace("https://aib.etf.unsa.ba/wp-content/uploads/", "uploads/")
    content = content.replace("http://aib.etf.unsa.ba/", "")
    content = content.replace("https://aib.etf.unsa.ba/", "")
    content = re.sub(r"https?://aib\.etf\.unsa\.ba(?=[\"'\s])", "", content)
    content = content.replace("http://aib.etf.unsa.ba", ".")
    content = content.replace("https://aib.etf.unsa.ba", ".")
    return content
    return content


def pandoc(html_body: str) -> str:
    result = subprocess.run(
        ["pandoc", "-f", "html", "-t", "gfm", "--wrap=none"],
        input=html_body,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


def demote_headings(md: str) -> str:
    # The page title is the single h1; content headings start at h2.
    md = re.sub(r"\*\*\s*\*\*", "", md)
    md = re.sub(r"^# (?!#)", "## ", md, flags=re.M)
    # "## **Title**" -> "## Title"
    md = re.sub(r"^(#{2,6})\s+\*\*(.+?)\*\*\s*$", r"\1 \2", md, flags=re.M)
    # The old editor sometimes put a non-breaking space before a heading.
    md = re.sub(r"^[^\S\r\n]+(?=#{2,6}\s)", "", md, flags=re.M)
    # Drop empty headings produced by the old editor.
    md = re.sub(r"^#{2,6}\s*$", "", md, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def patch_about(md: str) -> str:
    # The old editor wrote bullet-like lines as one paragraph; render them as
    # a real list for readability and screen readers.
    for marker in ("\\- the analysis of high through-put", "\\- to "):
        start = md.find(marker)
        if start < 0:
            continue
        end = md.find("\n\n", start)
        if end < 0:
            end = len(md)
        block = md[start:end]
        if block.startswith("\\- "):
            block = block[3:]
        parts = re.split(r",\s+(?:and\s+)?-\s+", block)
        items = [part.strip().rstrip(",").strip() for part in parts if part.strip()]
        new = "\n".join("- " + item for item in items)
        md = md[:start] + new + md[end:]
    return md


def patch_people(md: str) -> str:
    # Inline colours from the old theme do not work in dark mode.
    md = re.sub(r"<span[^>]*>", "", md)
    md = md.replace("</span>", "")
    # Page title is h1; every section and person is an h2.
    md = re.sub(r"^[^\S\r\n]+(?=###\s)", "", md, flags=re.M)
    md = re.sub(r"^###\s+", "## ", md, flags=re.M)
    md = re.sub(
        r"^## (The fight against cancer.*)$",
        r"> \1",
        md,
        flags=re.M,
    )
    md = re.sub(r"^[^\S\r\n]+(?=#{2,6}\s)", "", md, flags=re.M)
    md = re.sub(r"^#{1,6}\s*$", "", md, flags=re.M)
    # Normalise bold markers from the old editor: stray "**" made literal
    # asterisks appear in the rendered Markdown.
    md = re.sub(r"\*{4,}", "**", md)
    md = re.sub(r"\*\*([^\s*](?:[^*\n]*?[^\s*])?)\*\*", r"<strong>\1</strong>", md)
    md = md.replace("**", "")
    md = re.sub(
        r"^([ \t]*)(Research Areas?):\s*",
        r"\1<strong>\2:</strong> ",
        md,
        flags=re.M,
    )
    # The original photo of Prof. Avdagic was never archived.
    md = re.sub(
        r"^[^\S\r\n]*<img[^>]*zikrija_avdagic\.png[^>]*>[^\S\r\n]*$",
        "",
        md,
        flags=re.M,
    )
    return re.sub(r"\n{3,}", "\n\n", md).strip()




def add_noopener(body: str) -> str:
    def repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        if re.search(r"\brel=", tag):
            return tag
        return tag[:-1] + ' rel="noopener">'

    return re.sub(r"<a\b[^>]*\btarget=\"_blank\"[^>]*>", repl, body)


def patch_iframe(body: str, title: str) -> str:
    safe = html.escape(title, quote=True)
    body = body.replace("<iframe ", f'<iframe title="{safe}" loading="lazy" ', 1)
    return body


def patch_posters(md: str) -> str:
    md = re.sub(r"^`\s*`\s*$\n*", "", md, flags=re.M)
    lines = md.splitlines()
    out: list[str] = []
    for line in lines:
        if line.strip() == "|  |  |  |":
            out.append("| Date | Event | Title |")
        elif re.fullmatch(r"\|-+\|-+\|-+\|", line.strip()):
            out.append("|---|---|---|")
        elif line.strip() == "| **Date** | **Event** | **Title** |":
            continue
        else:
            out.append(line)
    return "\n".join(out).strip()


def extract_world(sql: str) -> None:
    posts = rows_for_table(sql, "wp_posts")
    page = next((f for f in posts if f[0] == MAP_PAGE), None)
    if not page:
        sys.exit("map page not found")
    js = unescape(page[4])

    def json_array(name: str) -> list[dict]:
        m = re.search(rf"var {name} = \[(.*?)\n\];", js, re.S)
        if not m:
            sys.exit(f"map array {name} not found")
        body = m.group(1)
        items = []
        for obj in re.findall(r"\{(.*?)\}", body, re.S):
            item: dict[str, object] = {}
            for key, val in re.findall(r"(\w+)\s*:\s*'((?:[^'\\]|\\.)*)'", obj):
                item[key] = val.replace("\\'", "'").replace("\\\\", "\\")
            for key in ("lat", "lon"):
                m2 = re.search(rf"{key}\s*:\s*(-?[0-9.]+)", obj)
                if m2:
                    item[key] = float(m2.group(1))
            for key in ("name", "year", "title", "support"):
                if key in item and isinstance(item[key], str):
                    item[key] = html.unescape(re.sub(r"<[^>]+>", "", item[key])).strip()
            items.append(item)
        return items

    locations = [
        {
            "cat": "home",
            "lat": 43.856705,
            "lon": 18.398419,
            "name": "AIB at etf.unsa.ba",
            "year": "",
            "title": "",
            "support": "",
        }
    ]
    for item in json_array("research_academic"):
        item["cat"] = "research"
        locations.append(item)
    for item in json_array("tempus"):
        item["cat"] = "tempus"
        locations.append(item)

    data = {
        "categories": [
            {
                "id": "home",
                "name": "AIB - ETF Sarajevo",
                "icon": "uploads/2014/04/aib.png",
                "size": 32,
            },
            {
                "id": "research",
                "name": "Research and Academic cooperation",
                "icon": "uploads/2014/04/marker_green.png",
                "size": 24,
            },
            {
                "id": "tempus",
                "name": "Tempus Projects",
                "icon": "uploads/2014/06/marker_red.png",
                "size": 24,
            },
        ],
        "locations": locations,
    }
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "world.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print(f"map: {len(locations)} locations -> data/world.json")


def build_pages() -> None:
    sql = read_sql()
    posts = rows_for_table(sql, "wp_posts")
    for dirpath, _dirnames, filenames in os.walk(CONTENT):
        for name in filenames:
            if name.endswith(".html"):
                os.remove(os.path.join(dirpath, name))
    stale = os.path.join(CONTENT, "sample-page.md")
    if os.path.exists(stale):
        os.remove(stale)

    written = 0
    for f in posts:
        pid, ptype, status = f[0], f[20], f[7]
        if ptype != "page" or status not in PAGE_STATUS or pid in SKIP_PAGES:
            continue

        title = unescape(f[5]).strip()
        slug = unescape(f[11]).strip() or slugify(title)
        body_html = rewrite_urls(unescape(f[4]).replace("\r\n", "\n"))

        if pid == MAP_PAGE:
            url, out_path, kind = LAYOUT[pid]
            body = "{{< world-map >}}"
        elif pid in IFRAME_PAGES:
            url, out_path, kind = LAYOUT.get(
                pid,
                (f"/{slug}/", f"projects/{slug}.md", "project"),
            )
            document = ""
            match = re.search(r'<iframe[^>]+src="([^"]+)"', body_html)
            if match:
                document = match.group(1)
            body = ""
        elif pid in LAYOUT:
            url, out_path, kind = LAYOUT[pid]
            if pid == "19":
                body = ""
            elif pid == "9":
                body = COURSES_MD
            elif pid == "7":
                body = CONTACT_MD
            else:
                body = pandoc(body_html)
            body = demote_headings(body)
            if pid == "5":
                body = patch_about(body)
            if pid == "61":
                body = patch_posters(body)
            if pid == "11":
                body = patch_people(body)
                body = body.replace(
                    'alt="people"',
                    'alt="AIB research group structure: management, laboratory and extended research groups"',
                )
            if pid == "307":
                body = ""
        else:
            url = f"/{slug}/"
            out_path = f"projects/{slug}.md"
            kind = "project"
            body = patch_iframe(body_html, title)

        front: dict[str, object] = {"title": title, "url": url}
        if pid in DESCRIPTIONS:
            front["description"] = DESCRIPTIONS[pid]
        if kind == "project":
            front["weight"] = PROJECT_ORDER.index(pid) + 1
            code = re.match(r"([A-Z]{1,3}\d{2})", title)
            if code:
                front["code"] = code.group(1)
            front["status"] = "archived"
            if document:
                front["document"] = document
        if pid in ("5", "9"):
            front["toc"] = True
        if pid == MAP_PAGE or pid == "61":
            front["wide"] = True

        body = add_noopener(body)
        fm = "---\n" + "".join(
            f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in front.items()
        ) + "---\n"
        dest = os.path.join(CONTENT, out_path)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(fm + "\n" + body + "\n")
        written += 1

    news = os.path.join(CONTENT, "news", "_index.md")
    if not os.path.exists(news):
        os.makedirs(os.path.dirname(news), exist_ok=True)
        with open(news, "w", encoding="utf-8") as fh:
            fh.write(
                '---\ntitle: "News"\nurl: "/news/"\n'
                'description: "News and updates from the AIB laboratory."\n---\n'
            )

    search = os.path.join(CONTENT, "search.md")
    with open(search, "w", encoding="utf-8") as fh:
        fh.write(
            '---\ntitle: "Search"\nurl: "/search/"\nlayout: "search"\n'
            'description: "Search the AIB website."\n---\n'
        )

    print(f"content: {written} pages -> {CONTENT}")


def copy_uploads() -> None:
    if not os.path.isdir(UPLOADS_SRC):
        sys.exit(f"missing uploads: {UPLOADS_SRC}")
    copied = 0
    for dirpath, dirnames, filenames in os.walk(UPLOADS_SRC):
        dirnames[:] = [d for d in dirnames if d != "-"]
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            if ext not in SAFE_EXT:
                continue
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, UPLOADS_SRC)
            dst = os.path.join(UPLOADS_DST, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
    print(f"uploads: {copied} media files -> {UPLOADS_DST}")


def copy_logo() -> None:
    os.makedirs(STATIC_IMG, exist_ok=True)
    theme = os.path.join(ARCH, "aib_etf_unsa_ba", "wp-content", "themes", "point")
    shutil.copy2(
        os.path.join(ARCH, "aib_etf_unsa_ba", "aib_logo.png"),
        os.path.join(STATIC_IMG, "aib_logo.png"),
    )
    for name in ("favicon.png", "apple-touch-icon.png"):
        source = os.path.join(theme, name)
        if os.path.exists(source):
            shutil.copy2(source, os.path.join(STATIC_IMG, name))


if __name__ == "__main__":
    extract_world(read_sql())
    build_pages()
    copy_uploads()
    copy_logo()
