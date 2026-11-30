"""Water: a lake that reflects the scene above it, and a waterfall.

Recipes §4. Lake = vertically flipped copy of what is above the shore,
squashed a little, tinted toward the water colour and mapped back to the
palette; every few rows shift +-1px (ripples, animated as a sine over x);
short 1px highlight streaks, longer and sparser near the viewer; a 1px light
shore line. Waterfall = lip, falling streak bands that darken as they fall,
and foam at the bottom, all scrolling on one seamless period.
"""
from __future__ import annotations

import numpy as np

from ..animate import cycle, saw, wave
from ._util import colors as _merge, rng, tint_lut


def lake(c, rect, seed: int = 0, t=None, period: float = 2.0, colors=None,
         squash: float = 0.9, tint: float = 0.35, darken: float = -0.06,
         streaks: int = 10, shore: bool = True):
    """Fill ``rect`` (x, y, w, h) with a reflecting lake.

    Args:
        squash: reflection height / original height [recipe 0.8-1.0].
        tint: how far reflected colours move toward ``colors['water']``.
        darken: OKLab L added to the reflection (one step darker).
        t, period: animate ripples and streak shimmer (period divides the loop).
    """
    col = _merge({"water": "sky_1", "streak": "sky_3", "glint": "cream",
                  "shore": "sky_3"}, colors)
    x, y, w, h = rect
    pal = c.palette
    lut = tint_lut(pal, col["water"], tint, darken)
    src = c.data.copy()
    g = rng(seed)
    row_phase = g.random(h)
    for j in range(h):
        yy = y + j
        if not 0 <= yy < c.h:
            continue
        sy = y - 1 - int(j / squash)
        row = src[sy, :] if 0 <= sy < c.h else np.full(c.w, c._c(col["water"]), np.uint8)
        row = lut[row]
        # ripple: every other pair of rows shifts by -1/0/+1
        if (j // 2) % 2 == 1:
            sh = round(wave(t, period, row_phase[j])) if t is not None else (1 if j % 3 else -1)
            row = np.roll(row, sh)
        xa, xb = max(x, 0), min(x + w, c.w)
        c.data[yy, xa:xb] = row[xa:xb]
    # highlight streaks: near = longer, sparser [recipe]
    for i in range(streaks):
        f = g.random()
        sy = y + 1 + int(f * (h - 2))
        ln = 2 + int(f * 6)
        sx = int(g.integers(x, x + max(w - ln, 1)))
        on = True if t is None else cycle(t, period, 3, i / streaks) != 0
        if on:
            c.rect(sx, sy, ln, 1, col["streak"])
            if ln > 5:
                c.px(sx + ln // 2, sy, col["glint"])
    if shore:
        c.rect(x, y, w, 1, col["shore"])
    return c


def waterfall(c, rect, t=None, period: float = 0.5, seed: int = 0, colors=None,
              foam_h: int = 6):
    """Waterfall in ``rect``: bright lip, streak bands scrolling down one
    pattern length per ``period`` [recipe: 1-2px/frame, 3 tones], darker in
    the lower part, foam clusters cycling 4 poses at the bottom."""
    col = _merge({"lip": "cream", "light": "sky_3", "mid": "sky_2", "dark": "sky_1",
                  "foam": "cream", "foam_shade": "sky_3"}, colors)
    x, y, w, h = rect
    g = rng(seed)
    L = 12                                               # pattern length px [tuned]
    off = int(saw(t, period) * L) if t is not None else 0
    ids = [c._c(col[k]) for k in ("light", "mid", "dark")]
    # each column: base tone by band (bands 1-3px wide), dashes of lighter tone
    tone = []
    xx = 0
    while xx < w:
        bw = int(g.integers(1, 4))
        tone += [int(g.integers(0, 3))] * bw
        xx += bw
    pats = []
    for i in range(w):
        p = np.full(L, ids[max(tone[i], 1)], np.uint8)
        s = int(g.integers(0, L))
        dl = int(g.integers(2, 5))
        p[[(s + k) % L for k in range(dl)]] = ids[0]
        pats.append(p)
    fall_h = h - foam_h // 2
    for i in range(w):
        for j in range(fall_h):
            v = pats[i][(j - off) % L]
            if j > fall_h * 0.65 and v == ids[1] and (i + j) % 2 == 0:
                v = ids[2]                               # darkens as it falls
            c.px(x + i, y + j, int(v))
    c.rect(x, y, w, 2, col["lip"])
    c.rect(x, y + 2, w, 1, col["light"])
    # foam: overlapping blobs that change size in 4 poses
    for k in range(max(2, w // 4)):
        fx = x + int((k + 0.5) * w / max(2, w // 4))
        ph = g.random()
        pose = cycle(t, period, 4, ph) if t is not None else 0
        r = 2 + (0, 1, 1, 0)[pose]
        fy = y + h - foam_h // 2
        c.ellipse(fx - r - 1, fy - r + 1, 2 * r + 3, 2 * r - 1, col["foam_shade"], fill=True)
        c.ellipse(fx - r, fy - r, 2 * r + 1, 2 * r - 1, col["foam"], fill=True)
    return c
