"""Clouds: big flat-bottomed cumulus and low-contrast far cloud banks.

Recipes §1: silhouette from circles of different sizes, flat base, 3-4 tones
(cool sky-tinted shadow, base, light, rim on the light side), no outline.
Each puff is shaded with crescents (lit crescent toward the light, shadow
crescent away from it), and front puffs are drawn over back puffs, which
gives the stacked highlight arcs that read as "billowing".
"""
from __future__ import annotations

import numpy as np

from ..animate import wave
from ..canvas import Canvas
from ._util import colors as _merge, rng, shift_mask

DEFAULTS = {"light": "cream", "mid": "sky_3", "shadow": "sky_2"}


def _puffs(w, h, g):
    """Seeded puff list [(cx, cy, r)] in a box (0..w, 0..h), base at y=h."""
    puffs = []
    # top dome(s): biggest, back
    n_top = 1 if w < 50 else 2
    tops = []
    for i in range(n_top):
        r = h * g.uniform(0.32, 0.40)                     # [tuned]
        cx = w * (0.5 if n_top == 1 else (0.34 + 0.30 * i)) + g.uniform(-3, 3)
        cy = r + 1 + (i * h * g.uniform(0.05, 0.18))
        tops.append((cx, cy, r))
    puffs += [(cx, cy, r, 0) for cx, cy, r in tops]
    # small knobs on the domes break the perfect circles [recipe]
    for cx, cy, r in tops:
        for _ in range(2):
            a = g.uniform(-2.4, -0.7)                     # upper arc
            rr = r * g.uniform(0.35, 0.5)
            puffs.append((cx + (r - rr * 0.6) * np.cos(a), cy + (r - rr * 0.6) * np.sin(a), rr, 0))
    # shoulders
    for side in (-1, 1):
        r = h * g.uniform(0.24, 0.30)
        cx = w / 2 + side * w * g.uniform(0.24, 0.31)
        cy = h - r * g.uniform(1.25, 1.5)
        puffs.append((cx, cy, r, 0))
    # bottom row: front, tapering to the ends so the base has round corners
    n_bot = max(3, int(w // 17))                           # [tuned] few, big

    for i in range(n_bot):
        u = (i + 0.5) / n_bot
        taper = 0.55 + 0.45 * np.sin(np.pi * u)           # [tuned]
        r = min(h * g.uniform(0.2, 0.27), w / n_bot * 0.75) * taper
        cx = u * w + g.uniform(-2, 2)
        cy = h - r * 0.9
        puffs.append((cx, cy, r, 1))
    # keep every puff inside the sprite box (no clipped straight edges)
    return [(float(np.clip(cx, r + 1, w - r - 2)), float(max(cy, r + 1)), r, tone)
            for cx, cy, r, tone in puffs]


def cumulus(c, x: int, y_base: int, w: int, h: int, seed: int = 0, t=None,
            period=None, colors=None, light=(-1, -1), base_band: int = 2,
            only=None):
    """Draw a cumulus cloud whose flat base sits on row ``y_base`` and whose
    box spans ``x .. x+w`` horizontally and ``h`` rows up. See
    :func:`make_cumulus` for the options. ``only``: paint only over these
    colours (keeps clouds behind hills)."""
    spr = make_cumulus(c.palette, w, h, seed, t, period, colors, light, base_band)
    if only is None:
        c.blit(spr, x, y_base - h + 1)
    else:
        tmp = c.copy()
        tmp.blit(spr, x, y_base - h + 1)
        ids = [c._c(o) for o in only]
        m = np.isin(c.data, ids)
        c.data[m] = tmp.data[m]
    return c


def make_cumulus(pal, w: int, h: int, seed: int = 0, t=None, period=None,
                 colors=None, light=(-1, -1), base_band: int = 2) -> Canvas:
    """Cumulus cloud sprite (transparent background), ``w x h`` pixels."""
    from ._util import disc_mask
    col = _merge(DEFAULTS, colors)
    g = rng(seed)
    puffs = _puffs(w, h, g)
    # sort: back (high, big) first, front (low) last
    puffs.sort(key=lambda p: p[1])
    if t is not None and period:
        breathed = []
        for i, (cx, cy, r, tone) in enumerate(puffs):
            if i < 3:                                   # the top puffs breathe
                r = r + 0.9 * wave(t, period, i / 3)   # [tuned] +-1px
            breathed.append((cx, cy, r, tone))
        puffs = breathed
    c = Canvas(w, h, pal)
    ids = {k: c._c(v) for k, v in col.items()}
    tones = [ids["light"], ids["mid"], ids["shadow"]]
    lx, ly = light
    for cx, cy, r, tone in puffs:
        m = disc_mask(w, h, cx, cy, r)
        # tone 0 = top domes (catch the sun), 1 = shoulders + base row (in
        # their own shade); shading by form, not by outline: no pillow [tuned]
        sl = max(1, int(round(r * (0.28 if tone == 0 else 0.16))))  # lit crescent [tuned]
        lit = m & ~shift_mask(m, -lx * sl, -ly * sl)
        c.data[m] = tones[tone]
        c.data[lit] = tones[max(tone - 1, 0)]
        if tone == 0:                                    # small cool core shadow
            s2 = max(1, int(round(r * 0.36)))      # [tuned]
            sh = m & ~shift_mask(m, lx * s2, ly * s2) & ~lit
            c.data[sh] = tones[1]
    # flat base + deep band along it [recipe]
    solid = c.data != 255
    for yy in range(h - base_band, h):
        c.data[yy][solid[yy]] = ids["shadow"]
    # break perfect circles: carve/add a few 2px nicks on the upper edge
    edge = solid & ~shift_mask(solid, 0, 1)            # top edge pixels
    ys, xs = np.nonzero(edge)
    for i in g.choice(len(xs), size=min(len(xs), max(2, w // 18)), replace=False):
        if ys[i] > 1:
            c.data[ys[i] - 1, xs[i]:xs[i] + 2] = ids["light"]
    return c


def cloud_bank(c, x: int, y: int, w: int, h: int = 6, seed: int = 0, colors=None):
    """Far, flat, low-contrast clouds near the horizon: a few wide flat
    overlapping ellipses merged into strips with a flat shaded underside
    (2 tones) [recipe]."""
    col = _merge({"light": "cream", "shadow": "sky_2"}, colors)
    g = rng(seed)
    tmp = Canvas(c.w, c.h, c.palette)
    xx = x + g.uniform(-10, 10)
    while xx < x + w:
        strip = g.uniform(20, 50)                       # one strip of cloud [tuned]
        for _ in range(int(strip // 9) + 1):
            rw = g.uniform(5, 11)
            rh = g.uniform(1.5, h / 2)
            cx = xx + g.uniform(0, strip)
            tmp.ellipse(int(cx - rw), int(y + h - 2 * rh), int(2 * rw), int(2 * rh) + 1, col["light"], fill=True)
        xx += strip + g.uniform(12, 30)
    tmp.data[y + h:, :] = 255
    solid = tmp.data != 255
    tmp.data[y + h - 1][solid[y + h - 1]] = tmp._c(col["shadow"])
    c.blit(tmp, 0, 0)
    return c
