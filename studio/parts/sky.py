"""Skies: banded day / sunset / night gradients, stars, sun and moon.

Recipes §1. Bands get thinner toward the horizon, neighbouring bands meet in
a short Bayer seam (2 colours only), plus a few seeded 1px horizontal
streaks of the neighbouring colour (the "linear texture" that hides bands).
"""
from __future__ import annotations

import numpy as np

from ..animate import cycle
from ..canvas import MATRICES
from ._util import colors as _merge, mix_index, rng

#: band colour + share of the sky height, top -> horizon
PRESETS = {
    # thinner toward the horizon [recipe: 80/60/45/35... px]; 3 blues in house
    "day": [("sky_1", 0.40), ("sky_2", 0.33), ("sky_3", 0.27)],
    # indigo -> violet -> rose -> orange -> gold -> pale [recipe §1 sunset]
    "sunset": [("night_2", 0.24), ("night_3", 0.20), ("skin_0", 0.17),
               ("orange", 0.15), ("sun_2", 0.13), ("haze", 0.11)],
    # never pure black [recipe]; top blue-black -> violet near horizon
    "night": [("night_1", 0.42), ("night_2", 0.34), ("night_3", 0.24)],
}

SEAM = 4          # rows of Bayer blend per band edge [recipe 2-4]
STREAKS = 0.04    # streaks per sky column [tuned]


def sky(c, rect=None, mode: str = "day", seed: int = 0, bands=None,
        seam: int = SEAM, streaks: float = STREAKS):
    """Fill ``rect`` (default whole canvas) with a banded sky.

    Args:
        mode: ``'day'``, ``'sunset'`` or ``'night'`` (see :data:`PRESETS`).
        bands: optional ``[(colour, share), ...]`` replacing the preset.
        seam: dithered rows at each band edge (0 = hard edge).
        streaks: density of 1px streak texture near band edges.
    Returns:
        list of band edge y positions (handy for placing clouds/sun).
    """
    x, y, w, h = rect or (0, 0, c.w, c.h)
    spec = bands or PRESETS[mode]
    tot = sum(s for _, s in spec)
    ids = [c._c(col) for col, _ in spec]
    edges, acc = [], y
    for _, s in spec[:-1]:
        acc += h * s / tot
        edges.append(int(round(acc)))
    ya, yb = max(y, 0), min(y + h, c.h)
    xa, xb = max(x, 0), min(x + w, c.w)
    m = MATRICES["bayer4"]
    for yy in range(ya, yb):
        band = sum(yy >= e for e in edges)
        row = np.full(xb - xa, ids[band], np.uint8)
        # blend into the next band across the seam
        for k, e in enumerate(edges):
            if seam and e - seam // 2 <= yy < e + (seam + 1) // 2:
                frac = (yy - (e - seam // 2) + 0.5) / seam
                thr = m[yy % 4, np.arange(xa, xb) % 4]
                row = np.where(frac > thr, ids[k + 1], ids[k]).astype(np.uint8)
        c.data[yy, xa:xb] = row
    # linear streak texture: short 1px runs of the neighbour band colour
    r = rng(seed)
    for k, e in enumerate(edges):
        for _ in range(int(w * streaks)):
            sx = int(r.integers(xa, xb))
            ln = int(r.integers(3, 12))         # [tuned]
            up = r.random() < 0.5
            sy = e - seam // 2 - 1 if up else e + (seam + 1) // 2
            col = ids[k + 1] if up else ids[k]
            if ya <= sy < yb:
                c.data[sy, sx:min(sx + ln, xb)] = col
    return edges


def stars(c, rect, seed: int = 0, density: float = 1 / 80, t=None,
          period: float = 2.0, colors=None, only=None):
    """Seeded star field, denser at the top (recipes §1).

    70% dim 1px, 25% bright 1px, 5% 3x3 crosses [recipe]. With ``t``, about
    1/6 of the stars dim at any moment, cycling over ``period`` seconds
    (must divide the loop). ``only``: draw only over these colours.
    """
    col = _merge({"dim": "night_3", "bright": "sky_3", "core": "cream",
                  "arm": "sky_2"}, colors)
    x, y, w, h = rect
    r = rng(seed)
    n = int(w * h * density)
    xs = r.integers(x, x + w, n)
    # density falls off toward the horizon: sample y with a sqrt bias
    ys = (y + (r.random(n) ** 1.6) * h).astype(int)       # [tuned] 1.6
    kind = r.random(n)
    phase = r.random(n)
    ok_ids = None if only is None else {c._c(o) for o in only}
    for i in range(n):
        sx, sy = int(xs[i]), int(ys[i])
        if ok_ids is not None and c.get(sx, sy) not in ok_ids:
            continue
        dim_now = t is not None and cycle(t, period, 6, float(phase[i])) == 0
        if kind[i] < 0.05:                                  # cross star
            arm = col["dim"] if dim_now else col["arm"]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.px(sx + dx, sy + dy, arm)
            c.px(sx, sy, col["bright"] if dim_now else col["core"])
        elif kind[i] < 0.30:
            c.px(sx, sy, col["dim"] if dim_now else col["bright"])
        elif not dim_now:
            c.px(sx, sy, col["dim"])
    return c


def sun(c, cx: int, cy: int, r: int = 11, rings: int = 2, ring_step: int = 4,
        colors=None, seed: int = 0):
    """Sun disc with deliberate banded halo rings (recipes §1 sunset: 2-3
    rings, +3-5px each, colour = mix of sun and the sky under it)."""
    col = _merge({"disc": "sun_1", "rim": "sun_2"}, colors)
    pal = c.palette
    for k in range(rings, 0, -1):
        rr = r + k * ring_step
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= rr * rr + rr
        under = np.unique(c.data[mask])
        amt = 0.45 / k                                      # [tuned]
        for u in under:
            if u == 255:
                continue
            c.data[mask & (c.data == u)] = mix_index(pal, int(u), col["disc"], amt)
    c.circle(cx, cy, r, col["rim"], fill=True)
    c.circle(cx, cy, r - 1, col["disc"], fill=True)
    return c


def moon(c, cx: int, cy: int, r: int = 7, colors=None, seed: int = 0, halo: int = 3):
    """Moon: 3-tone disc (lit top-left) + one halo ring of sky +1 step."""
    col = _merge({"light": "cream", "mid": "sun_1", "shade": "haze"}, colors)
    pal = c.palette
    if halo:
        yy, xx = np.mgrid[0:c.h, 0:c.w]
        rr = r + halo
        mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= rr * rr + rr
        for u in np.unique(c.data[mask]):
            if u != 255:
                c.data[mask & (c.data == u)] = pal.shade(int(u), 0.08)
    c.circle(cx, cy, r, col["shade"], fill=True)
    c.circle(cx - 1, cy - 1, r - 1, col["mid"], fill=True)
    c.circle(cx - 2, cy - 2, max(r - 3, 1), col["light"], fill=True)
    # two craters, seeded
    g = rng(seed)
    for _ in range(2):
        a = g.random() * 6.28
        d = g.random() * (r - 3)
        c.px(int(cx + d * np.cos(a)), int(cy + d * np.sin(a)), col["shade"])
    return c
