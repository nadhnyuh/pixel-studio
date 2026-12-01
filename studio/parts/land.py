"""Hills, fields, grass texture, flowers and swaying foreground tufts.

Recipes §2: atmospheric perspective per layer (far = lighter, cooler, fewer
tones, no blades; near = most saturated, blades visible), hill tops broken by
1-2px grass nubs every 3-6px, flowers in clusters of 3-5.
"""
from __future__ import annotations

import math

import numpy as np

from ..animate import wave
from ._util import colors as _merge, rng

#: per-depth hill colours: rim (top edge), lit band, body [recipe: far
#: layers reuse sky colours, near ones are saturated]
DEPTH = {
    "far": {"rim": "sky_3", "lit": "sky_2", "body": "sky_2"},
    "mid": {"rim": "grass_4", "lit": "grass_3", "body": "grass_2"},
    "near": {"rim": "grass_4", "lit": "grass_3", "body": "grass_3"},
}


def hill_profile(x0: int, x1: int, base_y: float, amp: float = 10, seed: int = 0,
                 waves: int = 2, wavelength: float = 140) -> np.ndarray:
    """Top y of a rolling hill for each x in ``[x0, x1)`` (sum of seeded
    sines; the first has ``wavelength`` px, each next one is ~2.3x shorter
    and ~2.5x weaker)."""
    g = rng(seed)
    xs = np.arange(x0, x1)
    y = np.full(len(xs), float(base_y))
    for k in range(waves):
        lam = wavelength / (2.3 ** k)
        a = amp / (2.5 ** k)
        y += a * np.sin(2 * math.pi * xs / lam + g.uniform(0, 6.283))
    return np.round(y).astype(int)


def ridge_profile(x0: int, x1: int, pts, rough: float = 1.0, seed: int = 0) -> np.ndarray:
    """Jagged ridge: polyline control points ``[(x, y), ...]`` plus midpoint
    displacement -> int top y per column of ``[x0, x1)`` (use for mountains
    and rock; ``hill_profile`` is the smooth version)."""
    g = rng(seed)
    xs = np.arange(x0, x1)
    px, py = zip(*pts)
    base = np.interp(xs, px, py)
    n = 1
    while n < len(xs):
        n *= 2
    noise = np.zeros(n + 1)
    amp = rough * min(n, 256) / 12
    seg = n
    while seg > 1:
        for a in range(0, n, seg):
            m = a + seg // 2
            noise[m] = (noise[a] + noise[a + seg]) / 2 + g.uniform(-amp, amp)
        seg //= 2
        amp *= 0.66
    return np.round(base + noise[:len(xs)]).astype(int)


def hill(c, base_y: float, amp: float = 10, seed: int = 0, depth: str = "mid",
         colors=None, x0: int = 0, x1: int | None = None, wavelength: float = 140,
         lit_band: int = 3, nubs: bool = True, profile=None) -> np.ndarray:
    """Draw a hill from its profile down to the canvas bottom.

    Light is from above: a 1px rim, a lit band ``lit_band`` px deep with a
    ragged lower edge (no banding: run ends are staggered by seed), then the
    body colour. Returns the profile (top y per column from ``x0``).
    """
    x1 = c.w if x1 is None else x1
    col = _merge(DEPTH[depth], colors)
    g = rng(seed + 1000)
    prof = profile if profile is not None else hill_profile(x0, x1, base_y, amp, seed, wavelength=wavelength)
    body, lit, rim = c._c(col["body"]), c._c(col["lit"]), c._c(col["rim"])
    # ragged lit-band depth: runs of 3-7 columns at one depth [tuned]
    depths = np.empty(len(prof), int)
    i = 0
    while i < len(prof):
        run = int(g.integers(3, 8))
        depths[i:i + run] = lit_band + int(g.integers(-1, 2))
        i += run
    for i, x in enumerate(range(x0, x1)):
        if not 0 <= x < c.w:
            continue
        top = max(int(prof[i]), 0)
        c.data[top:, x] = body
        c.data[top:min(top + depths[i], c.h), x] = lit
        if 0 <= prof[i] < c.h:
            c.data[prof[i], x] = rim
    if nubs:                     # 1-2px grass nubs every 3-6px [recipe]
        x = x0 + int(g.integers(0, 4))
        while x < x1:
            i = x - x0
            hgt = 1 + int(g.random() < 0.35)
            for k in range(1, hgt + 1):
                c.px(x, prof[i] - k, col["rim"])
            c.px(x, prof[i], col["lit"]) if hgt == 2 else None
            x += int(g.integers(3, 7))
    return prof


def grass_texture(c, rect, depth: str = "near", seed: int = 0, colors=None,
                  density: float = 0.05, only=None):
    """Grass marks by depth [recipe]: near = 1px vertical blades 2-3px tall
    in a dark and a light tone; mid = 1-2px clumps; far = nothing."""
    if depth == "far":
        return c
    col = _merge({"dark": "grass_2", "light": "grass_4"}, colors)
    x, y, w, h = rect
    g = rng(seed)
    n = int(w * h * density)
    ok = None if only is None else {c._c(o) for o in only}
    for _ in range(n):
        bx, by = int(g.integers(x, x + w)), int(g.integers(y, y + h))
        if ok is not None and c.get(bx, by) not in ok:
            continue
        tone = col["dark"] if g.random() < 0.6 else col["light"]   # [tuned] 60/40
        tall = (2 + int(g.random() < 0.5)) if depth == "near" else (1 + int(g.random() < 0.4))
        for k in range(tall):
            if ok is None or c.get(bx, by - k) in ok or k > 0:
                c.px(bx, by - k, tone)
        if depth == "near" and g.random() < 0.5:   # a second blade beside: cluster
            c.px(bx + 1, by, tone)
    return c


def flowers(c, rect, seed: int = 0, clusters: int = 10, colors=None, only=None,
            size_by_depth: bool = True):
    """Flower clusters of 3-5 dots, 2 colours per kind [recipe]; clusters
    lower in ``rect`` (nearer) get 2px blooms."""
    kinds = (colors or {}).get("kinds", [("sun_1", "sun_2"), ("cream", "haze"), ("orange", "sun_2")])
    x, y, w, h = rect
    g = rng(seed)
    ok = None if only is None else {c._c(o) for o in only}
    for _ in range(clusters):
        cx, cy = int(g.integers(x, x + w)), int(g.integers(y, y + h))
        a, b = kinds[int(g.integers(len(kinds)))]
        near = size_by_depth and (cy - y) > h * 0.6
        for _ in range(int(g.integers(3, 6))):
            fx, fy = cx + int(g.integers(-3, 4)), cy + int(g.integers(-2, 3))
            if ok is not None and c.get(fx, fy) not in ok:
                continue
            c.px(fx, fy, a)
            if near:
                c.px(fx + 1, fy, b)
    return c


def grass_tufts(c, ground, seed: int = 0, t=None, period: float = 2.0,
                spacing=(5, 11), height=(4, 8), colors=None, x0: int = 0):
    """Foreground tufts along ``ground`` (y per column from ``x0``) whose
    tips sway 1px in a wind wave travelling right (phase = x/wavelength).
    Roots never move [recipe]."""
    col = _merge({"dark": "grass_1", "mid": "grass_2", "light": "grass_4"}, colors)
    g = rng(seed)
    x = x0 + int(g.integers(0, spacing[1]))
    while x < x0 + len(ground) - 2:
        gy = int(ground[x - x0]) + int(g.integers(1, 6))
        hgt = int(g.integers(height[0], height[1] + 1))
        lean = 0
        if t is not None:
            lean = round(wave(t, period, -x / 90.0))      # wind wave [tuned] 90px
        blades = ((-2, 0.7, "dark"), (0, 1.0, "mid"), (2, 0.8, "light"), (1, 0.55, "dark"))
        for dx, k, tone in blades:
            hh = max(2, int(hgt * k))
            tip = (x + dx + (1 if dx > 0 else -1 if dx < 0 else 0) + lean, gy - hh)
            mid = (x + dx + (lean if hh > 4 else 0) // 2, gy - hh // 2)
            c.line(x + dx, gy, *mid, col[tone]).line(*mid, *tip, col[tone])
        x += int(g.integers(spacing[0], spacing[1] + 1))
    return c


def path(c, top_x: int, top_y: int, bottom_x: int, bottom_y: int,
         top_w: int = 2, bottom_w: int = 30, colors=None, seed: int = 0):
    """A dirt path narrowing toward a vanishing point (lead-in line)."""
    col = _merge({"body": "haze", "edge": "skin_1", "stone": "skin_1"}, colors)
    pts = [(top_x - top_w / 2, top_y), (top_x + top_w / 2, top_y),
           (bottom_x + bottom_w / 2, bottom_y), (bottom_x - bottom_w / 2, bottom_y)]
    c.polygon(pts, col["body"])
    c.line(int(pts[0][0]), top_y, int(pts[3][0]), bottom_y, col["edge"])
    c.line(int(pts[1][0]), top_y, int(pts[2][0]), bottom_y, col["edge"])
    g = rng(seed)
    for _ in range(max(2, (bottom_y - top_y) // 8)):     # pebbles: 2px clusters
        f = g.random() ** 0.6
        yy = int(top_y + f * (bottom_y - top_y))
        half = (top_w + f * (bottom_w - top_w)) / 2 - 2
        xx = int(top_x + f * (bottom_x - top_x) + g.uniform(-half, half))
        c.px(xx, yy, col["stone"])
        if f > 0.5:
            c.px(xx + 1, yy, col["stone"])
    return c
