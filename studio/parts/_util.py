"""Shared helpers for parts: colour resolution, palette-safe mixing, cleanup.

Tags used in every parts module:
  [recipe] = number taken from docs/research/recipes.md
  [tuned]  = number the artist picked by eye on the sample works (2026-11-29)
"""
from __future__ import annotations

import math

import numpy as np

from ..canvas import TRANSPARENT, Canvas
from ..palette import srgb_to_oklab, oklab_to_srgb


def colors(defaults: dict, override: dict | None) -> dict:
    """Merge a part's default colour names with caller overrides."""
    out = dict(defaults)
    if override:
        out.update(override)
    return out


def rng(seed) -> np.random.Generator:
    return np.random.default_rng(seed)


def mix_index(pal, a, b, t: float) -> int:
    """Palette index nearest to the OKLab mix ``(1-t)*a + t*b`` (recipes §14:
    mix, then map back to the palette; never let off-palette colours in)."""
    la, lb = pal.lab[pal.index(a)], pal.lab[pal.index(b)]
    rgb = oklab_to_srgb((1 - t) * la + t * lb)
    return int(pal.nearest(np.clip(np.round(rgb), 0, 255)))


def tint_lut(pal, toward, amount: float, lighten: float = 0.0,
             exclude=(), candidates=None) -> np.ndarray:
    """256-entry LUT mapping each palette index to the nearest palette colour
    after mixing it ``amount`` toward colour ``toward`` (OKLab) and adding
    ``lighten`` to L. Used for glow rings, fog, night grading, reflections.
    Transparent stays transparent. Indices in ``exclude`` map to themselves.
    ``candidates``: optional colour refs the result may use (each source
    colour may always stay itself), e.g. only warm colours for lamp light,
    so an indigo wall never turns grey-blue under a yellow lamp."""
    lut = np.arange(256, dtype=np.uint8)
    lab = pal.lab.copy()
    target = pal.lab[pal.index(toward)]
    lab = (1 - amount) * lab + amount * target
    lab[:, 0] = np.clip(lab[:, 0] + lighten, 0, 1)
    rgb = np.clip(np.round(oklab_to_srgb(lab)), 0, 255)
    if candidates is None:
        lut[:len(pal)] = pal.nearest(rgb)
    else:
        cand = np.array(sorted({pal.index(k) for k in candidates}))
        tlab = srgb_to_oklab(rgb)
        for i in range(len(pal)):
            ids = np.union1d(cand, [i])
            d = ((pal.lab[ids] - tlab[i]) ** 2).sum(-1)
            j = int(ids[np.argmin(d)])
            # never darker than the source when lightening
            lut[i] = j if (lighten < 0 or pal.lab[j, 0] >= pal.lab[i, 0] - 1e-6) else i
    for e in exclude:
        i = pal.index(e)
        lut[i] = i
    return lut


def apply_lut(c: Canvas, lut: np.ndarray, mask: np.ndarray | None = None) -> Canvas:
    """Remap pixels through ``lut`` (optionally only where ``mask``)."""
    if mask is None:
        c.data = lut[c.data]
    else:
        c.data[mask] = lut[c.data[mask]]
    return c


def disc_mask(w: int, h: int, cx: float, cy: float, r: float) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + r * 0.8


def remove_orphans(c: Canvas, rect=None, keep=(), passes: int = 1) -> Canvas:
    """Recipe §0: a pixel with 0 same-colour 4-neighbours becomes the majority
    colour of its 8 neighbours (skips transparent and colours in ``keep``)."""
    keep_ids = {c._c(k) for k in keep}
    x0, y0, w, h = rect if rect else (0, 0, c.w, c.h)
    for _ in range(passes):
        d = c.data
        new = d.copy()
        for y in range(max(y0, 1), min(y0 + h, c.h - 1)):
            row = d[y]
            for x in range(max(x0, 1), min(x0 + w, c.w - 1)):
                v = row[x]
                if v == TRANSPARENT or v in keep_ids:
                    continue
                if d[y - 1, x] == v or d[y + 1, x] == v or row[x - 1] == v or row[x + 1] == v:
                    continue
                nb = d[y - 1:y + 2, x - 1:x + 2].ravel()
                nb = nb[(nb != TRANSPARENT)]
                vals, cnt = np.unique(nb[nb != v], return_counts=True)
                if len(vals):
                    new[y, x] = vals[np.argmax(cnt)]
        c.data = new
    return c


def frame_index(t: float, fps: int = 12) -> int:
    return int(round(t * fps))


def ellipse_fill(c: Canvas, cx: float, cy: float, rx: float, ry: float, col) -> Canvas:
    """Filled ellipse centred at a (possibly fractional) point."""
    x0, y0 = int(math.floor(cx - rx)), int(math.floor(cy - ry))
    return c.ellipse(x0, y0, int(round(2 * rx)) + 1, int(round(2 * ry)) + 1, col, fill=True)


def shape_mask(c: Canvas) -> np.ndarray:
    return c.data != TRANSPARENT


def shift_mask(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """Shift a boolean mask, filling with False (no wrap)."""
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = m[ys, xs]
    return out
