"""Indexed lighting: pools, cones, god rays, rim light, vignette.

Every effect is: intensity field ``I`` (0..1 per pixel) -> ``steps`` bands
-> each band ``k`` remapped through ``ramp_map.level(k)`` (a palette LUT,
see :mod:`studio.fx.lut`). No alpha, no off-palette colours.

Band edges are controlled by ``dither`` (``'bayer2' | 'bayer4' | 'bayer8'
| None``) and ``soft`` (0 = hard posterised bands, 1 = fully ordered-dithered
gradient; in between = a dithered seam of that fraction of a band at each
edge). The dither pattern is anchored to canvas coordinates, so a moving or
flickering light never makes the pattern itself crawl.

Transparent pixels are never touched. ``mask`` (bool ``(h, w)``) limits an
effect to some pixels (e.g. only the ground); ``protect`` lists colours that
are never remapped (e.g. the lamp's own bright core).
"""
from __future__ import annotations

import math

import numpy as np

from ..animate import cycle
from ..canvas import MATRICES, TRANSPARENT, Canvas
from .lut import as_ramp_map

#: named falloff curves, u = 1 at the centre .. 0 at the radius
FALLOFF = {
    "linear": lambda u: u,
    "smooth": lambda u: u * u * (3 - 2 * u),
    "quad": lambda u: u * u,          # tight hot core, wide dim rim
    "sqrt": np.sqrt,                  # broad flat pool
}


def _curve(u, falloff):
    u = np.clip(u, 0.0, 1.0)
    if callable(falloff):
        return np.clip(falloff(u), 0, 1)
    if isinstance(falloff, (int, float)):
        return u ** float(falloff)
    return FALLOFF[falloff](u)


def _grid(h, w):
    return np.mgrid[0:h, 0:w].astype(np.float64)


def quantise(field, steps: int, dither="bayer4", soft: float = 0.5) -> np.ndarray:
    """Field 0..1 -> int band 0..steps (0 = untouched).

    ``soft=0`` rounds (hard bands), ``soft=1`` is a full ordered dither
    (mean band equals ``field*steps`` exactly)."""
    f = np.asarray(field, float) * steps
    h, w = f.shape
    if dither is None or dither == "none" or soft <= 0:
        k = np.floor(f + 0.5)
    else:
        m = MATRICES[dither]
        n = m.shape[0]
        yy, xx = np.indices((h, w))
        thr = m[yy % n, xx % n]
        k = np.floor(f + 0.5 + soft * (thr - 0.5))
    return np.clip(k, 0, steps).astype(np.int16)


def _protect_mask(canvas, protect):
    keep = canvas.data == TRANSPARENT
    if protect:
        keep |= np.isin(canvas.data, [canvas._c(p) for p in protect])
    return keep


def apply_field(canvas, field, ramp_map, steps: int | None = None, *,
                dither="bayer4", soft: float = 0.5, mask=None, protect=()):
    """Core of every fx: quantise ``field`` and remap band ``k`` through
    ``ramp_map.level(k)``. Returns the canvas (modified in place)."""
    rm = as_ramp_map(ramp_map)
    steps = len(rm) if steps is None else int(steps)
    k = quantise(field, steps, dither, soft)
    allowed = ~_protect_mask(canvas, protect)
    if mask is not None:
        allowed &= np.asarray(mask, bool)
    src = canvas.data.copy()
    for lvl in range(1, steps + 1):
        sel = (k == lvl) & allowed
        if sel.any():
            canvas.data[sel] = rm.level(lvl)[src[sel]]
    return canvas


def radial(w: int, h: int, cx: float, cy: float, radius: float,
           falloff="smooth", squash: float = 1.0) -> np.ndarray:
    """Radial intensity field, 1 at ``(cx, cy)`` -> 0 at ``radius``.
    ``squash`` < 1 flattens it vertically (a pool of light on the ground)."""
    yy, xx = _grid(h, w)
    d = np.sqrt((xx - cx) ** 2 + ((yy - cy) / max(squash, 1e-3)) ** 2)
    return _curve(1 - d / max(radius, 1e-6), falloff)


def radial_irregular(w: int, h: int, cx: float, cy: float, radius: float,
                     falloff="smooth", squash: float = 1.0, seed: int = 0,
                     irregularity: float = 0.3) -> np.ndarray:
    """Like :func:`radial`, but the radius varies with the angle (2-5 random
    harmonics, +-``irregularity`` of the radius) and a little with distance,
    so the pool is a blob, not a bullseye disc."""
    yy, xx = _grid(h, w)
    dx, dy = xx - cx, (yy - cy) / max(squash, 1e-3)
    ang = np.arctan2(dy, dx)
    g = np.random.default_rng(seed)
    mod = np.zeros_like(ang)
    for k in (2, 3, 4, 5):
        mod += g.uniform(0.3, 1.0) / k * np.sin(k * ang + g.uniform(0, 2 * math.pi))
    mod = mod / max(np.abs(mod).max(), 1e-6)
    d = np.sqrt(dx ** 2 + dy ** 2) / (radius * (1 + irregularity * mod))
    return _curve(1 - d, falloff)


def flicker(t, period: float, pattern=(0, 1, 0, -1, 0, 0, 1, 0)) -> int:
    """Integer offset (e.g. radius +-px) stepping through ``pattern`` once
    per ``period`` seconds - an irregular candle/lamp flicker that still
    loops (``period`` must divide the loop). ``t=None`` -> 0."""
    if t is None:
        return 0
    return int(pattern[cycle(t, period, len(pattern))])


def light_pool(canvas, cx: float, cy: float, radius: float, ramp_map,
               falloff="smooth", steps: int | None = None, *, squash: float = 1.0,
               strength: float = 1.0, dither="bayer4", soft: float = 0.5,
               mask=None, protect=(), shape: str = "round", seed: int = 0,
               irregularity: float = 0.3):
    """Pool of light around ``(cx, cy)``.

    Args:
        ramp_map: :class:`RampMap` (e.g. ``light_ramp(pal, 3, key='key')``),
            a list of LUTs or one LUT (applied k times for band k).
        falloff: ``'linear' | 'smooth' | 'quad' | 'sqrt'``, an exponent, or
            a callable on u in 0..1.
        steps: number of bands (default: all ramp levels).
        squash: vertical radius factor (0.3-0.5 = light on a floor/street).
        strength: scales the field (1 = full ramp at the centre).
        shape: ``'round'`` (default) or ``'irregular'``: radius wobbles with
            the angle (seeded) so the pool is not a target/bullseye disc.
        irregularity: +-share of the radius for ``shape='irregular'``.
    """
    if shape == "irregular":
        f = radial_irregular(canvas.w, canvas.h, cx, cy, radius, falloff, squash,
                             seed, irregularity) * strength
    else:
        f = radial(canvas.w, canvas.h, cx, cy, radius, falloff, squash) * strength
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=soft,
                       mask=mask, protect=protect)


def cone(canvas, apex, direction: float, spread: float, length: float, ramp_map,
         falloff="linear", steps: int | None = None, *, edge: float = 0.35,
         strength: float = 1.0, dither="bayer4", soft: float = 0.8,
         mask=None, protect=()):
    """Cone of light (street lamp, torch, headlight, window beam).

    Args:
        apex: ``(x, y)`` of the light.
        direction: centre angle in degrees, screen coords (0 = right,
            90 = straight down, 180 = left).
        spread: full opening angle in degrees.
        length: reach in px (intensity falls off along it by ``falloff``).
        edge: fraction of the half-angle that fades out at the sides.
    """
    ax, ay = apex
    yy, xx = _grid(canvas.h, canvas.w)
    dx, dy = xx - ax, yy - ay
    d = np.hypot(dx, dy)
    ang = np.degrees(np.arctan2(dy, dx))
    off = np.abs((ang - direction + 180.0) % 360.0 - 180.0)
    half = spread / 2.0
    side = np.clip((half - off) / max(half * edge, 1e-6), 0, 1)
    f = _curve(1 - d / max(length, 1e-6), falloff) * side * strength
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=soft,
                       mask=mask, protect=protect)


def god_rays(canvas, origin, angle: float, length: float, ramp_map, *, n: int = 4,
             width=(3, 10), gap=(4, 14), steps: int = 1, fade: float = 0.66,
             drift: float = 0.0, seed: int = 0, dither="bayer4", mask=None, protect=()):
    """Parallel light shafts (recipes §8: 3-6 bands, same angle, uneven
    widths 3-10 px and gaps, only +1 step lighter, dithered fade-out).

    Args:
        origin: ``(x, y)`` where the shafts start (window, canopy gap).
        angle: shaft direction in degrees (screen coords, 90 = down).
        length: shaft length in px.
        n: number of shafts; widths/gaps drawn from ``width``/``gap`` ranges
            (seeded).
        fade: the shaft is solid for the first ``1 - fade`` of its length,
            then dithers out (0.66 = last two thirds fade 75->50->25%).
        drift: sideways offset in px (animate slowly with ``saw``; shafts
            wrap within their own span so the loop is seamless).
    """
    rng = np.random.default_rng(seed)
    widths = rng.integers(width[0], width[1] + 1, n)
    gaps = rng.integers(gap[0], gap[1] + 1, n)
    span = float(widths.sum() + gaps.sum())
    starts = np.concatenate([[0], np.cumsum(widths + gaps)[:-1]]).astype(float)
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)                 # along
    px_, py_ = -uy, ux                                # across
    yy, xx = _grid(canvas.h, canvas.w)
    dx, dy = xx - origin[0], yy - origin[1]
    along = dx * ux + dy * uy
    across = dx * px_ + dy * py_ + span / 2.0 - drift
    across = np.mod(across, span) if drift else across
    inray = np.zeros(along.shape, bool)
    for s, wv in zip(starts, widths):
        inray |= (across >= s) & (across < s + wv)
    u = along / max(length, 1e-6)
    solid = 1 - fade
    f = np.where(u < solid, 1.0, np.clip(1 - (u - solid) / max(fade, 1e-6), 0, 1))
    f = f * inray * (along >= 0) * (u <= 1)
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=1.0,
                       mask=mask, protect=protect)


_SIDES = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1),
          "top-left": (-1, -1), "top-right": (1, -1),
          "bottom-left": (-1, 1), "bottom-right": (1, 1)}


def _neighbour(m, dy, dx):
    """``out[y, x] = m[y + dy, x + dx]`` (False outside)."""
    h, w = m.shape
    p = max(abs(dy), abs(dx))
    pad = np.pad(m, p, constant_values=False)
    return pad[p + dy:p + dy + h, p + dx:p + dx + w]


def rim_light(canvas, mask, side, color, width: int = 1, *, protect=()):
    """Light the edge of a shape that faces the light.

    Args:
        mask: bool ``(h, w)`` of the shape, or a same-size Canvas (its
            opaque pixels).
        side: where the light is: ``'left' 'right' 'top' 'bottom'``,
            ``'top-left'`` etc., or a ``(dx, dy)`` step toward it.
        color: colour ref to paint, or a LUT / RampMap (level 1) to remap
            the edge pixels (keeps material, just lighter/warmer).
        width: rim thickness in px.
    Returns the bool mask of rim pixels (the canvas is modified in place).
    """
    m = mask.data != TRANSPARENT if isinstance(mask, Canvas) else np.asarray(mask, bool)
    dx, dy = _SIDES[side] if isinstance(side, str) else (int(side[0]), int(side[1]))
    rim = np.zeros_like(m)
    for j in range(1, width + 1):
        rim |= m & ~_neighbour(m, j * dy, j * dx)
    rim &= ~_protect_mask(canvas, protect)
    if isinstance(color, np.ndarray) and color.shape == (256,):
        canvas.data[rim] = color[canvas.data[rim]]
    elif hasattr(color, "level"):
        canvas.data[rim] = color.level(1)[canvas.data[rim]]
    else:
        canvas.data[rim] = canvas._c(color)
    return rim


def vignette(canvas, ramp_map, strength: float = 1.0, steps: int | None = None, *,
             inner: float = 0.55, center=None, falloff="smooth", aspect: bool = True,
             dither="bayer4", soft: float = 0.7, mask=None, protect=()):
    """Darken toward the frame edges (pass a dark ramp map).

    Args:
        inner: normalised radius (0..1, 1 = edge midpoints) left untouched.
        center: ``(x, y)`` the vignette centres on (default frame centre;
            put it on the focal light).
        aspect: True = ellipse fitted to the frame, False = circle.
        strength: field value at the corners.
    """
    w, h = canvas.w, canvas.h
    cx, cy = center if center is not None else ((w - 1) / 2, (h - 1) / 2)
    yy, xx = _grid(h, w)
    rx, ry = (w / 2, h / 2) if aspect else (max(w, h) / 2,) * 2
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    dmax = math.sqrt(2.0)
    u = np.clip((d - inner) / max(dmax - inner, 1e-6), 0, 1)
    f = _curve(u, falloff) * strength
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=soft,
                       mask=mask, protect=protect)


def quantise_rows(field, levels, sharp: float = 2.6) -> np.ndarray:
    """Continuous level field (0..len(levels)-1) -> ``levels[k]`` values with
    horizontal 1px-stripe transitions between bands (hard bands, no checker).
    ``levels`` = palette indices; returns an int array shaped like ``field``."""
    stripe = np.array([0.72, 0.28, 0.5, 0.88])
    field = np.asarray(field, float)
    base = np.floor(field)
    frac = np.clip((field - base - 0.5) * sharp + 0.5, 0, 1)
    yy = np.arange(field.shape[0])[:, None]
    k = np.clip(base + (frac > stripe[yy % 4]), 0, len(levels) - 1).astype(int)
    return np.asarray(levels)[k]


def halo_bands(canvas, cx: float, cy: float, bands, scale: float = 1.0, *, warp: float = 1.0,
               seed: int = 0, mask=None):
    """Solid concentric glow (no dither, no checker): ``bands`` = ``[(radius,
    colour), ...]`` (any order). Radius is warped by angle noise (+-~7%*warp,
    anti-bullseye) and multiplied by ``scale`` (flicker). A band only paints
    pixels darker than itself, so it lights and never dims. Returns canvas."""
    h, w = canvas.data.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - cx + 0.5, yy - cy + 0.5
    th = np.arctan2(dy, dx)
    p = (seed * 1.7) % 6.283
    wob = 1 + warp * (.07 * np.sin(3 * th + 1.0 + p) + .05 * np.sin(5 * th + 2.0 + p)
                      + .03 * np.sin(9 * th + p))
    rr = np.hypot(dx, dy) / (wob * scale)
    lab = canvas.palette.lab[:, 0]
    ok = canvas.data != TRANSPARENT
    if mask is not None:
        ok &= np.asarray(mask, bool)
    for rad, col in sorted(bands, key=lambda b: -b[0]):
        i = canvas._c(col)
        m = ok & (rr < rad) & (lab[np.minimum(canvas.data, len(lab) - 1)] < lab[i])
        canvas.data[m] = i
    return canvas


def edge_rim(canvas, xs, y: int, light_x: float, steps, ) -> np.ndarray:
    """Distance-graded 1px rim along a horizontal top edge: for each column
    ``x`` in ``xs`` paint ``colour`` of the first ``(max_dist, colour)`` in
    ``steps`` (sorted by distance) with ``|x - light_x| < max_dist``; farther
    columns are untouched. Returns the bool list of painted columns."""
    steps = sorted(steps)
    done = []
    for x in xs:
        d = abs(x - light_x)
        col = next((c for m_, c in steps if d < m_), None)
        if col is not None:
            canvas.px(int(x), int(y), col)
        done.append(col is not None)
    return np.array(done, bool)
