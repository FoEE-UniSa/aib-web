#!/usr/bin/env python3
"""Static checks for the built site: links, images, iframes, headings, IDs."""
from __future__ import annotations

import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PUBLIC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "public")
SITE = "https://aib.etf.unsa.ba"
ATTR = re.compile(r"(?:href|src)=(\"[^\"]*\"|'[^']*'|[^\s>]+)")
CSS_URL = re.compile(r"url\([\"']?([^)\"']+)")
IMG = re.compile(r"<img\b[^>]*>", re.I)
IFRAME = re.compile(r"<iframe\b[^>]*>", re.I)
H1 = re.compile(r"<h1[ >]", re.I)
ID = re.compile(r"\bid=(\"([^\"]*)\"|'([^']*)'|([^\s>]+))")
BASE = re.compile(r"<base\b[^>]*href=(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)


def attr_value(raw: str) -> str:
    return raw[1:-1] if raw[:1] in ("'", '"') else raw


def main() -> None:
    if not os.path.isdir(PUBLIC):
        sys.exit(f"{PUBLIC} not found; run hugo first")

    errors: list[str] = []
    checked = 0
    pages = 0

    for dirpath, _dirnames, filenames in os.walk(PUBLIC):
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, PUBLIC)
            if name.lower().endswith(".php"):
                errors.append(f"PHP file in build: {rel}")
            if not name.endswith((".html", ".css")):
                continue
            text = open(path, encoding="utf-8", errors="replace").read()

            if name.endswith(".html"):
                pages += 1
                if len(H1.findall(text)) != 1:
                    errors.append(f"{rel}: expected exactly one h1, found {len(H1.findall(text))}")

                ids = [a[1] or a[2] or a[3] for a in ID.findall(text)]
                dupes = {i for i in ids if ids.count(i) > 1}
                if dupes:
                    errors.append(f"{rel}: duplicate ids {sorted(dupes)}")

                for img in IMG.findall(text):
                    if not re.search(r"\balt=", img, re.I):
                        errors.append(f"{rel}: img without alt: {img[:100]}")

                for iframe in IFRAME.findall(text):
                    if not re.search(r"\btitle=", iframe, re.I):
                        errors.append(f"{rel}: iframe without title: {iframe[:100]}")

                if "http://aib.etf.unsa.ba" in text:
                    errors.append(f"{rel}: insecure aib.etf.unsa.ba link")

                if "/aib-web/" in text:
                    errors.append(f"{rel}: GitHub Pages project path leaked into the custom domain build")

                base_match = BASE.search(text)
                base = attr_value(base_match.group(1)) if base_match else SITE + "/"
                urls = [attr_value(m.group(1)) for m in ATTR.finditer(text)]
            else:
                base = SITE + "/" + os.path.dirname(rel).replace(os.sep, "/") + "/"
                urls = [m.group(1) for m in CSS_URL.finditer(text)]

            for raw in urls:
                raw = raw.strip()
                if raw.startswith(("mailto:", "tel:", "#", "javascript:", "data:")):
                    continue
                absolute = urllib.parse.urljoin(base, raw)
                parsed = urllib.parse.urlparse(absolute)
                if parsed.scheme not in ("http", "https"):
                    continue
                if parsed.netloc and parsed.netloc != "aib.etf.unsa.ba":
                    continue
                checked += 1
                target = parsed.path
                if target.endswith("/"):
                    target += "index.html"
                local = os.path.join(PUBLIC, target.lstrip("/"))
                if not os.path.exists(local):
                    errors.append(f"{rel}: broken local link {raw} -> {target}")

    print(f"checked {pages} pages, {checked} internal URLs")
    if errors:
        for error in errors[:100]:
            print("ERROR", error)
        print(f"{len(errors)} error(s)")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
