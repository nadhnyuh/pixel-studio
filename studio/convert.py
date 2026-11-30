"""Image -> pixel-art Canvas (docs/research/pixel-art-craft.md, section 4.2).

The goal is a *starting point that reads as pixel art* — flat clusters, a
small palette, no noise orphans, dark lines that survive the downscale — not
a "pixelated photo" (box-average + quantise, see :func:`naive_convert`).

Pipeline of :func:`convert`:

1. **Fit**: centre-crop the source to the target aspect, then Lanczos-resize
   it to exactly ``(width*f, height*f)`` so every output pixel is an integer
   ``f x f`` block of source pixels.
2. **Pre-smooth** (edge preserving): Kuwahara filter (default) or median.
   Photo texture becomes flat areas with crisp edges instead of orphans.
3. **Outline expansion** (PixelOE idea): thin dark features (black top-hat
   on OKLab lightness, measured on the *unsmoothed* image) are dilated by
   about ``f/2`` source pixels so a 1-px-at-target line survives.
4. **Downscale per block** by k-centroid (cluster each block's pixels into
   2-3 groups in OKLab and take the largest group's mean) or by
   dominant-colour vote. Never plain averaging — that is what makes mud.
5. **Palette**: k-means in OKLab (k-means++ init, fixed ``seed``) with a
   mild chroma boost, *or* a fixed :class:`~studio.palette.Palette`
   (optionally limited to its ``limit`` best-fitting colours).
6. **Map** to the palette (nearest OKLab); optional Bayer 4x4 dither, only
   between the two nearest colours and only in smooth gradient areas.
7. **Cleanup**: orphan pixels and 2-px specks merge into their neighbour
   majority unless they contrast strongly (eyes, highlights); L-elbow
   pixels on dark 1-px lines are removed. Optional outline.

For video use :func:`fit_palette` once over the frames and pass the result
as ``palette=`` to every frame, otherwise colours flicker between frames.

Only Pillow + numpy. Everything is deterministic for a given ``seed``.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .canvas import MATRICES, TRANSPARENT, Canvas
from .palette import Palette, oklab_to_srgb, rgb_to_hex, srgb_to_oklab

# --- tunables (engineering guesses, see craft guide 4.2) -------------------
MAX_FACTOR = 8            #: cap on the source block size f (speed)
TOPHAT_DL = 0.10          #: OKLab-L depth that makes a pixel a "thin dark feature"
ORPHAN_KEEP_DL = 0.25     #: orphans/specks contrasting more than this (OKLab L) survive cleanup
ORPHAN_KEEP_DE = 0.22     #: ... or differing more than this in OKLab (hue accents: flowers)
EDGE_MAJORITY = 5         #: contour smoothing: flip a bump if >= this many of 8 nbrs agree
LINE_DL = 0.08            #: a pixel is "line-like" if this much darker than its neighbours
OUTLINE_DL = 0.12         #: opaque-image outline: min L step between regions
DITHER_SMOOTH = 0.03      #: max local OKLab gradient where dithering is allowed
DITHER_BAND = 0.22        #: only pixels with t (0..0.5 toward the 2nd colour) above this dither
CHROMA_BOOST = 1.1        #: palette saturation boost (Gerstner et al., beta)
L_WEIGHT = 1.5            #: k-means weight on lightness (keeps values from collapsing)
SMALL_TOL = 0.035         #: post-downscale denoise: neighbours closer than this are averaged
ACCENT_DIST = 0.10        #: k-means: colours farther than this from every centre get one
MERGE_DIST = 0.05         #: k-means centres closer than this (L-weighted OKLab) merge
ACCENT_MASS = 0.002       #: ... if they cover at least this fraction of the pixels

_N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))
_N8 = _N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


# ==========================================================================
# grid analysis helpers (also used by studio.review)
# ==========================================================================
def _shift(a: np.ndarray, dy: int, dx: int, fill) -> np.ndarray:
    """``out[y, x] = a[y + dy, x + dx]`` with ``fill`` outside."""
    h, w = a.shape[:2]
    out = np.full_like(a, fill)
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    out[yd, xd] = a[ys, xs]
    return out


def same_neighbors(data: np.ndarray, diagonal: bool = False) -> np.ndarray:
    """Count of 4-neighbours (8 with ``diagonal``) with the same index."""
    n = np.zeros(data.shape, dtype=np.int8)
    fill = -1 if data.dtype != np.uint8 else 254
    for dy, dx in (_N8 if diagonal else _N4):
        n += (_shift(data, dy, dx, fill) == data)
    return n


def orphan_mask(data: np.ndarray) -> np.ndarray:
    """Opaque pixels with no same-colour neighbour, diagonals included
    (a pixel-perfect diagonal line is not made of orphans)."""
    return (same_neighbors(data, diagonal=True) == 0) & (data != TRANSPARENT)


def checker_mask(data: np.ndarray) -> np.ndarray:
    """Pixels that are part of a 2x2 checkerboard (ordered dither, intended)."""
    a = data[:-1, :-1]
    b = data[:-1, 1:]
    c = data[1:, :-1]
    d = data[1:, 1:]
    hit = (a == d) & (b == c) & (a != b) & (a != TRANSPARENT) & (b != TRANSPARENT)
    m = np.zeros(data.shape, dtype=bool)
    m[:-1, :-1] |= hit
    m[:-1, 1:] |= hit
    m[1:, :-1] |= hit
    m[1:, 1:] |= hit
    return m


def dither_mask(data: np.ndarray) -> np.ndarray:
    """Pixels that belong to an ordered-dither pattern (intended texture):
    2x2 checkerboards, plus sparse lattice pixels whose colour repeats at
    distance 2 on >= 3 of the 4 axial or >= 3 of the 4 diagonal positions
    (25% / 12.5% / 6.25% Bayer stages; spacing 4 checked too)."""
    m = checker_mask(data)
    fill = 254 if data.dtype == np.uint8 else -1
    ax = sum((_shift(data, dy, dx, fill) == data).astype(int)
             for dy, dx in ((0, 2), (0, -2), (2, 0), (-2, 0)))
    dg = sum((_shift(data, dy, dx, fill) == data).astype(int)
             for dy, dx in ((2, 2), (2, -2), (-2, 2), (-2, -2)))
    a4 = sum((_shift(data, dy, dx, fill) == data).astype(int)
             for dy, dx in ((0, 4), (0, -4), (4, 0), (-4, 0)))
    return m | (((ax >= 3) | (dg >= 3) | (a4 >= 3)) & (data != TRANSPARENT))


def components(data: np.ndarray, diagonal: bool = True):
    """Same-colour connected components (8-connected by default, so 1-px
    diagonal lines count as one piece; ``diagonal=False`` for 4-connected).

    Returns ``(labels, sizes)``: ``labels`` is an int array (each pixel's
    component id = flat index of its smallest pixel) and ``sizes`` the
    per-pixel size of its component.
    """
    h, w = data.shape
    lab = np.arange(h * w, dtype=np.int64).reshape(h, w)
    pairs = [(0, 1), (1, 0)] + ([(1, 1), (1, -1)] if diagonal else [])
    links = []
    for dy, dx in pairs:
        a = (slice(0, h - dy), slice(max(0, -dx), w - max(0, dx)))
        b = (slice(dy, h), slice(max(0, dx), w - max(0, -dx)))
        links.append((a, b, data[a] == data[b]))
    while True:
        new = lab.copy()
        for a, b, same in links:
            m = np.where(same, np.minimum(new[a], new[b]), 0)
            new[a] = np.where(same, np.minimum(new[a], m), new[a])
            new[b] = np.where(same, np.minimum(new[b], m), new[b])
        flat = new.ravel()
        for _ in range(4):                       # pointer jumping
            flat = np.minimum(flat, flat[flat])
        new = flat.reshape(h, w)
        if np.array_equal(new, lab):
            break
        lab = new
    counts = np.bincount(lab.ravel(), minlength=h * w)
    return lab, counts[lab]


def neighbor_mode(data: np.ndarray, exclude_self: bool = True, return_count: bool = False):
    """Most common opaque 8-neighbour index (ties -> lowest index); pixels
    with no opaque neighbour keep their own value. With ``return_count``
    also returns how many neighbours have that index."""
    nb = np.stack([_shift(data, dy, dx, TRANSPARENT) for dy, dx in _N8])
    valid = nb != TRANSPARENT
    if exclude_self:
        valid &= nb != data[None]
    best = data.copy()
    best_n = np.zeros(data.shape, dtype=np.int16)
    for i in range(8):
        cand = nb[i]
        cnt = ((nb == cand[None]) & valid).sum(0)
        cnt = np.where(valid[i], cnt, 0)
        better = (cnt > best_n) | ((cnt == best_n) & (cnt > 0) & (cand < best))
        best = np.where(better, cand, best)
        best_n = np.where(better, cnt, best_n)
    return (best, best_n) if return_count else best


def elbow_mask(data: np.ndarray, lightness: np.ndarray, dl: float = LINE_DL) -> np.ndarray:
    """L-corner pixels of 1-px lines ("doubled corners").

    A pixel is an elbow when exactly two of its 4-neighbours share its
    colour, one horizontal and one vertical, the diagonal between them does
    not (so it is not the corner of a filled area), and the pixel is darker
    than its other neighbours by ``dl`` (it is line work, not a region).

    Args:
        lightness: ``(256,)`` OKLab L per palette index (TRANSPARENT -> 1).
    """
    T = 254 if data.dtype == np.uint8 else -1
    s = {d: _shift(data, d[0], d[1], T) == data for d in _N8}
    n4 = s[(0, 1)].astype(int) + s[(0, -1)] + s[(1, 0)] + s[(-1, 0)]
    out = np.zeros(data.shape, dtype=bool)
    for dy in (1, -1):
        for dx in (1, -1):
            out |= s[(dy, 0)] & s[(0, dx)] & ~s[(dy, dx)]
    out &= (n4 == 2) & (data != TRANSPARENT)
    # darker than the mean of the differently-coloured neighbours
    L = lightness[data]
    tot = np.zeros(data.shape)
    cnt = np.zeros(data.shape)
    for dy, dx in _N8:
        nb = _shift(data, dy, dx, TRANSPARENT)
        ok = (nb != data) & (nb != TRANSPARENT)
        tot += np.where(ok, lightness[nb], 0)
        cnt += ok
    other = np.where(cnt > 0, tot / np.maximum(cnt, 1), L)
    return out & (other - L >= dl)


def _lightness_lut(palette: Palette) -> np.ndarray:
    lut = np.ones(256)
    lut[:len(palette)] = palette.lab[:, 0]
    return lut


# ==========================================================================
# loading and fitting
# ==========================================================================
def _load(img) -> Image.Image:
    if isinstance(img, (str, Path)):
        img = Image.open(img)
        img.load()
    elif isinstance(img, np.ndarray):
        a = img
        if a.dtype != np.uint8:
            a = np.clip(a * (255 if a.max() <= 1.0 else 1), 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
    elif isinstance(img, Canvas):
        img = img.to_image()
    if not isinstance(img, Image.Image):
        raise TypeError(f"expected a path, PIL image, numpy array or Canvas, not {type(img)}")
    return img.convert("RGBA")


def _target_size(img: Image.Image, width: int, height):
    if height is None:
        height = max(1, round(width * img.height / img.width))
    return int(width), int(height)


def _fit(img: Image.Image, w: int, h: int) -> tuple[np.ndarray, int]:
    """Centre-crop to w:h and resize to (w*f, h*f). Returns RGBA float, f."""
    sw, sh = img.size
    if sw * h > sh * w:                       # too wide
        cw, ch = round(sh * w / h), sh
    else:
        cw, ch = sw, round(sw * h / w)
    x0, y0 = (sw - cw) // 2, (sh - ch) // 2
    crop = img.crop((x0, y0, x0 + cw, y0 + ch))
    f = int(np.clip(cw // w, 1, MAX_FACTOR))
    # premultiply alpha so transparent RGB never bleeds into the resample
    a = np.asarray(crop, dtype=np.float64)
    if a[..., 3].min() < 255:
        rgb = a[..., :3] * (a[..., 3:] / 255.0)
        pre = np.concatenate([rgb, a[..., 3:]], -1)
        chans = [Image.fromarray(pre[..., i].astype(np.float32), "F")
                 .resize((w * f, h * f), Image.LANCZOS) for i in range(4)]
        out = np.stack([np.asarray(c, dtype=np.float64) for c in chans], -1)
        al = np.clip(out[..., 3:], 0, 255)
        out[..., :3] = np.where(al > 1, out[..., :3] * 255.0 / np.maximum(al, 1), 0)
        out[..., 3:] = al
        return np.clip(out, 0, 255), f
    out = np.asarray(crop.convert("RGB").resize((w * f, h * f), Image.LANCZOS), dtype=np.float64)
    return np.concatenate([out, np.full(out.shape[:2] + (1,), 255.0)], -1), f


def _bleed(rgb: np.ndarray, opaque: np.ndarray, steps: int) -> np.ndarray:
    """Spread opaque colours into transparent pixels (so edge blocks do not
    pick up the meaningless RGB of transparent pixels)."""
    rgb = rgb.copy()
    known = opaque.copy()
    for _ in range(steps):
        if known.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape)
        for dy, dx in _N8:
            k = _shift(known, dy, dx, False)
            acc += np.where(k[..., None], _shift(rgb, dy, dx, 0.0), 0)
            cnt += k
        grow = ~known & (cnt > 0)
        rgb[grow] = acc[grow] / cnt[grow][:, None]
        known |= grow
    return rgb


# ==========================================================================
# filters
# ==========================================================================
def _box_sum(a: np.ndarray, r: int) -> np.ndarray:
    """Sum over (r x r) windows whose *top-left* is each pixel (edge-padded
    so the output has the input shape)."""
    pad = np.pad(a, ((0, r - 1), (0, r - 1)) + ((0, 0),) * (a.ndim - 2), mode="edge")
    s = np.cumsum(np.cumsum(pad, 0), 1)
    s = np.pad(s, ((1, 0), (1, 0)) + ((0, 0),) * (a.ndim - 2))
    h, w = a.shape[:2]
    return s[r:r + h, r:r + w] - s[:h, r:r + w] - s[r:r + h, :w] + s[:h, :w]


def kuwahara(rgb: np.ndarray, radius: int) -> np.ndarray:
    """Kuwahara filter: each pixel takes the mean of whichever of its four
    ``(radius+1)^2`` quadrant windows has the lowest lightness variance.
    Flattens texture into clusters while keeping edges sharp."""
    if radius < 1:
        return rgb
    r = radius + 1
    L = srgb_to_oklab(rgb)[..., 0]
    n = r * r
    sL, sL2, sC = _box_sum(L, r), _box_sum(L * L, r), _box_sum(rgb, r)
    h, w = L.shape
    best_v = np.full((h, w), np.inf)
    out = rgb.copy()
    for oy in (0, -radius):
        for ox in (0, -radius):
            # quadrant window with top-left at (y+oy, x+ox)
            v = _shift(sL2, oy, ox, np.nan) / n - (_shift(sL, oy, ox, np.nan) / n) ** 2
            m = _shift(sC, oy, ox, np.nan) / n
            v = np.where(np.isnan(v), np.inf, v)
            better = v < best_v
            out = np.where(better[..., None], m, out)
            best_v = np.where(better, v, best_v)
    return out


def _gray_filter(L01: np.ndarray, flt) -> np.ndarray:
    im = Image.fromarray(np.clip(L01 * 255, 0, 255).astype(np.uint8), "L")
    return np.asarray(im.filter(flt), dtype=np.float64) / 255.0


def _expand_dark_lines(base: np.ndarray, detect: np.ndarray, f: int) -> np.ndarray:
    """PixelOE-style outline expansion.

    Thin dark features of ``detect`` (narrower than ``f``) are found with a
    black top-hat on OKLab L; specks shorter than ``2f`` are ignored; the
    rest are dilated by ``f // 2`` and painted with the darkest colour
    nearby, onto ``base``.
    """
    if f < 2:
        return base
    size = 2 * (f // 2) + 1
    L = srgb_to_oklab(detect)[..., 0]
    closed = _gray_filter(_gray_filter(L, ImageFilter.MaxFilter(size)), ImageFilter.MinFilter(size))
    line = (closed - L) > TOPHAT_DL
    if not line.any():
        return base
    # drop specks: keep pixels with >= 2f line pixels in their (2f+1)^2 window
    win = 2 * f + 1
    cnt = _box_sum(np.pad(line.astype(np.float64), f, mode="constant"), win)[:line.shape[0], :line.shape[1]]
    line &= cnt >= 2 * f
    if not line.any():
        return base
    r = f // 2
    grow = _gray_filter(line.astype(float), ImageFilter.MaxFilter(2 * r + 1)) > 0.5
    # darkest colour within the window (of the detect image), only where needed
    ys, xs = np.nonzero(grow)
    H, W = L.shape
    best_L = L[ys, xs].copy()
    best_c = detect[ys, xs].copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            yy, xx = np.clip(ys + dy, 0, H - 1), np.clip(xs + dx, 0, W - 1)
            Ls = L[yy, xx]
            better = Ls < best_L
            best_c[better] = detect[yy[better], xx[better]]
            best_L[better] = Ls[better]
    out = base.copy()
    out[ys, xs] = best_c
    return out


# ==========================================================================
# downscale
# ==========================================================================
def _blocks(a: np.ndarray, f: int) -> np.ndarray:
    """(h*f, w*f, c) -> (h*w, f*f, c)."""
    H, W = a.shape[:2]
    h, w = H // f, W // f
    c = a.shape[2] if a.ndim == 3 else 1
    b = a.reshape(h, f, w, f, c).transpose(0, 2, 1, 3, 4)
    return b.reshape(h * w, f * f, c)


def k_centroid(blocks: np.ndarray, k: int = 3, iters: int = 6) -> np.ndarray:
    """Dominant colour per block: k-means inside each block (vectorised over
    blocks), return the mean of the most populated cluster.

    Args:
        blocks: ``(N, P, 3)`` OKLab pixels.
    Returns:
        ``(N, 3)``. Ties go to the darker cluster (centres start at
        lightness quantiles), which favours line work.
    """
    N, P, _ = blocks.shape
    if P == 1:
        return blocks[:, 0]
    k = min(k, P)
    order = np.argsort(blocks[..., 0], axis=1, kind="stable")
    q = [min(P - 1, int(P * (i + 0.5) / k)) for i in range(k)]
    cent = np.take_along_axis(blocks, order[:, q][..., None], axis=1).copy()
    ar = np.arange(k)
    for _ in range(iters):
        d = ((blocks[:, :, None, :] - cent[:, None, :, :]) ** 2).sum(-1)
        oh = (d.argmin(-1)[..., None] == ar).astype(np.float64)
        cnt = oh.sum(1)
        s = np.einsum("npk,npc->nkc", oh, blocks)
        cent = np.where(cnt[..., None] > 0, s / np.maximum(cnt, 1)[..., None], cent)
    best = cnt.argmax(1)
    return cent[np.arange(N), best]


def _vote(idx_blocks: np.ndarray, lab_blocks: np.ndarray, pal_lab: np.ndarray,
          allowed: np.ndarray, margin: float = 0.05) -> np.ndarray:
    """Dominant palette index per block if it leads the runner-up by more
    than ``margin`` of the block, else the nearest colour to the block mean."""
    N, P = idx_blocks.shape
    counts = np.zeros((N, 256), dtype=np.int32)
    np.add.at(counts, (np.repeat(np.arange(N), P), idx_blocks.ravel()), 1)
    top2 = np.sort(counts, 1)[:, -2:]
    mode = counts.argmax(1)
    mean = lab_blocks.mean(1)
    near = allowed[_nearest(mean, pal_lab[allowed])]
    return np.where((top2[:, 1] - top2[:, 0]) > margin * P, mode, near)


# ==========================================================================
# palette
# ==========================================================================
def _nearest(lab: np.ndarray, pal_lab: np.ndarray, two: bool = False):
    flat = lab.reshape(-1, 3)
    d = ((flat[:, None, :] - pal_lab[None, :, :]) ** 2).sum(-1)
    if not two:
        return d.argmin(1).reshape(lab.shape[:-1])
    o = np.argsort(d, 1, kind="stable")[:, :2] if pal_lab.shape[0] > 1 else np.zeros((len(flat), 2), int)
    return o[:, 0].reshape(lab.shape[:-1]), o[:, 1].reshape(lab.shape[:-1])


def kmeans_oklab(lab: np.ndarray, k: int, seed: int = 0, iters: int = 40,
                 l_weight: float = L_WEIGHT) -> np.ndarray:
    """Deterministic k-means (k-means++ init) on ``(N, 3)`` OKLab points.

    Lightness is scaled by ``l_weight`` during clustering so value steps are
    not merged in favour of small hue differences. Returns ``(k', 3)``
    centres (``k' <= k`` if there are fewer distinct points)."""
    pts = np.unique(np.round(lab.reshape(-1, 3), 5), axis=0, return_counts=True)
    X, wts = pts[0].astype(np.float64), pts[1].astype(np.float64)
    k = int(min(k, len(X)))
    if k < 1:
        raise ValueError("no pixels to fit a palette to")
    sc = np.array([l_weight, 1.0, 1.0])
    Xs = X * sc
    rng = np.random.default_rng(seed)
    cent = [Xs[rng.choice(len(Xs), p=wts / wts.sum())]]
    d2 = ((Xs - cent[0]) ** 2).sum(1)
    for _ in range(1, k):
        p = d2 * wts
        if p.sum() <= 0:
            break
        cent.append(Xs[rng.choice(len(Xs), p=p / p.sum())])
        d2 = np.minimum(d2, ((Xs - cent[-1]) ** 2).sum(1))
    C = np.array(cent)
    for _ in range(iters):
        d = ((Xs[:, None, :] - C[None]) ** 2).sum(-1)
        a = d.argmin(1)
        newC, mass = _centres(Xs, wts, a, C)
        for j in np.flatnonzero(mass == 0):    # empty: re-seed at the worst-fit point
            newC[j] = Xs[np.argmax(d.min(1) * wts)]
        if np.allclose(newC, C, atol=1e-7):
            C = newC
            break
        C = newC
    C = _add_accents(Xs, wts, C)
    C = _merge_close(Xs, wts, C)
    return C / sc


def _merge_close(Xs, wts, C, dist: float = MERGE_DIST):
    """Merge centres that are too close to tell apart at 1x (e.g. three
    near-black browns for one dark line). Gives fewer, more distinct colours."""
    while len(C) > 2:
        dc = np.sqrt(((C[:, None, :] - C[None]) ** 2).sum(-1))
        np.fill_diagonal(dc, np.inf)
        p, q = np.unravel_index(np.argmin(dc), dc.shape)
        if dc[p, q] >= dist:
            break
        C = np.vstack([np.delete(C, [p, q], 0), (C[p] + C[q]) / 2])
        C = _lloyd(Xs, wts, C, iters=5)
    return C


def _lloyd(Xs, wts, C, iters=20):
    for _ in range(iters):
        a = ((Xs[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
        newC, _ = _centres(Xs, wts, a, C)
        if np.allclose(newC, C, atol=1e-7):
            return newC
        C = newC
    return C


def _centres(Xs, wts, a, C):
    """Weighted cluster means; empty clusters keep their old centre."""
    k = len(C)
    m = np.bincount(a, weights=wts, minlength=k)
    s = np.stack([np.bincount(a, weights=wts * Xs[:, c], minlength=k) for c in range(3)], 1)
    newC = np.where(m[:, None] > 0, s / np.maximum(m, 1e-12)[:, None], C)
    return newC, m


def _add_accents(Xs, wts, C, rounds: int = 3):
    """Small saturated accents (flowers, a red scarf) lose to big areas in
    plain k-means. While some colour group lies farther than ACCENT_DIST
    from every centre and covers >= ACCENT_MASS of the pixels, merge the
    two closest centres and give that group a centre of its own."""
    total = wts.sum()
    for _ in range(rounds):
        if len(C) < 3:
            break
        dmin = np.sqrt(((Xs[:, None, :] - C[None]) ** 2).sum(-1).min(1))
        far = dmin > ACCENT_DIST
        if wts[far].sum() < ACCENT_MASS * total:
            break
        # the far point with the most far mass within ACCENT_DIST of it
        fx, fw = Xs[far], wts[far]
        if len(fx) > 1500:                      # keep the n^2 step small
            top = np.argsort(-fw, kind="stable")[:1500]
            fx, fw = fx[top], fw[top]
        near = np.sqrt(((fx[:, None, :] - fx[None]) ** 2).sum(-1)) < ACCENT_DIST
        mass = near @ fw
        j = int(np.argmax(mass))
        if mass[j] < ACCENT_MASS * total:
            break
        seed = (fx[near[j]] * fw[near[j], None]).sum(0) / fw[near[j]].sum()
        dc = ((C[:, None, :] - C[None]) ** 2).sum(-1)
        np.fill_diagonal(dc, np.inf)
        p, q = np.unravel_index(np.argmin(dc), dc.shape)
        C = np.vstack([np.delete(C, [p, q], 0), (C[p] + C[q]) / 2, seed])
        C = _lloyd(Xs, wts, C)
    return C


def _with_outline_colour(C: np.ndarray) -> np.ndarray:
    """Make sure a learned palette has a dark colour to outline with: if its
    darkest centre is not already dark, add a darker, slightly cooler shade
    of it (one extra colour)."""
    d = C[np.argmin(C[:, 0])]
    if d[0] < 0.3:
        return C
    ink = np.array([max(0.12, d[0] - 0.25), d[1] * 0.8, d[2] * 0.8 - 0.02])
    return np.vstack([C, ink])


def _palette_from_lab(C: np.ndarray, chroma: float, name: str) -> Palette:
    C = C.copy()
    C[:, 1:] *= chroma
    rgb = oklab_to_srgb(C)
    hexes = []
    for c in rgb[np.argsort(C[:, 0], kind="stable")]:
        hx = rgb_to_hex(c)
        if hx not in hexes:
            hexes.append(hx)
    return Palette(name, hexes, meta={"source": "studio.convert k-means (OKLab)"})


# ==========================================================================
# preprocessing shared by convert() and fit_palette()
# ==========================================================================
def _prepare(img, width, height, smooth, expand, downscale_mode):
    """Steps 1-4. Returns dict with small OKLab image, alpha mask, full-res
    OKLab (for voting) and the block factor."""
    im = _load(img)
    w, h = _target_size(im, width, height)
    rgba, f = _fit(im, w, h)
    opaque = rgba[..., 3] >= 128
    rgb = rgba[..., :3]
    if not opaque.all():
        rgb = _bleed(rgb, opaque, steps=2 * f + 2)
    detect = rgb
    if smooth == "kuwahara":
        rgb = kuwahara(rgb, max(1, f // 2)) if f >= 2 else rgb
    elif smooth == "median":
        size = 3 if f < 5 else 5
        rgb = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
                         .filter(ImageFilter.MedianFilter(size)), dtype=np.float64) if f >= 2 else rgb
    elif smooth not in (None, False, "none"):
        raise ValueError(f"smooth must be 'kuwahara', 'median' or None, not {smooth!r}")
    if expand:
        rgb = _expand_dark_lines(rgb, detect, f)
    lab = srgb_to_oklab(np.clip(rgb, 0, 255))
    lb = _blocks(lab, f)
    alpha = _blocks(opaque.astype(np.float64)[..., None], f)[..., 0].mean(1) >= 0.5
    if downscale_mode == "kcentroid":
        small = k_centroid(lb, k=3 if f >= 3 else 2)
    elif downscale_mode in ("mean", "vote"):
        small = lb.mean(1)
    elif downscale_mode == "nearest":
        small = lb[:, (f // 2) * f + f // 2]                # centre pixel
    else:
        raise ValueError(f"downscale must be 'kcentroid', 'vote', 'mean' or 'nearest', "
                         f"not {downscale_mode!r}")
    small = small.reshape(h, w, 3)
    if smooth not in (None, False, "none"):
        small = _denoise_small(small)
    return {"w": w, "h": h, "f": f, "small": small,
            "alpha": alpha.reshape(h, w), "blocks": lb}


def _denoise_small(lab: np.ndarray, tol: float = SMALL_TOL, passes: int = 2) -> np.ndarray:
    """Edge-aware smoothing of the downscaled image: each pixel averages
    with the 8-neighbours that are already within ``tol`` of it. Removes
    grain jitter in gradients (ragged band edges) but leaves edges alone."""
    for _ in range(passes):
        acc = lab.copy()
        n = np.ones(lab.shape[:2])
        for dy, dx in _N8:
            nb = _shift(lab, dy, dx, np.nan)
            ok = np.sqrt(((nb - lab) ** 2).sum(-1)) < tol       # NaN -> False
            acc += np.where(ok[..., None], nb, 0)
            n += ok
        lab = acc / n[..., None]
    return lab


def fit_palette(images, k: int = 16, width: int = 96, height=None, seed: int = 0,
                chroma: float = CHROMA_BOOST, sample: int = 12,
                smooth="kuwahara", expand: bool = True) -> Palette:
    """One palette for a whole sequence (video frames, a sprite set).

    Runs the same preprocessing as :func:`convert` on up to ``sample``
    evenly spaced images at ``width`` (x ``height``) and fits one k-means
    palette to all their pixels. Pass the result as ``palette=`` to
    :func:`convert` for every frame so colours do not flicker.
    """
    images = list(images) if not isinstance(images, (str, Path, Image.Image, np.ndarray)) else [images]
    if not images:
        raise ValueError("no images")
    pick = np.unique(np.linspace(0, len(images) - 1, min(sample, len(images))).round().astype(int))
    pts = []
    for i in pick:
        p = _prepare(images[i], width, height, smooth, expand, "kcentroid")
        pts.append(p["small"][p["alpha"]])
    C = kmeans_oklab(np.concatenate(pts), k, seed=seed)
    return _palette_from_lab(C, chroma, f"fit-k{k}")


# ==========================================================================
# mapping + cleanup
# ==========================================================================
def _local_grad(lab: np.ndarray) -> np.ndarray:
    g = np.zeros(lab.shape[:2])
    for dy, dx in _N8:
        g = np.maximum(g, np.sqrt(((_shift(lab, dy, dx, np.nan) - lab) ** 2).sum(-1)))
    return np.nan_to_num(g, nan=0.0)


def _dither(small: np.ndarray, idx: np.ndarray, pal_lab: np.ndarray, allowed: np.ndarray):
    """Bayer 4x4 between the two nearest palette colours, only in smooth
    regions and only between colours of similar hue (a ramp step)."""
    a, b = _nearest(small, pal_lab[allowed], two=True)
    a, b = allowed[a], allowed[b]
    ca, cb = pal_lab[a], pal_lab[b]
    seg = cb - ca
    t = ((small - ca) * seg).sum(-1) / np.maximum((seg ** 2).sum(-1), 1e-12)
    t = np.clip(t, 0, 1)
    smooth = _local_grad(small) < DITHER_SMOOTH
    close = np.sqrt((seg ** 2).sum(-1)) < 0.2
    # narrow transition band: solid A until t = DITHER_BAND, then up to 50%
    t = np.clip((t - DITHER_BAND) / (0.5 - DITHER_BAND), 0, 1) * 0.5
    H, W = idx.shape
    m = MATRICES["bayer4"]
    yy, xx = np.mgrid[0:H, 0:W]
    thr = m[yy % 4, xx % 4]
    use_b = smooth & close & (t > thr) & (idx == a)
    out = idx.copy()
    out[use_b] = b[use_b]
    return out


def _distinct(palette: Palette, a: np.ndarray, b: np.ndarray, keep_dl: float) -> np.ndarray:
    """True where colours a and b contrast enough to keep a lone pixel."""
    lab = np.zeros((256, 3))
    lab[:len(palette)] = palette.lab
    dl = np.abs(lab[a, 0] - lab[b, 0])
    de = np.sqrt(((lab[a] - lab[b]) ** 2).sum(-1))
    return (dl > keep_dl) | (de > ORPHAN_KEEP_DE)


def _line_like(d: np.ndarray, Lut: np.ndarray) -> np.ndarray:
    """Pixels darker than their differently-coloured neighbours by LINE_DL."""
    L = Lut[d]
    tot = np.zeros(d.shape)
    cnt = np.zeros(d.shape)
    for dy, dx in _N8:
        nb = _shift(d, dy, dx, TRANSPARENT)
        ok = (nb != d) & (nb != TRANSPARENT)
        tot += np.where(ok, Lut[nb], 0)
        cnt += ok
    return (cnt > 0) & (tot / np.maximum(cnt, 1) - L >= LINE_DL)


def cleanup(data: np.ndarray, palette: Palette, passes: int = 3,
            keep_dl: float = ORPHAN_KEEP_DL, protect=None) -> np.ndarray:
    """Remove noise from an index grid (returns a new array).

    * orphans (no same-colour 4-neighbour) and 2-px specks take the
      majority colour of their 8-neighbours, unless they contrast with it
      (lightness > ``keep_dl`` or OKLab distance > ORPHAN_KEEP_DE: eyes,
      highlights, flowers, stars stay);
    * contour bumps/notches (a pixel with <= 1 same-colour 4-neighbour
      while >= EDGE_MAJORITY of its 8 neighbours share another colour) are
      flipped, so region edges run in clean steps; dark line pixels are
      left alone;
    * L-elbow pixels of dark 1-px lines are replaced by their neighbour
      majority (pixel-perfect lines).

    Only existing palette indices are used, so no new colours appear.
    ``protect`` is an optional bool mask of pixels never to change.
    """
    d = data.copy()
    Lut = _lightness_lut(palette)
    prot = np.zeros(d.shape, bool) if protect is None else protect
    for _ in range(passes):
        _, sz = components(d)
        cand = (sz <= 2) & (d != TRANSPARENT) & ~prot
        if not cand.any():
            break
        maj = neighbor_mode(d)
        ok = cand & (maj != d) & ~_distinct(palette, d, maj, keep_dl)
        if not ok.any():
            break
        d = np.where(ok, maj, d)
    yy, xx = np.indices(d.shape)
    for _ in range(2):
        for parity in (0, 1):                  # checker order: never flip two touching px at once
            maj, n = neighbor_mode(d, return_count=True)
            m = ((n >= EDGE_MAJORITY) & (same_neighbors(d) <= 1) & (d != TRANSPARENT)
                 & (maj != TRANSPARENT) & ~prot & ~_line_like(d, Lut)
                 & ~_distinct(palette, d, maj, keep_dl) & (((yy + xx) & 1) == parity))
            if m.any():
                d = np.where(m, maj, d)
    # elbows: fix in checkerboard order so two touching elbows are not
    # both removed in one go (which could cut the line)
    for _ in range(2):
        for parity in (0, 1):
            m = elbow_mask(d, Lut) & ~prot & (((yy + xx) & 1) == parity)
            if m.any():
                d = np.where(m, neighbor_mode(d), d)
    return d


def _sprite_outline(c: Canvas, color) -> None:
    """Selective 1-px outline outside the shape; lit-side pixels that end up
    alone (no same colour among their 8 neighbours on the ring) take the
    main outline colour so the outline has no stray specks."""
    before = c.data != TRANSPARENT
    col = c._c(color)
    c.outline(col, selective=True)
    ring = (c.data != TRANSPARENT) & ~before
    d = c.data
    alone = ring & (d != col)
    for dy, dx in _N8:
        alone &= ~((_shift(d, dy, dx, TRANSPARENT) == d) & _shift(ring, dy, dx, False))
    d[alone] = col


def _outline_opaque(d: np.ndarray, palette: Palette, color) -> np.ndarray:
    """Dark contour on the darker side of strong region boundaries."""
    Lut = _lightness_lut(palette)
    L = Lut[d]
    _, sz = components(d)
    big = sz >= 6
    edge = np.zeros(d.shape, bool)
    for dy, dx in _N4:
        nb = _shift(d, dy, dx, TRANSPARENT)
        nL = Lut[nb]
        nbig = _shift(big, dy, dx, False)
        edge |= (nb != TRANSPARENT) & big & nbig & (nL - L >= OUTLINE_DL)
    out = d.copy()
    if color is None:
        shade = {int(c): palette.shade(int(c), -0.12) for c in np.unique(d[edge])}
        for c, s in shade.items():
            out[edge & (d == c)] = s
    else:
        out[edge] = color
    return out


# ==========================================================================
# public API
# ==========================================================================
def convert(img_or_path, width: int, height: int | None = None, palette: Palette | None = None,
            k: int = 16, outline=None, dither: bool = False, seed: int = 0, *,
            limit: int | None = None, smooth="kuwahara", expand: bool = True,
            downscale: str = "kcentroid", chroma: float = CHROMA_BOOST,
            clean: bool = True) -> Canvas:
    """Convert an image to a pixel-art :class:`~studio.canvas.Canvas`.

    Args:
        img_or_path: path, PIL image, ``(h, w, 3|4)`` uint8 array or Canvas.
            Alpha < 128 becomes transparent (sprites).
        width, height: output size; ``height=None`` keeps the source aspect.
            The source is centre-cropped to the target aspect.
        palette: fixed :class:`Palette` to map to. ``None`` learns one with
            k-means in OKLab (``k`` colours, deterministic for ``seed``).
        k: colour count when learning a palette (ignored with ``palette``).
        outline: ``None`` (off), ``True`` (auto: darker shade per region /
            the palette's darkest colour for sprites) or a colour ref.
            Sprites (transparent background) get a 1-px selective outline
            *outside* the shape; opaque images get dark contours on the
            darker side of strong region boundaries.
        dither: Bayer 4x4 between the two nearest colours, only in smooth
            gradients (skies). Off by default — usually not wanted.
        seed: k-means seed.
        limit: with a fixed ``palette``, use at most this many of its
            colours (picked by k-means then snapped to the palette).
        smooth: ``'kuwahara'`` (default), ``'median'`` or ``None``.
        expand: PixelOE-style dark-line expansion before the downscale.
        downscale: ``'kcentroid'`` (default), ``'vote'``, ``'mean'`` or
            ``'nearest'`` (the last two only for comparison).
        chroma: saturation boost of a learned palette (1 = none).
        clean: orphan / speck / elbow cleanup.
    Returns:
        Canvas whose palette is ``palette`` or the learned one.
    """
    p = _prepare(img_or_path, width, height, smooth, expand, downscale)
    small, alpha = p["small"], p["alpha"]
    if palette is None:
        pts = small[alpha] if alpha.any() else small.reshape(-1, 3)
        C = kmeans_oklab(pts, k, seed=seed)
        if outline is True:
            C = _with_outline_colour(C)
        palette = _palette_from_lab(C, chroma, f"convert-k{k}")
        allowed = np.arange(len(palette))
    else:
        if not isinstance(palette, Palette):
            raise TypeError("palette must be a studio.palette.Palette (use load_palette)")
        allowed = np.arange(len(palette))
        if limit is not None and limit < len(palette):
            pts = small[alpha] if alpha.any() else small.reshape(-1, 3)
            C = kmeans_oklab(pts, limit, seed=seed)
            allowed = np.unique(_nearest(C, palette.lab))
    pal_lab = palette.lab
    if downscale == "vote":
        f = p["f"]
        full = p["blocks"]                                  # (N, P, 3)
        fidx = allowed[_nearest(full, pal_lab[allowed])]
        idx = _vote(fidx, full, pal_lab, allowed).reshape(p["h"], p["w"])
    else:
        idx = allowed[_nearest(small, pal_lab[allowed])]
    idx = idx.astype(np.uint8)
    idx[~alpha] = TRANSPARENT
    if clean:
        idx = cleanup(idx, palette)
    if dither:
        d = _dither(small, idx, pal_lab, allowed)
        d[~alpha] = TRANSPARENT
        idx = d
    c = Canvas(p["w"], p["h"], palette)
    c.data = idx
    if outline is not None and outline is not False:
        if (~alpha).any():
            _sprite_outline(c, palette.darkest() if outline is True else outline)
        else:
            col = None if outline is True else c._c(outline)
            c.data = _outline_opaque(c.data, palette, col)
    return c


def naive_convert(img_or_path, width: int, height: int | None = None, k: int = 16) -> Canvas:
    """The "pixelated photo" baseline, for comparison: centre-crop, box
    average down, Pillow median-cut quantise to ``k`` colours, no cleanup."""
    im = _load(img_or_path)
    w, h = _target_size(im, width, height)
    sw, sh = im.size
    if sw * h > sh * w:
        cw, ch = round(sh * w / h), sh
    else:
        cw, ch = sw, round(sw * h / w)
    x0, y0 = (sw - cw) // 2, (sh - ch) // 2
    small = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BOX)
    a = np.asarray(small)
    q = small.convert("RGB").quantize(colors=k, method=Image.Quantize.MEDIANCUT,
                                      dither=Image.Dither.NONE)
    pal = np.asarray(q.getpalette()[:3 * k], dtype=np.uint8).reshape(-1, 3)
    used = np.unique(np.asarray(q))
    remap = np.full(256, 0, np.uint8)
    remap[used] = np.arange(len(used))
    palette = Palette(f"naive-k{k}", [rgb_to_hex(pal[u]) for u in used])
    c = Canvas(w, h, palette)
    c.data = remap[np.asarray(q)]
    c.data[a[..., 3] < 128] = TRANSPARENT
    return c
