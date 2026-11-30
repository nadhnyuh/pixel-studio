"""A small countryside house (front view) with optional lit windows, plus
chimney smoke.

Recipes §6: one projection (front) for the whole scene; roof 3 tones +
highlight rim on the ridge, tile rows every 3px with staggered breaks, eave
casts a 1-2px shadow on the wall; walls 2-3 tones with a darker foot (AO).
Lit windows: 2-tone glass (top brighter), dark wood frame, 1px cross bar,
a 1px mixed-colour halo and a light spill on the ground ~1.5-2x the window
height long. No outline where the house touches the ground.
"""
from __future__ import annotations

import numpy as np

from ..animate import saw
from ._util import colors as _merge, mix_index, rng, tint_lut

DEFAULTS = {
    "wall": "haze", "wall_shade": "skin_1", "wall_foot": "skin_0",
    "roof_light": "orange", "roof": "red", "roof_shade": "rose", "roof_edge": "wood_0",
    "frame": "wood_0", "door": "wood_1", "door_light": "wood_2",
    "glass_day": "sky_2", "glass_day_light": "sky_3",
    "glass_lit": "sun_1", "glass_lit_low": "sun_2", "spill": "sun_2",
    "smoke": "cream", "smoke_shade": "sky_3", "chimney": "wood_1",
}


def _window(c, x, y, w, h, col, lit):
    c.rect(x - 1, y - 1, w + 2, h + 2, col["frame"])
    if lit:
        c.rect(x, y, w, h, col["glass_lit_low"])
        c.rect(x, y, w, (h + 1) // 2, col["glass_lit"])
    else:
        c.rect(x, y, w, h, col["glass_day"])
        c.line(x, y + h - 2, x + 1, y + h - 3, col["glass_day_light"])  # glint
        c.px(x, y, col["glass_day_light"])
    c.rect(x + w // 2, y, 1, h, col["frame"])
    c.rect(x, y + h // 2, w, 1, col["frame"])


def house(c, x: int, ground_y: int, w: int = 44, seed: int = 0, lit: bool = False,
          t=None, smoke_period: float = 2.0, colors=None, chimney: bool = True,
          spill: bool = True):
    """Draw a house whose wall spans ``x .. x+w-1`` and stands on ``ground_y``.

    Returns a dict with the window rects (for extra glow) and the chimney top.
    """
    col = _merge(DEFAULTS, colors)
    g = rng(seed)
    wall_h = max(10, int(w * 0.40))                     # [tuned] proportions
    roof_h = max(8, int(w * 0.34))
    over = max(2, w // 14)                              # eave overhang
    wy = ground_y - wall_h + 1                          # wall top
    # walls: base, right third in shade, darker foot row (AO)
    c.rect(x, wy, w, wall_h, col["wall"])
    c.rect(x + w - max(2, w // 8), wy, max(2, w // 8), wall_h, col["wall_shade"])
    c.rect(x, ground_y, w, 1, col["wall_foot"])
    # eave shadow on the wall (2px), ragged by 1px
    c.rect(x, wy, w, 2, col["wall_shade"])
    # roof: trapezoid (hip roof seen from the front)
    rx0, rx1 = x - over, x + w - 1 + over
    ry0, ry1 = wy - roof_h, wy
    inset = int(roof_h * 0.9)
    pts = [(rx0, ry1 + 0.5), (rx0 + inset, ry0), (rx1 - inset + 1, ry0), (rx1 + 1, ry1 + 0.5)]
    c.polygon(pts, col["roof"])
    # light from the left: left hip lit, right hip shaded
    c.polygon([(rx0, ry1 + 0.5), (rx0 + inset, ry0), (rx0 + inset + 1, ry0), (rx0 + 3, ry1 + 0.5)], col["roof_light"])
    c.polygon([(rx1 + 1, ry1 + 0.5), (rx1 - inset + 1, ry0), (rx1 - inset, ry0), (rx1 - 3, ry1 + 0.5)], col["roof_shade"])
    # tile rows every 3px with staggered breaks [recipe]
    for yy in range(ry0 + 3, ry1 - 1, 3):
        xa = rx0 + int((ry1 - yy) * inset / roof_h) + 2
        xb = rx1 - int((ry1 - yy) * inset / roof_h) - 2
        xx = xa + int(g.integers(0, 4))
        while xx < xb:
            run = int(g.integers(4, 9))
            c.rect(xx, yy, min(run, xb - xx), 1, col["roof_shade"])
            xx += run + int(g.integers(2, 4))
    c.rect(rx0 + inset, ry0, rx1 - rx0 - 2 * inset + 2, 1, col["roof_light"])  # ridge rim
    c.rect(rx0, ry1, rx1 - rx0 + 1, 1, col["roof_edge"])                       # eave edge
    # chimney (behind the ridge, drawn after so it sits on the roof)
    chim = None
    if chimney:
        cxm = x + int(w * 0.72)
        c.rect(cxm, ry0 - 4, 4, 6, col["chimney"])
        c.rect(cxm + 3, ry0 - 4, 1, 6, col["frame"])
        c.rect(cxm - 1, ry0 - 5, 6, 1, col["frame"])
        chim = (cxm + 1, ry0 - 6)
        if t is not None:
            smoke(c, chim[0], chim[1], t, smoke_period, colors=col)
    # door + windows
    dw, dh = max(5, w // 7), max(8, int(wall_h * 0.62))
    dx = x + w // 2 - dw // 2
    c.rect(dx - 1, ground_y - dh, dw + 2, dh + 1, col["frame"])
    c.rect(dx, ground_y - dh + 1, dw, dh, col["door"])
    c.rect(dx, ground_y - dh + 1, 1, dh, col["door_light"])
    c.px(dx + dw - 2, ground_y - dh // 2, col["glass_lit"] if lit else col["door_light"])  # knob
    ww, wh = max(5, w // 6), max(5, int(wall_h * 0.4))
    wins = []
    wyy = wy + max(3, int(wall_h * 0.28))
    for wx in (x + max(3, w // 8), x + w - max(3, w // 8) - ww):
        _window(c, wx, wyy, ww, wh, col, lit)
        wins.append((wx, wyy, ww, wh))
    c.rect(dx - 2, ground_y + 1, dw + 4, 1, col["wall_foot"])                 # step
    if lit:
        pal = c.palette
        # 1px halo: mix of light and the wall
        halo = mix_index(pal, col["wall"], col["glass_lit"], 0.5)
        for wx, wy_, ww_, wh_ in wins:
            for xx in range(wx - 2, wx + ww_ + 2):
                for yy in (wy_ - 2, wy_ + wh_ + 1):
                    if c.get(xx, yy) in (c._c(col["wall"]), c._c(col["wall_shade"])):
                        c.px(xx, yy, halo)
            for yy in range(wy_ - 1, wy_ + wh_ + 1):
                for xx in (wx - 2, wx + ww_ + 1):
                    if c.get(xx, yy) in (c._c(col["wall"]), c._c(col["wall_shade"])):
                        c.px(xx, yy, halo)
        if spill:
            # one step lighter in each surface's own ramp (recipe: 1 step only)
            lut = np.arange(256, dtype=np.uint8)
            for i in range(len(pal)):
                lut[i] = pal.shade(i, 0.10)
            for wx, wy_, ww_, wh_ in wins + [(dx, ground_y - dh, dw, dh)]:
                ln = int(wh_ * 1.6)                     # [recipe 1.5-2x]
                for k in range(1, ln):
                    yy = ground_y + k
                    spread = k // 3
                    for xx in range(wx - spread, wx + ww_ + spread):
                        if 0 <= xx < c.w and 0 <= yy < c.h and (k + xx) % (1 if k < ln * 0.6 else 2) == 0:
                            c.data[yy, xx] = lut[c.data[yy, xx]]
    return {"windows": wins, "door": (dx, ground_y - dh + 1, dw, dh), "chimney": chim,
            "roof_top": ry0}


def smoke(c, x: int, y: int, t, period: float = 2.0, puffs: int = 4, colors=None):
    """Chimney smoke: ``puffs`` round clusters shrinking and drifting up-right,
    2 tones, one full cycle per ``period`` [recipe: 3-5 clusters, 6-8 frames]."""
    col = _merge({"smoke": "cream", "smoke_shade": "sky_3"}, colors)
    for i in range(puffs):
        u = saw(t, period, i / puffs)
        r = 3 - u * 2.4
        px_ = x + int(u * 10)
        py_ = y - int(u * 18)
        rr = max(int(round(r)), 1)
        c.ellipse(px_ - rr, py_ - rr + 1, 2 * rr + 1, 2 * rr, col["smoke_shade"], fill=True)
        if rr > 1:
            c.ellipse(px_ - rr, py_ - rr, 2 * rr, 2 * rr - 1, col["smoke"], fill=True)
    return c
