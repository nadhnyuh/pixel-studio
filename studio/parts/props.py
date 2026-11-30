"""Upright man-made props, drawn side-on and grounded: scooter, bench, chair,
lamp_post. ``ground_y`` is the LOWEST row the prop occupies (wheels/legs/foot
touch it exactly); ``x`` is the left edge (scooter, bench, chair) or the pole
column (lamp_post). Verticals are exactly vertical. Colours via ``colors``.
"""
from __future__ import annotations

import numpy as np

from ..canvas import Canvas
from ._util import colors as _merge

SCOOTER = {"body": "red", "shade": "wood_0", "seat": "ink", "tyre": "ink", "hub": "cream",
           "light": "sun_1"}
FURNITURE = {"wood": "wood_1", "dark": "wood_0", "light": "wood_2"}
LAMP = {"post": "ink", "rim": "night_3", "lamp": "sun_1", "glass": "cream"}


def scooter(c, x: int, ground_y: int, facing: int = 1, colors=None, scale: int = 1):
    """Moped seen from the side: 2 wheels (r3), floorboard, seat, front shield,
    fork, handlebar, headlamp. 22x15 px at scale 1 (``scale`` integer-upscales
    it). ``facing`` = +1 nose right, -1 nose left. ``x`` = left edge."""
    col = _merge(SCOOTER, colors)
    s = Canvas(22, 15, c.palette)
    for cx in (3, 18):                                   # wheels, bottom row 14
        s.circle(cx, 11, 3, col["tyre"], fill=True)
        s.px(cx, 11, col["hub"])
    s.rect(6, 9, 10, 2, col["body"])                     # floorboard
    s.rect(2, 5, 9, 4, col["body"])                      # rear cowl
    s.rect(2, 8, 9, 1, col["shade"])
    s.rect(3, 3, 8, 2, col["seat"])                      # seat
    s.rect(15, 4, 2, 6, col["body"])                     # front shield
    s.px(16, 3, col["body"])
    s.line(17, 2, 18, 10, col["tyre"])                   # fork
    s.rect(15, 1, 4, 1, col["tyre"])                     # handlebar
    s.px(19, 3, col["light"])                            # headlamp
    if scale > 1:
        s = s.upscale(scale)
    c.blit(s, x, ground_y - s.h + 1, flip_x=facing < 0)
    return c


def bench(c, x: int, ground_y: int, w: int = 18, h: int = 9, colors=None):
    """Park bench, front view: slatted seat, back rest, 2 legs. ``h`` total
    height (>= 7), ``w`` >= 8."""
    col = _merge(FURNITURE, colors)
    seat_y = ground_y - (h // 2)
    for lx in (x + 1, x + w - 2):                        # legs (vertical)
        c.rect(lx, seat_y, 1, ground_y - seat_y + 1, col["dark"])
    c.rect(x, seat_y, w, 2, col["wood"])                 # seat
    c.rect(x, seat_y, w, 1, col["light"])
    top = ground_y - h + 1
    c.rect(x, top, w, 1, col["wood"])                    # back rest
    c.rect(x, top + 2, w, 1, col["wood"])
    c.rect(x + 1, top, 1, seat_y - top, col["dark"])     # back posts
    c.rect(x + w - 2, top, 1, seat_y - top, col["dark"])
    return c


def chair(c, x: int, ground_y: int, h: int = 12, w: int = 6, colors=None):
    """Chair, side view: 4-px-deep seat, back rest taller than the seat, 2 legs."""
    col = _merge(FURNITURE, colors)
    seat_y = ground_y - h // 2
    c.rect(x, ground_y - h + 1, 1, h // 2, col["dark"])  # back rest post
    c.rect(x, seat_y, w, 1, col["wood"])                 # seat
    c.rect(x, seat_y, 1, ground_y - seat_y + 1, col["dark"])      # rear leg
    c.rect(x + w - 1, seat_y, 1, ground_y - seat_y + 1, col["dark"])  # front leg
    return c


def lamp_post(c, x: int, ground_y: int, h: int = 32, arm: int = 0, colors=None,
              lit: bool = True):
    """Street lamp: 3-px foot, 1-px perfectly vertical pole (2 px wide when
    ``h`` >= 40), optional horizontal ``arm`` (+/- px), 3x2 lamp head with a
    glass px. Top of the head is ``ground_y - h + 1``. ``lit=False`` uses the
    rim colour for the lamp."""
    col = _merge(LAMP, colors)
    pw = 2 if h >= 40 else 1
    top = ground_y - h + 1
    c.rect(x - 1, ground_y - 1, 2 + pw, 2, col["post"])           # foot
    c.rect(x, top + 2, pw, h - 4, col["post"])                      # pole
    hx = x + arm
    if arm:
        c.rect(min(x, hx), top + 2, abs(arm) + pw, 1, col["post"])
    c.rect(hx - 1, top, 3 + pw - 1, 2, col["post"])                 # head cap
    lamp = col["lamp"] if lit else col["rim"]
    c.rect(hx, top + 1, pw + 1, 1, lamp)
    if lit:
        c.px(hx, top + 1, col["glass"])
    return c


FLOOR = {"board": "skin_1", "shadow": "skin_1"}
COIN = {"rim": "orange", "face": "sun_2", "mark": "sun_1", "wing": "cream", "wing_shade": "sky_3"}
WALLET = {"body": "wood_1", "inside": "wood_0", "fold": "wood_2", "edge": "wood_2",
          "shadow": "skin_1"}


def contact_shadow(c, x: int, y: int, w: int, color="skin_1"):
    """1px dark line under an object so it sits on the floor: ``w`` px wide
    from ``x`` at row ``y`` (the row just below the object's lowest row)."""
    c.rect(x, y, w, 1, color)
    return c


def floor_boards(c, y: int, x0: int = 0, x1: int | None = None, step: int = 11,
                 length: int = 6, rows: int = 2, colors=None):
    """Sparse plank dashes on a floor (rows from ``y`` + 6): a ``length`` dash
    every ``step`` px, staggered by ``x % 3``. Fill the floor colour first."""
    col = _merge(FLOOR, colors)
    x1 = c.w if x1 is None else x1
    for x in range(x0 + 3, x1, step):
        for r in range(rows):
            c.rect(x + 2 * r, y + 6 + (x % 3) + 4 * r, length, 1, col["board"])
    return c


def winged_coin(c, x: int, y: int, r: int = 3, wing_up: bool = True, colors=None):
    """Gold coin (centre ``x, y``, radius ``r``) with two little wings; r>=3
    gets a stamped line. ``wing_up`` is the flap pose (alternate per coin)."""
    col = _merge(COIN, colors)
    c.circle(x, y, r, col["rim"], fill=True)
    o = 1 if r > 2 else 0
    c.circle(x - o, y - o, max(r - 1, 1), col["face"], fill=True)
    if r >= 3:
        c.rect(x - 1, y - 1, 1, 3, col["mark"])
    c.px(x - r + 1, y - r + 1, col["mark"])
    dy = -1 if wing_up else 1
    for s in (-1, 1):
        wx = x + s * (r + 1)
        c.px(wx, y, col["wing"]).px(wx + s, y + dy, col["wing"]).px(wx + 2 * s, y + dy, col["wing"])
        if r >= 3:
            c.px(wx + s, y + 2 * dy, col["wing_shade"])
    return c


def wallet(c, x: int, y: int, colors=None):
    """Open empty bifold wallet lying flat: left edge ``x``, bottom row ``y``
    (22x6 px) with a contact shadow below it."""
    col = _merge(WALLET, colors)
    c.polygon([(x + 2, y - 5), (x + 20, y - 5), (x + 22, y), (x, y)], col["body"])
    c.polygon([(x + 4, y - 4), (x + 10, y - 4), (x + 10, y - 1), (x + 3, y - 1)], col["inside"])
    c.polygon([(x + 12, y - 4), (x + 18, y - 4), (x + 19, y - 1), (x + 12, y - 1)], col["inside"])
    c.rect(x + 11, y - 5, 1, 5, col["fold"])
    c.rect(x + 2, y - 5, 19, 1, col["edge"])
    c.rect(x - 1, y + 1, 24, 1, col["shadow"])
    return c
