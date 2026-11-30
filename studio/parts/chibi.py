"""Chibi character builder (24 or 32 px), with idle / blink / emotion frames.

Recipes §10: head ~1/2 of the figure, eyes in the lower half of the head
(cute), 2x3 eyes with a 1px top-outer highlight at 32px, 1-2px mouth, blush;
3 tones per material; selective outline in the character's own dark colour
(never pure black), no outline under the feet; idle = 1px bob on the second
frame; blink = 1px closed-eye line.

    spec = Chibi(hair_style="bob", accessory="conical_hat")
    frames = chibi_frames(palette, spec)        # dict of Canvas
    frames["idle"][0], frames["blink"], frames["happy"]
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..canvas import Canvas
from ._util import rng

# layout per sprite size: rows are inclusive ranges; x is the left column.
# [tuned] head share: 32px -> 15/28 rows, 24px -> 11/21 rows (~0.52)
LAYOUT = {
    32: dict(head=(7, 4, 18, 15), eyes=((11, 12), (19, 12)), eye=(2, 3), mouth=(15, 16),
             blush=((9, 15), (21, 15)), body=(10, 19, 12, 8), arm_y=(20, 25),
             legs=((12, 27), (17, 27)), leg=(3, 4), hair_bottom=8, side_len=(15, 17, 12)),
    24: dict(head=(5, 3, 14, 11), eyes=((8, 9), (14, 9)), eye=(2, 2), mouth=(11, 12),
             blush=((6, 11), (16, 11)), body=(7, 14, 10, 6), arm_y=(15, 18),
             legs=((9, 20), (13, 20)), leg=(2, 3), hair_bottom=6, side_len=(11, 12, 9)),
}


@dataclass
class Chibi:
    """Character recipe. Ramps are (dark, mid, light) palette colour names."""
    size: int = 32
    skin: tuple = ("skin_1", "skin_2", "cream")
    hair: tuple = ("wood_0", "wood_1", "wood_2")
    outfit: tuple = ("night_3", "sky_1", "sky_2")
    pants: tuple = ("night_1", "night_2", "night_3")
    shoes: str = "wood_0"
    eye: str = "night_1"
    blush: str = "skin_1"
    outline: str = "wood_0"
    hair_style: str = "bob"            # bob | short | bun | long
    accessory: str | None = None       # None | conical_hat | bow | leaf
    seed: int = 0
    extra: dict = field(default_factory=dict)


def _head(c, L, sp):
    x, y, w, h = L["head"]
    c.ellipse(x, y, w, h, sp.skin[1], fill=True)
    # shade: right side + under the hair, light from top-left
    m = c.data.copy()
    sk = c._c(sp.skin[1])
    for yy in range(y, y + h):
        row = np.flatnonzero(m[yy] == sk)
        if len(row):
            c.px(row[-1], yy, sp.skin[0])
    return c


def _hair(c, L, sp, g):
    x, y, w, h = L["head"]
    hb = L["hair_bottom"]
    S = sp.size
    dark, mid, light = sp.hair
    # cap: the head ellipse clipped to the top, grown 1px
    cap = Canvas(c.w, c.h, c.palette)
    cap.ellipse(x - 1, y - 1, w + 2, h + 2, mid, fill=True)
    cap.data[hb + 1:, :] = 255                      # cap ends at row hb (absolute)
    # fringe: ragged lower edge (bangs), pattern by seed
    fr = [2, 1, 0, 1, 2, 2, 1, 0, 0, 1, 2, 1, 0, 1, 2, 2, 1, 0][int(g.integers(0, 3)):]
    for i, xx in enumerate(range(x + 1, x + w - 1)):
        k = fr[i % len(fr)]
        for d in range(1, k + 1):
            cap.px(xx, hb + d, mid)
    # side locks
    side_end = {"bob": L["side_len"][1], "long": L["side_len"][1] + 4,
                "short": L["side_len"][2], "bun": L["side_len"][0]}[sp.hair_style]
    for xx in (x - 1, x, x + w - 1, x + w):
        for yy in range(y + 3, side_end + 1):
            cap.px(xx, yy, mid)
    if sp.hair_style == "long":                      # hair behind the shoulders
        for xx in (x - 1, x, x + 1, x + w - 2, x + w - 1, x + w):
            for yy in range(y + 6, side_end + 3):
                cap.px(xx, yy, mid)
    if sp.hair_style == "short":                     # tufts on top
        for xx, k in ((x + 3, 2), (x + 7, 3), (x + 11, 2)):
            if xx < x + w - 1:
                cap.px(xx, y - 2, mid).px(xx + 1, y - 2, mid)
                if k > 2:
                    cap.px(xx + 1, y - 3, mid)
    if sp.hair_style == "bun":
        r = 3 if S >= 32 else 2
        cap.circle(x + w // 2, y - r + 1, r, mid, fill=True)
    # shading: highlight arc upper-left, shadow on the right
    solid = cap.data != 255
    hl = Canvas(c.w, c.h, c.palette)
    hl.ellipse(x + 1, y, w // 2 + 1, max(3, hb - y + 1), 0, fill=True)
    inner = Canvas(c.w, c.h, c.palette)
    inner.ellipse(x + 2, y + 1, w // 2, max(2, hb - y), 0, fill=True)
    arc = (hl.data == 0) & (inner.data != 0) & solid
    cap.data[arc & (np.arange(c.h)[:, None] <= (y + hb) // 2 + 1)] = cap._c(light)
    for yy in range(c.h):
        cols = np.flatnonzero(solid[yy])
        if len(cols):
            cap.px(cols[-1], yy, dark)
            if len(cols) > 6:
                cap.px(cols[-2], yy, dark) if yy > hb else None
    c.blit(cap, 0, 0)
    return c


def _face(c, L, sp, expr):
    (ex1, ey), (ex2, _) = L["eyes"]
    ew, eh = L["eye"]
    hi = sp.skin[2]
    if expr in ("idle", "talk"):
        for i, ex in enumerate((ex1, ex2)):
            c.rect(ex, ey, ew, eh, sp.eye)
            c.px(ex + (0 if i == 0 else ew - 1), ey, "cream")      # top-outer highlight
    elif expr == "blink":
        for ex in (ex1, ex2):
            c.rect(ex, ey + eh - 1, ew, 1, sp.eye)
    elif expr == "happy":                                          # ^ ^
        for ex in (ex1, ex2):
            c.px(ex - 0, ey + 1, sp.eye).px(ex + ew - 1, ey + 1, sp.eye)
            c.rect(ex, ey, ew, 1, sp.eye) if ew == 2 else None
            c.px(ex - 1, ey + 2, sp.eye).px(ex + ew, ey + 2, sp.eye)
    elif expr == "surprised":
        for ex in (ex1, ex2):
            c.rect(ex, ey - 1, ew, eh + 1, sp.eye)
            c.px(ex, ey - 1, "cream")
    elif expr == "sad":
        for i, ex in enumerate((ex1, ex2)):
            c.rect(ex, ey + 1, ew, eh - 1, sp.eye)
            c.px(ex + (ew - 1 if i == 0 else 0), ey, sp.eye)       # droop inward-up
        c.px(ex1, ey + eh + 1, "sky_3").px(ex1, ey + eh + 2, "sky_2")  # tear
    for bx, by in L["blush"]:
        c.px(bx, by, sp.blush).px(bx + 1, by, sp.blush)
    mx, my = L["mouth"]
    if expr in ("happy", "surprised", "talk"):
        c.rect(mx, my, 2, 2 if expr != "happy" else 1, sp.skin[0] if expr == "happy" else "rose")
    elif expr == "sad":
        c.px(mx, my + 1, sp.skin[0]).px(mx + 1, my, sp.skin[0])
    else:
        c.px(mx, my, sp.skin[0]).px(mx + 1, my, sp.skin[0]) if sp.size >= 32 else c.px(mx, my, sp.skin[0])
    return c


def _body(c, L, sp, arms="down"):
    bx, by, bw, bh = L["body"]
    dark, mid, light = sp.outfit
    for i, yy in enumerate(range(by, by + bh)):
        grow = 1 if i >= bh // 2 else 0                            # A-line
        c.rect(bx - grow, yy, bw + 2 * grow, 1, mid)
        c.px(bx + bw - 1 + grow, yy, dark).px(bx + bw - 2 + grow, yy, dark)
    c.rect(bx + 1, by, bw - 2, 1, light)                           # lit shoulders
    c.rect(bx + bw // 2 - 1, by, 2, 1, sp.skin[1])                  # neck
    ay0, ay1 = L["arm_y"]
    for side, ax in ((0, bx - 2), (1, bx + bw)):
        if arms == "up":                                       # cheering, arms out
            out = -1 if side == 0 else 1
            hx = ax + out * 2
            c.line(ax + (1 if side == 0 else 0), ay0, hx + (1 if side == 0 else 0), ay0 - 3, mid)
            c.line(ax + (0 if side == 0 else 1), ay0, hx + (0 if side == 0 else 1), ay0 - 3, mid)
            c.rect(hx, ay0 - 5, 2, 2, sp.skin[1])
        else:
            c.rect(ax, ay0, 2, ay1 - ay0 - 1, dark if side else mid)
            c.rect(ax, ay1 - 1, 2, 2, sp.skin[1])
    for lx, ly in L["legs"]:
        lw, lh = L["leg"]
        c.rect(lx, ly, lw, lh, sp.pants[1])
        c.px(lx + lw - 1, ly, sp.pants[0])
        c.rect(lx, ly + lh - 1, lw + 1, 1, sp.shoes)
    return c


def _accessory(c, L, sp):
    x, y, w, h = L["head"]
    if sp.accessory == "conical_hat":                              # nón lá
        cx = x + w // 2
        top = y - 4
        for i in range(6 if sp.size >= 32 else 5):
            half = 1 + int(i * 2.1)
            c.rect(cx - half, top + i, 2 * half, 1, "sun_1" if i < 2 else "wood_3")
            c.px(cx + half - 1, top + i, "wood_2")
        c.rect(cx - 13 if sp.size >= 32 else cx - 10, top + (5 if sp.size >= 32 else 4),
               26 if sp.size >= 32 else 20, 1, "wood_2")
    elif sp.accessory == "bow":
        c.rect(x + w - 5, y, 2, 2, "red").rect(x + w - 2, y, 2, 2, "red").px(x + w - 3, y + 1, "rose")
    elif sp.accessory == "leaf":
        c.px(x + w // 2, y - 2, "wood_1").rect(x + w // 2 + 1, y - 3, 2, 1, "grass_3").px(x + w // 2 + 1, y - 2, "grass_2")


def chibi(pal, spec: Chibi | None = None, expr: str = "idle", bob: int = 0,
          arms: str = "down") -> Canvas:
    """One chibi frame on a ``spec.size`` square canvas, feet on the bottom row.

    Args:
        expr: idle | blink | happy | surprised | sad | talk
        bob: 1 = idle "down" pose (head and body 1px lower, legs stay).
        arms: down | up
    """
    sp = spec or Chibi()
    if sp.size not in LAYOUT:
        raise ValueError("chibi size must be 24 or 32")
    L = LAYOUT[sp.size]
    g = rng(sp.seed)
    up = Canvas(sp.size, sp.size, pal)                             # head + body
    _body(up, L, sp, arms)
    _head(up, L, sp)
    _hair(up, L, sp, g)
    _face(up, L, sp, expr)
    _accessory(up, L, sp)
    legs_top = L["legs"][0][1]
    c = Canvas(sp.size, sp.size, pal)
    c.data[legs_top:] = up.data[legs_top:]
    upper = up.data[:legs_top]
    if bob:
        upper = np.vstack([np.full((1, sp.size), 255, np.uint8), upper[:-1]])
        tmp = Canvas(sp.size, sp.size, pal)
        tmp.data[:legs_top] = upper
        tmp.data[legs_top] = np.where(up.data[legs_top - 1] != 255, up.data[legs_top - 1], 255)
        c.blit(tmp, 0, 0)
    else:
        c.data[:legs_top] = upper
    c.outline(sp.outline, selective=True)
    c.data[-1][c.data[-1] == c._c(sp.outline)] = 255              # no outline at ground
    return c


def chibi_frames(pal, spec: Chibi | None = None, emotion: str = "happy") -> dict:
    """Standard frame set: ``idle`` (2 frames: rest, bob), ``blink`` and one
    emotion pose. Suggested timing [recipe]: idle 400 ms/frame, blink 1
    frame of ~120 ms every 2-4 s."""
    sp = spec or Chibi()
    return {
        "idle": [chibi(pal, sp, "idle", 0), chibi(pal, sp, "idle", 1)],
        "blink": chibi(pal, sp, "blink", 0),
        emotion: chibi(pal, sp, emotion, 0, arms="up" if emotion == "happy" else "down"),
    }


def sheet(frames, pal, pad: int = 2, bg=None) -> Canvas:
    """Lay frames out left to right (sprite sheet)."""
    flat = []
    for v in frames:
        flat += v if isinstance(v, list) else [v]
    w = sum(f.w for f in flat) + pad * (len(flat) + 1)
    h = max(f.h for f in flat) + 2 * pad
    out = Canvas(w, h, pal, fill=bg if bg is not None else 255)
    x = pad
    for f in flat:
        out.blit(f, x, pad)
        x += f.w + pad
    return out
