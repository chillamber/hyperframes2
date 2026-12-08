from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from adgen.creative.normalize import OUT_SIZE, Box, extract_products

BG = (247, 247, 245)


def _post(tmp_path: Path) -> Path:
    """Two 'shoes' on a flat background, one with a white inner part, plus a logo corner."""
    a = np.full((600, 800, 3), BG, dtype=np.uint8)
    a[100:200, 450:750] = (20, 20, 20)  # right shoe, first row
    a[100:200, 50:350] = (200, 30, 30)  # left shoe, first row
    a[130:170, 100:300] = (255, 255, 255)  # white panel inside the left shoe: must stay
    a[205:215, 200:210] = (20, 20, 20)  # a loose lace just under the left shoe
    a[350:450, 200:600] = (30, 90, 200)  # second row
    a[10:60, 740:790] = (0, 0, 0)  # "logo", masked out
    path = tmp_path / "post.jpg"
    Image.fromarray(a).save(path, quality=95)
    return path


def test_extract_products_order_alpha_and_mask(tmp_path: Path):
    src = _post(tmp_path)
    items = extract_products(src, mask_out=(Box(730, 0, 800, 70),), min_area=2000, canvas=False)
    assert len(items) == 3  # logo gone, lace joined its shoe
    left, right, bottom = items
    assert np.asarray(left)[50, 150, 0] > 150  # red, so reading order is left, right, bottom
    assert np.asarray(right)[50, 150, 0] < 60
    assert np.asarray(bottom)[50, 200, 2] > 150
    la = np.asarray(left.getchannel("A"))
    assert la[50, 150] == 255  # white panel inside the shoe is opaque
    assert left.height >= 110  # the lace is part of the cut-out


def test_extract_products_canvas_size_and_determinism(tmp_path: Path):
    src = _post(tmp_path)
    a = extract_products(src, min_area=2000)
    b = extract_products(src, min_area=2000)
    assert all(im.size == OUT_SIZE and im.mode == "RGBA" for im in a)
    assert [im.tobytes() for im in a] == [im.tobytes() for im in b]
    assert np.asarray(a[0].getchannel("A"))[0, 0] == 0  # transparent corner
