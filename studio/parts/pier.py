"""Pier / dock and small boats (side view, palette-indexed, deterministic).

``pier`` is a flat deck with plank joints, a 1px lit top edge and perfectly
vertical posts every ``post_gap`` px (a wavering post reads as a mistake).
``rowboat`` / ``sailboat`` sit on a waterline row and may bob with ``t``.
"""
from __future__ import annotations

from ..animate import tri
from ._util import colors as _merge, rng

PIER = {"top": "wood_2", "plank": "wood_1", "joint": "wood_0", "post": "wood_0",
        "rim": "wood_3"}
BOAT = {"hull": "wood_1", "inner": "wood_0", "rim": "wood_2", "mast": "wood_0",
        "sail": "cream", "sail_shade": "sky_3"}


def pier(c, x0: int, x1: int, y: int, post_gap: int = 12, depth: int = 10,
         deck: int = 3, seed: int = 0, colors=None):
    """Pier deck from ``x0`` to ``x1`` (inclusive). ``y`` = top row of the deck;
    deck is ``deck`` rows thick, posts hang ``depth`` rows below it. Plank
    joints are seeded (2-4 px apart jitter). Returns ``c``; call
    :func:`post_xs` with the same args to align lamps with the posts."""
    col = _merge(PIER, colors)
    g = rng(seed)
    w = x1 - x0 + 1
    c.rect(x0, y, w, deck, col["plank"])
    c.rect(x0, y, w, 1, col["top"])
    c.rect(x0, y + deck - 1, w, 1, col["joint"])
    x = x0 + int(g.integers(3, 7))
    while x < x1:
        c.rect(x, y + 1, 1, deck - 1, col["joint"])
        x += int(g.integers(4, 8))
    for px_ in post_xs(x0, x1, post_gap):
        c.rect(px_, y + deck, 2, depth, col["post"])
        c.rect(px_, y + deck, 1, depth, col["rim"])
    return c


def post_xs(x0: int, x1: int, post_gap: int = 12) -> list:
    """x of each pier post: both ends plus every ``post_gap`` between."""
    xs = list(range(x0 + 1, x1 - 1, max(post_gap, 2)))
    if (x1 - 1) not in xs:
        xs.append(x1 - 1)
    return xs


def _bob(t, period, amp):
    return 0 if t is None else int(round(amp * tri(t, period)))


def rowboat(c, cx: int, water_y: int, w: int = 22, facing: int = 1, t=None,
            period: float = 2.0, bob: int = 1, colors=None):
    """Rowboat: curved hull (3 rows) with raised bow/stern, inner rim line.
    ``water_y`` = row of the waterline (hull bottom sits there). ``facing`` +1
    = bow right. Bobs +-``bob`` px with ``t`` (``period`` must divide the loop)."""
    col = _merge(BOAT, colors)
    y = water_y + _bob(t, period, bob)
    x0 = cx - w // 2
    c.rect(x0 + 3, y - 2, w - 6, 3, col["hull"])
    c.rect(x0 + 1, y - 3, w - 2, 1, col["hull"])
    c.rect(x0, y - 4, w, 1, col["rim"])                   # gunwale
    bow = x0 + w - 1 if facing > 0 else x0
    c.px(bow, y - 5, col["rim"])
    c.px(bow - facing, y - 4, col["rim"])
    c.rect(x0 + 2, y - 4 + 1, w - 4, 1, col["inner"])
    c.rect(x0 + 3, y, w - 6, 1, col["inner"])             # keel shadow
    return c


def sailboat(c, cx: int, water_y: int, w: int = 24, mast_h: int = 22,
             facing: int = 1, t=None, period: float = 2.0, bob: int = 1, colors=None):
    """Small sailboat: low hull, vertical mast, triangular sail leaning away
    from the bow with a shaded half."""
    col = _merge(BOAT, colors)
    rowboat(c, cx, water_y, w, facing, t, period, bob, colors)
    y = water_y + _bob(t, period, bob)
    c.rect(cx, y - 4 - mast_h, 1, mast_h, col["mast"])    # exactly vertical
    top = y - 4 - mast_h + 1
    base = y - 6
    reach = w // 2 - 2
    sx = -facing
    c.polygon([(cx, top), (cx, base), (cx + sx * reach, base)], col["sail"])
    c.polygon([(cx, top + (base - top) // 2), (cx, base), (cx + sx * (reach // 2), base)],
              col["sail_shade"])
    return c
