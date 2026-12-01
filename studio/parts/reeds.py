"""Reeds / cattails that sway in the wind and loop."""
from __future__ import annotations

from ..animate import wave
from ._util import colors as _merge, rng

REEDS = {"stalk": "grass_1", "stalk_far": "grass_0", "head": "wood_1", "tip": "wood_2"}


def reeds(c, x0: int, x1: int, base_y: int, seed: int = 0, density: float = 0.35,
          h=(10, 22), lean: int = 2, t=None, period: float = 3.0, heads: float = 0.3,
          colors=None, only=None):
    """Clump of reeds between ``x0`` and ``x1``; stalks grow from ``base_y``
    upward, height drawn from ``h``. Tips lean up to ``lean`` px following a
    wind wave (phase varies along x, so gusts travel). ``heads``: share of
    stalks with a 1x3 cattail head. ``only``: draw only over these colours."""
    col = _merge(REEDS, colors)
    g = rng(seed)
    ok = None if only is None else {c._c(o) for o in only}
    n = max(1, int((x1 - x0 + 1) * density))
    xs = g.integers(x0, x1 + 1, n)
    hs = g.integers(h[0], h[1] + 1, n)
    base_lean = g.integers(-1, 2, n)
    far = g.random(n) < 0.4
    has_head = g.random(n) < heads
    order = sorted(range(n), key=lambda i: not far[i])    # far first
    for i in order:
        x, ht = int(xs[i]), int(hs[i])
        w_ = 0 if t is None else wave(t, period, (x - x0) / max(x1 - x0 + 1, 1))
        dx = int(round(base_lean[i] + lean * 0.6 * w_ * ht / max(h[1], 1)))
        sc = col["stalk_far"] if far[i] else col["stalk"]
        pts = [(x + int(round(dx * (k / ht) ** 2)), base_y - k) for k in range(ht)]
        for px_, py_ in pts:
            if ok is None or c.get(px_, py_) in ok:
                c.px(px_, py_, sc)
        if has_head[i] and not far[i]:
            tx, ty = pts[-1]
            for k in range(3):
                if ok is None or c.get(tx, ty - k) in ok:
                    c.px(tx, ty - k, col["head"] if k < 2 else col["tip"])
    return c
