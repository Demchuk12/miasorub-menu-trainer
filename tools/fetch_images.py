#!/usr/bin/env python3
"""Завантажує фото страв з miasorub.ua і зменшує їх до 480 px WebP у images/<id>.webp.

Запуск із кореня проєкту:  python3 tools/fetch_images.py
Потрібен Pillow (pip install pillow). Уже наявні файли пропускаються;
щоб оновити фото, видали відповідний файл з images/.
"""
import io, json, pathlib, urllib.request
from PIL import Image

API = "https://miasorub.ua/ternopil/wp-json/wc/store/v1/products?per_page=100&page={}"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "images"
SKIP_CATS = {"Безкоштовні позиції", "Подарунки"}
UA = {"User-Agent": "Mozilla/5.0"}


def products():
    for page in range(1, 10):
        req = urllib.request.Request(API.format(page), headers=UA)
        chunk = json.load(urllib.request.urlopen(req, timeout=30))
        if not chunk:
            return
        yield from chunk


def main():
    OUT.mkdir(exist_ok=True)
    done = skipped = 0
    for p in products():
        if any(c["name"] in SKIP_CATS for c in p["categories"]) or not p["images"]:
            continue
        dest = OUT / f"{p['id']}.webp"
        if dest.exists():
            skipped += 1
            continue
        req = urllib.request.Request(p["images"][0]["src"], headers=UA)
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read()))
        im = im.convert("RGB")
        im.thumbnail((480, 480 * 3), Image.LANCZOS)
        im.save(dest, "WEBP", quality=72, method=6)
        done += 1
        print(f"{p['id']}: {p['name']}")
    print(f"Готово: нових {done}, уже були {skipped}.")


if __name__ == "__main__":
    main()
