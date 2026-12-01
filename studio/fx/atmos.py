"""Atmosphere: fog bands and reflections (wet ground, water), indexed only.

Numbers from docs/research/cinematic-techniques.md §2 and §4 (tagged [S]
there = starting defaults to tune by eye).
"""
from __future__ import annotations

import math

import numpy as np

from ..animate import saw
from ..canvas import MATRICES, TRANSPARENT
from .lut import as_ramp_map
from .light import _curve, _protect_mask, apply_field

#: fog band edge wave: amplitude px, wavelength px [cinematic §2: 1-2, 40-80]
FOG_EDGE_AMP, FOG_EDGE_WAVE = 1.5, 60
#: reflection wobble: amplitude px, wavelength rows [cinematic §4: A=1, 6-10]
RIPPLE_AMP, RIPPLE_WAVE = 1, 8


def _periodic_noise(w: int, scale: float, seed: int) -> np.ndarray:
    """1-D smooth value noise, exactly periodic over ``w`` px (so a fog band
    scrolled by ``offset`` wraps without a seam). Values 0..1."""
    rng = np.random.default_rng(seed)
    k = max(1, int(round(w / max(scale, 1))))
    knots = rng.random(k)
    x = np.arange(w) * k / w
    i0 = np.floor(x).astype(int) % k
    i1 = (i0 + 1) % k
    f = x - np.floor(x)
    f = f * f * (3 - 2 * f)
    return knots[i0] * (1 - f) + knots[i1] * f


def fog_layer(canvas, y_range, ramp_map, density: float = 0.6, dither="bayer4", *,
              profile: str = "bottom", steps: int | None = None, soft: float = 1.0,
              edge_amp: float = FOG_EDGE_AMP, edge_wave: float = FOG_EDGE_WAVE,
              wisps: float = 0.0, wisp_scale: float = 40, offset: float = 0,
              seed: int = 0, mask=None, protect=()):
    """Horizontal fog band between planes.

    Args:
        y_range: ``(y0, y1)`` rows of the band (6-14 px tall between depth
            planes, or tall for a ground fog).
        ramp_map: fog ramp map, e.g. ``fog_ramp(pal, 'ambient_3', 3)``.
        density: field value at the densest row (1 = the full ramp).
        profile: ``'bottom'`` (densest at y1, thinning upward - fog lying on
            the ground), ``'top'``, ``'center'`` or ``'flat'``.
        edge_amp, edge_wave: the thin edge follows a sine of this amplitude
            (px) and wavelength (px); 0 = straight.
        wisps: 0..1 how much periodic noise modulates density along x.
        offset: horizontal scroll in px (e.g. ``saw(t, P) * canvas.w``); the
            wave and the noise both wrap over the canvas width -> seamless.
    """
    y0, y1 = y_range
    w, h = canvas.w, canvas.h
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    xs = (xx - offset) % w
    wave = 0.0
    if edge_amp:          # whole number of waves over the width -> wraps cleanly
        nwave = max(1, round(w / max(edge_wave, 1)))
        wave = edge_amp * np.sin(2 * math.pi * nwave * xs / w)
    span = max(y1 - y0, 1)
    if profile == "bottom":
        u = (yy - (y0 + wave)) / span
        inside = yy <= y1
    elif profile == "top":
        u = ((y1 + wave) - yy) / span
        inside = yy >= y0
    elif profile == "center":
        u = 1 - np.abs(yy - (y0 + y1) / 2 - wave) / (span / 2)
        inside = True
    elif profile == "flat":
        u = ((yy >= y0 + wave) & (yy < y1 + wave)).astype(float)
        inside = True
    else:
        raise ValueError("profile must be bottom, top, center or flat")
    f = _curve(np.clip(u, 0, 1), "smooth") * inside
    if wisps:
        nz = _periodic_noise(w, wisp_scale, seed)
        nzx = nz[xs.astype(int) % w]
        f = f * (1 - wisps + wisps * nzx * 1.4).clip(0, 1.2)
    f = np.clip(f * density, 0, 1)
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=soft,
                       mask=mask, protect=protect)


def depth_fog(canvas, depth, ramp_map, k: float = 2.0, steps: int | None = None, *,
              dither="bayer4", soft: float = 0.6, mask=None, protect=()):
    """Volumetric depth fog: ``f = 1 - exp(-k * depth)`` (cinematic §2,
    k = 1.5-3), normalised so depth 1 -> 1, quantised to the ramp levels.

    Args:
        depth: float ``(h, w)`` array 0 (near) .. 1 (far), or a dict
            ``{plane_value: bool mask}``.
    """
    if isinstance(depth, dict):
        d = np.zeros((canvas.h, canvas.w))
        for v, m in depth.items():
            d[np.asarray(m, bool)] = v
        depth = d
    depth = np.clip(np.asarray(depth, float), 0, 1)
    f = (1 - np.exp(-k * depth)) / (1 - math.exp(-k))
    return apply_field(canvas, f, ramp_map, steps, dither=dither, soft=soft,
                       mask=mask, protect=protect)


def reflection(canvas, region, axis_y: int, ripple=(RIPPLE_AMP, RIPPLE_WAVE),
               darken_map=None, *, t=None, period: float = 1.0, mask=None,
               strength: float = 1.0, fade: float = 0.0, source=None,
               bright_only: float | None = None, stretch: float = 1.0,
               dashes: tuple | None = None, dither="bayer4", seed: int = 0,
               lights=None, light_radius: float = 8.0):
    """Mirror the scene above ``axis_y`` into ``region`` (water, wet ground).

    Row ``axis_y + k`` samples source row ``axis_y - 1 - k // stretch``
    (k >= 0) shifted sideways by ``round(A * sin(2*pi*(k/wave + t/period)))``.

    Args:
        region: ``(x, y, w, h)`` destination box (usually starts at axis_y).
        ripple: ``(amplitude_px, wavelength_rows)``, an int amplitude, or
            None for a still mirror.
        darken_map: LUT or RampMap applied to reflected colours (darker /
            pulled toward the ground colour, 1-2 steps). With a RampMap and
            ``fade`` > 0, farther rows use stronger levels.
        t, period: animate the wobble (``period`` must divide the loop).
        mask: bool ``(h, w)`` - only these pixels reflect (puddles).
        strength: 0..1 share of region pixels that show the reflection
            (ordered dither; 1 = full mirror, 0.5 = wet sheen).
        fade: 0..1, the reflection thins out toward the region's far edge.
        source: Canvas to reflect instead of this canvas (e.g. a layer).
        bright_only: only source pixels at least this OKLab L reflect
            (wet asphalt: lights only, cinematic §4; e.g. 0.6).
        stretch: >1 stretches the reflection vertically (2-4 = streaks).
        dashes: ``(on, off)`` rows - break streaks into dashes.
        lights: ``[(x, y), ...]`` light-source points: only source pixels
            within ``light_radius`` of one reflect (default ``bright_only``
            0.6 when not given), giving a streak under each lamp only.
    Returns the canvas.
    """
    src_c = source if source is not None else canvas
    src = src_c.data.copy()
    rx, ry, rw, rh = region
    H, W = canvas.h, canvas.w
    if isinstance(ripple, (int, float)) and not isinstance(ripple, bool):
        amp, wave = float(ripple), RIPPLE_WAVE
    elif ripple:
        amp, wave = float(ripple[0]), float(ripple[1])
    else:
        amp, wave = 0.0, 1.0
    ph = saw(t, period) if t is not None else 0.0
    rng = np.random.default_rng(seed)
    row_jit = rng.random(max(rh, 1)) * 0.25
    rm = as_ramp_map(darken_map) if darken_map is not None else None
    m = MATRICES[dither or "none"]
    nM = m.shape[0]
    Lsrc = src_c.palette.lab[:, 0]
    if lights:
        if bright_only is None:
            bright_only = 0.6
        yy, xx = np.indices(src.shape)
        near = np.zeros(src.shape, bool)
        for lx, ly in lights:
            near |= (xx - lx) ** 2 + (yy - ly) ** 2 <= light_radius ** 2
        src = np.where(near, src, TRANSPARENT).astype(src.dtype)
    allowed = ~_protect_mask(canvas, ())
    if mask is not None:
        allowed &= np.asarray(mask, bool)
    for j in range(rh):
        y = ry + j
        if not 0 <= y < H:
            continue
        k = y - axis_y
        if k < 0:
            continue
        if dashes and (k % (dashes[0] + dashes[1])) >= dashes[0]:
            continue
        sy = axis_y - 1 - int(k // max(stretch, 1e-6))
        if not 0 <= sy < src.shape[0]:
            continue
        dx = int(round(amp * math.sin(2 * math.pi * (k / wave + ph + row_jit[j])))) if amp else 0
        xs = np.arange(rx, rx + rw)
        ok = (xs >= 0) & (xs < W)
        xs = xs[ok]
        sx = np.clip(xs - dx, 0, src.shape[1] - 1)
        col = src[sy, sx]
        keep = (col != TRANSPARENT) & allowed[y, xs]
        if bright_only is not None:
            Lc = np.where(col != TRANSPARENT, Lsrc[np.minimum(col, len(Lsrc) - 1)], 0)
            keep &= Lc >= bright_only
        u = j / max(rh - 1, 1)
        share = strength * (1 - fade * u)
        if share < 1:
            keep &= m[y % nM, xs % nM] < share
        if rm is not None:
            lvl = 1 + int(fade * u * (len(rm) - 1) + 0.5) if fade else 1
            col = rm.level(lvl)[col]
        canvas.data[y, xs[keep]] = col[keep]
    return canvas


def light_streak(canvas, x: int, y0: int, colors, length: int = 58, *, t: float = 0.0,
                 period: float = 4.0, width: int = 9, shrink: float = 7.5, wobble: float = 1.6,
                 wave_len: float = 11.0, seg: int = 8, gaps: bool = True):
    """Hand-built water reflection of a lamp: one continuous column from
    ``(x, y0)`` down, brightest at the source, narrowing (``width`` - k/``shrink``)
    and cooling through ``colors`` (one per ``seg`` rows). Sways +-``wobble`` px
    with ``t/period`` (loops) and has irregular ripple gaps below row 14.
    Draws only (no palette ramps); returns the canvas."""
    for k in range(length):
        sh = int(round(wobble * math.sin(2 * math.pi * (k / wave_len + t / period))))
        wd = max(1, int(round(width - k / shrink)))
        col = colors[min(len(colors) - 1, k // seg)]
        for dx in range(-(wd // 2), wd - wd // 2):
            if gaps and k > 14 and ((dx * 7 + k * 3 + (k // 3)) % 5 == 0):
                continue
            canvas.px(x + sh + dx, y0 + k, col)
    return canvas
