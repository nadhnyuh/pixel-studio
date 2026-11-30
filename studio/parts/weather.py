"""Rain and snow layers that loop seamlessly.

Recipes §9. Every particle travels a whole number of region heights per
``period`` (which must divide the loop), so the last frame flows into the
first. Rain: fixed slope, 2 layers (far = short, dim, slower; near = long,
bright, faster), optional 3-pose splashes. Snow: 1px far flakes and 2x2/plus
near flakes, falling slowly with a +-1px sine sway.
"""
from __future__ import annotations

from ..animate import cycle, saw, wave
from ._util import colors as _merge, rng


def rain(c, rect, t=0.0, seed: int = 0, period: float = 1.0, drops: int = 40,
         slope: int = 3, colors=None, layers: int = 2, only=None,
         splash_y: int | None = None, splashes: int = 6):
    """Rain streaks inside ``rect`` (x, y, w, h).

    Args:
        drops: drops in the near layer (far layer gets 1.5x as many).
        slope: rows per 1px sideways (3 = steep, light wind) [recipe ~2:1-3:1].
        only: draw only over these colours (e.g. keep rain inside a window).
        splash_y: if set, draw 3-pose splashes on this row [recipe].
    """
    col = _merge({"near": "sky_2", "far": "night_3", "splash": "sky_2"}, colors)
    x, y, w, h = rect
    g = rng(seed)
    ok = None if only is None else {c._c(o) for o in only}
    spec = [("far", int(drops * 1.5), 1, 2), ("near", drops, 2, 5)][-layers:]
    for name, n, speed, ln in spec:                    # speed = heights per period
        ci = c._c(col[name])
        for _ in range(n):
            x0, y0 = g.uniform(0, w), g.uniform(0, h + ln)
            ph = (saw(t, period) * speed) % 1.0 if t is not None else 0.0
            yy = (y0 + ph * (h + ln)) % (h + ln) - ln
            for k in range(ln if name == "near" else ln):
                py_ = int(y + yy + k)
                px_ = int(x + (x0 + (yy + k) / slope) % w)
                if y <= py_ < y + h and (ok is None or c.get(px_, py_) in ok):
                    c.px(px_, py_, ci)
    if splash_y is not None:
        for i in range(splashes):
            sx = int(x + g.uniform(2, w - 3))
            pose = cycle(t, period / 2, 4, g.random()) if t is not None else 0
            if pose == 0:
                c.rect(sx, splash_y, 2, 1, col["splash"])
            elif pose == 1:
                c.px(sx - 1, splash_y, col["splash"]).px(sx + 2, splash_y, col["splash"])
            elif pose == 2:
                c.px(sx - 2, splash_y - 1, col["splash"]).px(sx + 3, splash_y - 1, col["splash"])
    return c


def snow(c, rect, t=0.0, seed: int = 0, period: float = 4.0, flakes: int = 50,
         colors=None, only=None):
    """Snowfall in ``rect``: far flakes 1px, falling 1 height per period;
    near flakes plus-shaped, 2 heights per period; both sway +-1px."""
    col = _merge({"near": "cream", "near_shade": "sky_3", "far": "sky_3"}, colors)
    x, y, w, h = rect
    g = rng(seed)
    ok = None if only is None else {c._c(o) for o in only}

    def put(px_, py_, cc):
        if y <= py_ < y + h and x <= px_ < x + w and (ok is None or c.get(px_, py_) in ok):
            c.px(px_, py_, cc)

    for i in range(flakes):
        near = i < flakes // 3
        x0, y0, ph = g.uniform(0, w), g.uniform(0, h), g.random()
        speed = 2 if near else 1
        u = (saw(t, period) * speed) % 1.0 if t is not None else 0.0
        yy = int(y + (y0 + u * h) % h)
        sway = round(wave(t, period / 2, ph)) if t is not None else 0
        xx = int(x + (x0 + sway) % w)
        if near:
            put(xx, yy, col["near"])
            put(xx + 1, yy, col["near"])
            put(xx, yy + 1, col["near_shade"])
            put(xx + 1, yy + 1, col["near_shade"])
        else:
            put(xx, yy, col["far"])
    return c


def moths(c, center, radius: float = 14, n: int = 8, seed: int = 0, t=0.0,
          period: float = 4.0, colors=None, only=None):
    """Moths / insects circling a light at ``center`` (x, y). Each follows a
    Lissajous orbit with integer turns per ``period`` (loops), radius
    0.4-1.0 x ``radius`` (flatter vertically). Drawn as a 2px wing pair
    (bright + dim) that flaps every other frame step. Far from the light
    they use the dim colour, near it the bright one."""
    import math
    col = _merge({"near": "cream", "far": "sky_3", "wing": "sky_2"}, colors)
    ok = None if only is None else {c._c(o) for o in only}
    g = rng(seed)
    cx, cy = center
    for _ in range(n):
        r = radius * (0.4 + 0.6 * g.random())
        kx, ky = int(g.integers(1, 4)), int(g.integers(1, 4))
        px_, py_ = g.random(), g.random()
        u = 0.0 if t is None else t / period
        x = cx + r * math.cos(2 * math.pi * (kx * u + px_))
        y = cy + 0.6 * r * math.sin(2 * math.pi * (ky * u + py_))
        xi, yi = int(round(x)), int(round(y))
        flap = int(round(t * 12)) % 2 if t is not None else 0
        near = math.hypot(x - cx, y - cy) < radius * 0.55
        main = col["near"] if near else col["far"]
        for (qx, qy, cc) in ((xi, yi, main), (xi + (1 if flap else -1), yi - flap, col["wing"])):
            if ok is None or c.get(qx, qy) in ok:
                c.px(qx, qy, cc)
    return c


def fireflies(c, rect, n: int = 10, seed: int = 0, t=0.0, period: float = 4.0,
              colors=None, only=None):
    """Fireflies drifting inside ``rect`` (x, y, w, h): each wanders +-3 px on
    a closed loop and blinks (on ~1/3 of ``period``), with a dim trail px."""
    import math
    col = _merge({"on": "sun_1", "dim": "sun_2"}, colors)
    ok = None if only is None else {c._c(o) for o in only}
    x, y, w, h = rect
    g = rng(seed)
    for _ in range(n):
        bx, by = x + g.random() * w, y + g.random() * h
        ph = g.random()
        u = 0.0 if t is None else t / period
        fx_ = bx + 3 * math.sin(2 * math.pi * (u + ph))
        fy_ = by + 2 * math.sin(4 * math.pi * (u + ph))
        on = ((u + ph) % 1.0) < 0.34
        xi, yi = int(round(fx_)), int(round(fy_))
        if x <= xi < x + w and y <= yi < y + h and (ok is None or c.get(xi, yi) in ok):
            c.px(xi, yi, col["on"] if on else col["dim"])
    return c
