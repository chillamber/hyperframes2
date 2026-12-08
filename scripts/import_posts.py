"""Build a client's catalogue from finished product posts (one model per post, flat background).

    uv run python scripts/import_posts.py clients/ubs /path/to/posts

Reads   clients/<c>/catalog/posts.tsv  (post, brand, model, tags, gender, sizes, note)
Writes  clients/<c>/catalog/<brand-model>/<post>-<n>.png  one tight transparent cut-out per shoe
        (kept at post resolution: upscaling to 1600×760 adds bytes, not detail)
        clients/<c>/catalog.csv                           one row per cut-out

Prices are kept from the existing catalog.csv when brand + model match.
The default region/mask boxes fit 1080×1350 posts with the shoes above y≈1075, a logo at the
top right and an optional badge at the top left (the UBS post layout).
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from adgen.config import CATALOG_COLUMNS, slugify
from adgen.creative.normalize import Box, extract_products

REGION = Box(0, 0, 1080, 1075)
MASK_OUT = (Box(880, 20, 1060, 200), Box(40, 30, 200, 200))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("client", type=Path)
    ap.add_argument("posts", type=Path, help="folder with <post>.jpg files")
    args = ap.parse_args()
    root: Path = args.client
    cat_dir = root / "catalog"

    old_prices: dict[tuple[str, str], str] = {}
    old_csv = root / "catalog.csv"
    if old_csv.is_file():
        with old_csv.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("price_lek"):
                    old_prices[(r["brand"], r["model"])] = r["price_lek"]

    with (cat_dir / "posts.tsv").open(encoding="utf-8", newline="") as f:
        posts = list(csv.DictReader(f, delimiter="\t"))

    rows: list[dict[str, str]] = []
    for p in sorted(posts, key=lambda p: (p["brand"].casefold(), p["model"].casefold(), p["post"])):
        src = args.posts / f"{p['post']}.jpg"
        out_dir = cat_dir / slugify(f"{p['brand']} {p['model']}")
        out_dir.mkdir(parents=True, exist_ok=True)
        items = extract_products(src, region=REGION, mask_out=MASK_OUT, canvas=False)
        print(f"{p['post']:>20}  {p['brand']} {p['model']}: {len(items)}")
        for n, img in enumerate(items, start=1):
            colorway = f"{p['post']}-{n}"
            out = out_dir / f"{slugify(colorway)}.png"
            img.save(out, optimize=True)
            rows.append(
                {
                    "file": out.relative_to(cat_dir).as_posix(),
                    "brand": p["brand"],
                    "model": p["model"],
                    "colorway": colorway,
                    "gender": p["gender"],
                    "sizes": p["sizes"],
                    "price_lek": old_prices.get((p["brand"], p["model"]), ""),
                    "tags": p["tags"],
                }
            )

    with old_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CATALOG_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} cut-outs from {len(posts)} posts -> {old_csv}")


if __name__ == "__main__":
    main()
