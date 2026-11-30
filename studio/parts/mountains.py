"""Mountain ranges with atmospheric perspective, plus haze bands.

Recipes §5 + §2: far layers are lighter, cooler, fewer tones and reuse sky
colours; near layers are darker and more saturated. Each peak is split into
a lit and a shadow face along a jagged spine running down from the summit
(steps of 1-3 px); optional 2-tone snow caps; a dithered haze band hides
the foot of each layer.
"""
from __future__ import annotations

import numpy as np

from ..canvas import MATRICES
from ._util import colors as _merge, rng

#: depth 0 = farthest. lit/shadow faces + snow tones [recipe: far = 1-2 tones]
LAYERS = [
    {"lit": "sky_2", "shadow": "sky_1", "snow": "cream", "snow_shadow": "sky_3"},
    {"lit": "sky_1", "shadow": "night_3", "snow": "cream", "snow_shadow": "sky_2"},
    {"lit": "grass_2", "shadow": "grass_1", "snow": "cream", "snow_shadow": "sky_3"},
]


def mountain_range(c, base_y: int, height: int, seed: int = 0, depth: int = 0,
                   peaks: int = 3, x0: int = 0, x1: int | None = None,
                   snow: float = 0.0, colors=None, light=(-1, -1)):
    """Draw a range of ``peaks`` summits whose feet sit on ``base_y``.

    Args:
        height: tallest summit height in px above ``base_y``.
        depth: 0 (far) .. 2 (near) picks the atmospheric colour set.
        snow: fraction of each peak's height capped with snow (0 = none).
        light: direction toward the light; ``light[0] < 0`` = lit from left.
    Returns:
        ridge profile (top y per column from ``x0``).
    """
    x1 = c.w if x1 is None else x1
    col = _merge(LAYERS[min(depth, len(LAYERS) - 1)], colors)
    g = rng(seed)
    W = x1 - x0
    xs = np.arange(x0, x1)
    ridge = np.full(W, float(base_y))
    owner = np.full(W, -1)
    summits = []
    for i in range(peaks):
        px_ = x0 + (i + 0.5) * W / peaks + g.uniform(-W / peaks * 0.3, W / peaks * 0.3)
        ph = height * g.uniform(0.6, 1.0) if i else height * g.uniform(0.85, 1.0)
        sl, sr = g.uniform(0.55, 1.0), g.uniform(0.55, 1.0)   # slopes [tuned]
        top = base_y - ph
        y = np.where(xs < px_, top + (px_ - xs) * sl, top + (xs - px_) * sr)
        better = y < ridge
        ridge = np.where(better, y, ridge)
        owner = np.where(better, i, owner)
        summits.append((px_, top))
    # roughen the ridge with monotone-ish steps: small seeded walk, +-1
    walk = np.cumsum(g.integers(-1, 2, W)) * 0.35
    walk -= np.convolve(walk, np.ones(9) / 9, mode="same")
    ridge = np.round(ridge + walk).astype(int)
    lit, shadow = c._c(col["lit"]), c._c(col["shadow"])
    # spine of each summit: x offset drifting as it descends (1-3px steps)
    spines = []
    for px_, top in summits:
        off, sp = 0.0, {}
        for yy in range(int(top), base_y + 1):
            if (yy - int(top)) % int(g.integers(2, 4)) == 0:
                off += g.uniform(-0.6, 1.4) * (-light[0])     # drifts to the shadow side
            sp[yy] = px_ + off
        spines.append(sp)
    for i, x in enumerate(range(x0, x1)):
        if not 0 <= x < c.w:
            continue
        top = max(ridge[i], 0)
        if top > base_y:
            continue
        k = owner[i]
        for yy in range(top, min(base_y + 1, c.h)):
            spine = spines[k].get(yy, summits[k][0])
            on_light_side = (x - spine) * light[0] > 0
            c.data[yy, x] = lit if on_light_side else shadow
    if snow > 0:
        sn, ss = c._c(col["snow"]), c._c(col["snow_shadow"])
        for k, (px_, top) in enumerate(summits):
            cap = (base_y - top) * snow
            for i, x in enumerate(range(x0, x1)):
                if owner[i] != k or not 0 <= x < c.w:
                    continue
                edge = top + cap + 2 * np.sin(x * 1.7 + k) + g.integers(0, 2)  # ragged lower edge
                for yy in range(max(ridge[i], 0), int(edge)):
                    c.data[yy, x] = sn if c.data[yy, x] == lit else ss
    return ridge


def haze_band(c, y: int, h: int, color="haze", x0: int = 0, x1: int | None = None,
              only=None):
    """Dithered fog band: solid at the bottom row, fading out upward over
    ``h`` rows (Bayer 4x4, 2 colours only [recipe])."""
    x1 = c.w if x1 is None else x1
    ci = c._c(color)
    m = MATRICES["bayer4"]
    ok = None if only is None else [c._c(o) for o in only]
    for yy in range(max(y, 0), min(y + h, c.h)):
        f = (yy - y + 0.5) / h
        xs = np.arange(max(x0, 0), min(x1, c.w))
        hit = f > m[yy % 4, xs % 4]
        if ok is not None:
            hit &= np.isin(c.data[yy, xs], ok)
        c.data[yy, xs[hit]] = ci
    return c
