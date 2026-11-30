"""Hand-made light: glows, light cones, night grading.

Recipes §7-§8: no alpha. Each glow ring remaps whatever is under it to the
nearest palette colour after mixing toward the light colour (inner rings
more), so each surface brightens inside its own hue family. Outer ring edge
is a checker dither. Flicker = ring radius +-1px on a period dividing the loop.
"""
from __future__ import annotations

import numpy as np

from ..animate import cycle
from ..canvas import MATRICES
from ._util import colors as _merge, tint_lut

#: (radius fraction, mix amount, extra lightness) per ring, inner -> outer [tuned]
RINGS = ((0.35, 0.55, 0.10), (0.65, 0.32, 0.05), (1.0, 0.16, 0.02))
#: colours a warm light may turn things into (house palette) [tuned]
WARM = ("haze", "sun_1", "sun_2", "orange", "red", "rose", "skin_0", "skin_1", "skin_2",
        "wood_1", "wood_2", "wood_3", "cream", "grass_3", "grass_4")


def glow(c, cx: int, cy: int, radius: int = 20, core: int = 2, color="sun_1",
         core_color="cream", t=None, period: float = 1.0, rings=RINGS,
         squash: float = 1.0, protect=(), dither_edge: bool = True, seed: int = 0,
         candidates=None, soft: int = 2):
    """Radial glow centred on ``(cx, cy)``.

    Args:
        radius: outer radius in px [recipe 4-8x the core].
        core: core radius drawn in ``core_color`` (0 = no core).
        squash: vertical radius factor (0.5 = flat pool of light on a table).
        protect: colours never remapped (e.g. the lamp's own pixels).
        candidates: colours the light may produce (e.g. :data:`WARM`);
            default any palette colour.
        soft: width in px of the ordered-dither seam at each ring edge
            (2 = checker line, 5-8 = soft falloff for big wall glows).
        t, period: flicker, outer radius changes by +-1px in 4 poses.
    """
    pal = c.palette
    r_out = radius + ((0, 1, 0, -1)[cycle(t, period, 4)] if t is not None else 0)
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    d = np.sqrt((xx - cx) ** 2 + ((yy - cy) / max(squash, 1e-3)) ** 2)
    keep = np.isin(c.data, [c._c(p) for p in protect]) | (c.data == 255)
    m = MATRICES["bayer2" if soft <= 2 else "bayer4"]
    n = m.shape[0]
    # apply outer ring first, inner rings overwrite
    src = c.data.copy()
    for frac, amt, lift in reversed(rings):
        lut = tint_lut(pal, color, amt, lift, candidates=candidates)
        rr = r_out * frac
        inside = d <= rr
        if dither_edge:                                 # dither seam on every ring edge
            band = (d > rr - soft) & inside
            keepf = np.clip((rr - d) / max(soft, 1), 0, 1)
            inside &= ~band | (keepf > m[yy % n, xx % n])
        mask = inside & ~keep
        c.data[mask] = lut[src[mask]]
    if core:
        c.ellipse(cx - core, cy - int(core * squash), 2 * core + 1, int(2 * core * squash) + 1,
                  core_color, fill=True)
    return c


def light_cone(c, apex, left, right, color="sun_1", amount: float = 0.35,
               lift: float = 0.06, protect=(), fade: bool = True, candidates=None):
    """Brighten everything inside the triangle ``apex, left, right`` by
    remapping toward ``color``; with ``fade`` the last third is dithered
    75 -> 50 -> 25% [recipe god-ray fade]."""
    from ..canvas import Canvas
    pal = c.palette
    tri = Canvas(c.w, c.h, pal)
    tri.polygon([apex, left, right], 0)
    mask = tri.data == 0
    if fade:
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        ay = apex[1]
        by = max(left[1], right[1])
        f = (yy - ay) / max(by - ay, 1)
        thr = MATRICES["bayer4"][yy % 4, xx % 4]
        keepfrac = np.clip((1 - f) * 3, 0, 1)           # last third fades out
        mask &= thr < keepfrac
    mask &= ~np.isin(c.data, [c._c(p) for p in protect]) & (c.data != 255)
    lut = tint_lut(pal, color, amount, lift, candidates=candidates)
    c.data[mask] = lut[c.data[mask]]
    return c


def grade(c, toward="night_2", amount: float = 0.45, lift: float = -0.05,
          rect=None, protect=()):
    """Night/mood grading of a region: remap every colour toward ``toward``
    (recipes §6: at night everything except lights loses saturation and
    shifts blue-violet)."""
    lut = tint_lut(c.palette, toward, amount, lift, exclude=protect)
    x, y, w, h = rect or (0, 0, c.w, c.h)
    v = c.data[max(y, 0):y + h, max(x, 0):x + w]
    c.data[max(y, 0):y + h, max(x, 0):x + w] = lut[v]
    return c
