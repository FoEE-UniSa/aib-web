#!/usr/bin/env python3
"""Remove media files under static/uploads that nothing references."""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UPLOADS = os.path.join(ROOT, "static", "uploads")
SCAN_DIRS = [
    os.path.join(ROOT, "content"),
    os.path.join(ROOT, "data"),
    os.path.join(ROOT, "layouts"),
]
PATTERN = re.compile(r"uploads/[^\s\"')<>,]+")


def referenced() -> set[str]:
    refs: set[str] = set()
    for base in SCAN_DIRS:
        for dirpath, _dirnames, filenames in os.walk(base):
            for name in filenames:
                if not name.endswith((".md", ".html", ".json", ".yaml", ".yml", ".css", ".js")):
                    continue
                path = os.path.join(dirpath, name)
                text = open(path, encoding="utf-8", errors="replace").read()
                for match in PATTERN.findall(text):
                    refs.add(match.strip().rstrip(".,;:"))
    return refs


def main() -> None:
    if not os.path.isdir(UPLOADS):
        sys.exit("missing static/uploads")
    refs = referenced()
    removed = 0
    freed = 0
    for dirpath, _dirnames, filenames in os.walk(UPLOADS, topdown=False):
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, os.path.join(ROOT, "static")).replace(os.sep, "/")
            if rel not in refs:
                size = os.path.getsize(path)
                os.remove(path)
                removed += 1
                freed += size
        if not os.listdir(dirpath):
            os.rmdir(dirpath)
    print(f"pruned {removed} files, freed {freed / 1024 / 1024:.1f} MB, kept {len(refs)} references")


if __name__ == "__main__":
    main()
