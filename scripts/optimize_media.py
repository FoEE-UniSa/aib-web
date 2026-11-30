#!/usr/bin/env python3
"""Resize and recompress large raster images under static/."""
from __future__ import annotations

import os
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TARGETS = [os.path.join(ROOT, "static", "uploads"), os.path.join(ROOT, "static", "img")]
MAX_WIDTH = 900


def main() -> None:
    saved = 0
    for base in TARGETS:
        for dirpath, _dirnames, filenames in os.walk(base):
            for name in filenames:
                if not name.lower().endswith((".png", ".jpg", ".jpeg")):
                    continue
                path = os.path.join(dirpath, name)
                before = os.path.getsize(path)
                if before < 150 * 1024:
                    continue
                image = Image.open(path)
                if image.width > MAX_WIDTH:
                    height = round(image.height * MAX_WIDTH / image.width)
                    image = image.resize((MAX_WIDTH, height), Image.LANCZOS)
                suffix = os.path.splitext(path)[1]
                with tempfile.NamedTemporaryFile(dir=dirpath, suffix=suffix, delete=False) as tmp:
                    temp_path = tmp.name
                try:
                    if suffix.lower() == ".png":
                        image.save(temp_path, optimize=True)
                    else:
                        image.convert("RGB").save(temp_path, quality=85, optimize=True)
                    after = os.path.getsize(temp_path)
                    if after < before:
                        os.replace(temp_path, path)
                        saved += before - after
                        print(f"{before/1024:7.1f} -> {after/1024:7.1f} KB  {os.path.relpath(path, ROOT)}")
                    else:
                        os.remove(temp_path)
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
    print(f"saved {saved/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
