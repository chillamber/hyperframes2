"""Cut products out of flat-background images. No AI: background is removed by colour.

Pure functions: image in, images out (or path in, paths out). No network.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

# Final catalogue cut-out size: every product is centred on this transparent canvas.
OUT_SIZE = (1600, 760)


@dataclass(frozen=True)
class Box:
    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def w(self) -> int:
        return self.x1 - self.x0

    @property
    def h(self) -> int:
        return self.y1 - self.y0


def estimate_bg(rgb: np.ndarray) -> np.ndarray:
    """Background colour = median of the image border (2 px)."""
    border = np.concatenate(
        [
            rgb[:2].reshape(-1, 3),
            rgb[-2:].reshape(-1, 3),
            rgb[:, :2].reshape(-1, 3),
            rgb[:, -2:].reshape(-1, 3),
        ]
    )
    return np.median(border, axis=0)


def _flood_from_edges(near_bg: np.ndarray) -> np.ndarray:
    """Pixels of `near_bg` connected to the image border (4-connectivity)."""
    h, w = near_bg.shape
    seen = np.zeros_like(near_bg)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near_bg[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near_bg[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and near_bg[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def alpha_mask(img: Image.Image, tol: float = 5.0, soft: float = 10.0) -> np.ndarray:
    """Alpha in 0..1. Background is what is close to the border colour AND touches the border,
    so white parts inside a product stay opaque. Edges get a soft ramp over `soft` units."""
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    bg = estimate_bg(rgb)
    dist = np.abs(rgb - bg).max(axis=2)
    outside = _flood_from_edges(dist <= tol)
    # Soft edge: pixels just outside the hard mask fade in with distance from bg.
    ramp = np.clip((dist - tol) / soft, 0.0, 1.0)
    alpha = np.where(outside, 0.0, 1.0)
    edge = _dilate(outside, 1) & ~outside
    alpha = np.where(edge, np.maximum(ramp, 0.35), alpha)
    return alpha.astype(np.float32)


def _dilate(mask: np.ndarray, r: int) -> np.ndarray:
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
    return out


def _components(mask: np.ndarray) -> list[Box]:
    """Bounding boxes of 8-connected components of a (small) boolean mask."""
    h, w = mask.shape
    label = np.zeros((h, w), dtype=np.int32)
    boxes: list[Box] = []
    for sy in range(h):
        for sx in range(w):
            if not mask[sy, sx] or label[sy, sx]:
                continue
            n = len(boxes) + 1
            label[sy, sx] = n
            q = deque([(sy, sx)])
            x0, y0, x1, y1 = sx, sy, sx, sy
            while q:
                y, x = q.popleft()
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
                for ny in (y - 1, y, y + 1):
                    for nx in (x - 1, x, x + 1):
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not label[ny, nx]:
                            label[ny, nx] = n
                            q.append((ny, nx))
            boxes.append(Box(x0, y0, x1 + 1, y1 + 1))
    return boxes


def _box_gap(a: Box, b: Box) -> int:
    dx = max(0, max(a.x0, b.x0) - min(a.x1, b.x1))
    dy = max(0, max(a.y0, b.y0) - min(a.y1, b.y1))
    return max(dx, dy)


def _union(a: Box, b: Box) -> Box:
    return Box(min(a.x0, b.x0), min(a.y0, b.y0), max(a.x1, b.x1), max(a.y1, b.y1))


def find_items(alpha: np.ndarray, min_area: int = 4000, attach: int = 40) -> list[Box]:
    """Boxes of separate products in an alpha mask, in reading order (rows top to bottom,
    left to right). Small loose parts (laces, pull tabs) within `attach` px join the nearest
    product; products that merely sit close to each other stay separate."""
    s = 4  # work on a 1/4 scale mask: fast enough in pure Python
    h, w = alpha.shape
    small = alpha[: h - h % s, : w - w % s].reshape(h // s, s, w // s, s).max(axis=(1, 3)) > 0.5
    found = [Box(b.x0 * s, b.y0 * s, b.x1 * s, b.y1 * s) for b in _components(small)]
    boxes = [b for b in found if b.w * b.h >= min_area]
    for frag in (b for b in found if b.w * b.h < min_area and b.w * b.h >= 4 * s * s):
        near = sorted(range(len(boxes)), key=lambda i: _box_gap(boxes[i], frag))
        if near and _box_gap(boxes[near[0]], frag) <= attach:
            boxes[near[0]] = _union(boxes[near[0]], frag)
    # Reading order: group into rows by vertical overlap of centres.
    boxes.sort(key=lambda b: (b.y0 + b.y1) / 2)
    rows: list[list[Box]] = []
    for b in boxes:
        cy = (b.y0 + b.y1) / 2
        if rows and abs(cy - np.mean([(r.y0 + r.y1) / 2 for r in rows[-1]])) < b.h * 0.5:
            rows[-1].append(b)
        else:
            rows.append([b])
    return [b for row in rows for b in sorted(row, key=lambda b: b.x0)]


def cutout(img: Image.Image, alpha: np.ndarray, box: Box, pad: int = 6) -> Image.Image:
    """RGBA crop of one product, tight to its alpha, outside pixels fully transparent."""
    h, w = alpha.shape
    x0, y0 = max(0, box.x0 - pad), max(0, box.y0 - pad)
    x1, y1 = min(w, box.x1 + pad), min(h, box.y1 + pad)
    a = (alpha[y0:y1, x0:x1] * 255).astype(np.uint8)
    rgba = np.dstack([np.asarray(img.convert("RGB"))[y0:y1, x0:x1], a])
    piece = Image.fromarray(rgba, "RGBA")
    bbox = piece.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    return piece.crop(bbox) if bbox else piece


def fit_canvas(
    piece: Image.Image, size: tuple[int, int] = OUT_SIZE, margin: float = 0.04
) -> Image.Image:
    """Scale a cut-out to fit `size` (keeping aspect) and centre it on a transparent canvas."""
    cw, ch = size
    avail_w, avail_h = cw * (1 - 2 * margin), ch * (1 - 2 * margin)
    k = min(avail_w / piece.width, avail_h / piece.height)
    scaled = piece.resize(
        (max(1, round(piece.width * k)), max(1, round(piece.height * k))), Image.LANCZOS
    )
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(scaled, ((cw - scaled.width) // 2, (ch - scaled.height) // 2), scaled)
    return canvas


def extract_products(
    src: Path,
    region: Box | None = None,
    mask_out: tuple[Box, ...] = (),
    min_area: int = 4000,
    canvas: bool = True,
) -> list[Image.Image]:
    """All products in an image, in reading order: 1600×760 transparent PNGs, or tight
    cut-outs at source resolution with `canvas=False` (no upscaling of small sources).

    `region` limits the search (e.g. above a text block); `mask_out` boxes (logos, badges)
    are painted with the background colour first."""
    img = Image.open(src).convert("RGB")
    arr = np.asarray(img).copy()
    bg = estimate_bg(arr.astype(np.float32)).astype(np.uint8)
    if region is not None:
        keep = np.zeros(arr.shape[:2], dtype=bool)
        keep[region.y0 : region.y1, region.x0 : region.x1] = True
        arr[~keep] = bg
    for b in mask_out:
        arr[b.y0 : b.y1, b.x0 : b.x1] = bg
    img = Image.fromarray(arr)
    alpha = alpha_mask(img)
    pieces = [cutout(img, alpha, b) for b in find_items(alpha, min_area=min_area)]
    return [fit_canvas(p) for p in pieces] if canvas else pieces
