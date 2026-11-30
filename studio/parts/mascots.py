"""Three original mascot candidates (32x32), each with idle frames + 1 emotion.

* ``bao``  - a steamed-bun spirit (bánh bao): soft dome, pleated top knot,
  a curl of steam that rises from its head.
* ``nha``  - a snail whose shell is a tiny house ("nhà" = home) with a lit
  window and a chimney.
* ``dom``  - a firefly spirit ("đom đóm"): round indigo body, big eyes,
  glowing lantern tail.

All three are original designs of this repository (CC0 like the house
palette). Light from the top-left; selective outlines in each mascot's own
dark colour; no outline where it touches the ground. Every function returns
a 32x32 Canvas; ``frames(pal, name)`` returns ``{"idle": [...], "emotion": c}``.
"""
from __future__ import annotations

import numpy as np

from ..canvas import Canvas
from ._util import shift_mask

S = 32


def _shade_dome(c, base, light, shade, deep=None, lx=-1, ly=-1, k_lit=0.22, k_sh=0.25):
    """Shade every opaque pixel of ``base`` on ``c`` with crescents (no pillow)."""
    m = c.data == c._c(base)
    h = max(1, int(np.ptp(np.nonzero(m)[0]) + 1)) if m.any() else 1
    sl, ss = max(1, int(h * k_lit)), max(1, int(h * k_sh))
    lit = m & ~shift_mask(m, -lx * sl, -ly * sl)
    sh = m & ~shift_mask(m, lx * ss, ly * ss)
    c.data[sh] = c._c(shade)
    c.data[lit] = c._c(light)
    if deep is not None:
        dd = m & ~shift_mask(m, 0, -2)
        c.data[dd & ~lit] = c._c(deep)


# --------------------------------------------------------------------------
# Bao - steamed-bun spirit
# --------------------------------------------------------------------------
def bao(pal, squash: int = 0, expr: str = "idle", steam: int = 0) -> Canvas:
    """``squash``: -1 stretch, 0 rest, 1 squash. ``steam``: 0..3 wisp pose.
    expr: idle | blink | teary | happy."""
    c = Canvas(S, S, pal)
    w, h = 24 + 2 * squash, 19 - 2 * squash
    x0, y1 = (S - w) // 2, 30                                  # bottom row 30, feet at 31
    c.ellipse(x0, y1 - h + 1, w, h + 4, "cream", fill=True)    # dome, extra height then cut
    c.data[y1 + 1:] = 255
    c.rect(x0 + 3, y1, w - 6, 1, "cream")                      # flat seat
    _shade_dome(c, "cream", "cream", "haze", k_lit=0.0, k_sh=0.22)
    # bottom rim shadow (sits on the plate) [deep tone]
    m = c.data != 255
    rim = m & ~shift_mask(m, 0, -2)
    c.data[rim] = c._c("skin_1")
    top = y1 - h + 1
    cx = S // 2
    # pleat knot on top + 4 pleat lines curving down
    c.rect(cx - 2, top - 2, 4, 3, "cream")
    c.px(cx - 1, top - 3, "cream").px(cx, top - 3, "cream")
    c.px(cx + 1, top - 1, "haze").px(cx + 1, top - 2, "haze")
    for dx, pts in ((-1, ((-3, 1), (-5, 2), (-6, 3))), (1, ((3, 1), (5, 2), (6, 3))),
                    (-1, ((-1, 2), (-2, 3))), (1, ((1, 2), (2, 3)))):
        for px_, py_ in pts:
            c.px(cx + px_, top + py_, "skin_2")
    # face (in the lower half of the dome = cute) [recipe]
    ey = y1 - int(h * 0.42)
    ex1, ex2 = cx - 5, cx + 3
    if expr in ("idle", "happy"):
        if expr == "idle":
            for i, ex in enumerate((ex1, ex2)):
                c.rect(ex, ey, 2, 3, "night_1")
                c.px(ex + (0 if i == 0 else 1), ey, "cream")
        else:                                                  # ^ ^
            for ex in (ex1, ex2):
                c.px(ex, ey + 1, "night_1").px(ex + 1, ey, "night_1").px(ex + 2, ey + 1, "night_1")
    elif expr == "blink":
        for ex in (ex1, ex2):
            c.rect(ex, ey + 2, 2, 1, "night_1")
    elif expr == "teary":                                      # wobbly big eyes + streams
        for i, ex in enumerate((ex1 - 1, ex2)):
            c.rect(ex, ey - 1, 3, 4, "night_1")
            c.px(ex + (0 if i == 0 else 2), ey - 1, "cream").px(ex + 1, ey + 2, "sky_3")
            c.rect(ex + 1, ey + 3, 1, 4, "sky_2").px(ex + 1, ey + 7, "sky_3")
    # blush + mouth
    c.rect(ex1 - 3, ey + 3, 2, 1, "orange").rect(ex2 + 3, ey + 3, 2, 1, "orange")
    if expr == "teary":
        c.px(cx - 1, ey + 4, "skin_0").px(cx, ey + 3, "skin_0").px(cx + 1, ey + 4, "skin_0")  # wobbly
    elif expr == "happy":
        c.rect(cx - 1, ey + 3, 2, 2, "rose")
    else:
        c.px(cx - 1, ey + 3, "skin_0").px(cx, ey + 3, "skin_0")
    # little feet
    c.rect(cx - 6, y1 + 1, 3, 1, "haze").rect(cx + 3, y1 + 1, 3, 1, "haze")
    c.outline("skin_0", selective=True)
    # no outline under the feet (ground contact)
    c.data[S - 1][c.data[S - 1] == c._c("skin_0")] = 255
    # steam wisp: an S-curve rising, 4 poses (drawn after outline: it's FX)
    wisps = [((0, 0), (1, -1), (1, -2), (0, -3)), ((1, 0), (1, -1), (0, -2), (0, -3)),
             ((1, -1), (0, -2), (0, -3), (1, -4)), ((0, -1), (0, -2), (1, -3), (1, -4))]
    for i, (dx, dy) in enumerate(wisps[steam % 4]):
        c.px(cx + 3 + dx, top - 4 + dy, "cream" if i < 2 else "sky_3")
    return c


# --------------------------------------------------------------------------
# Nha - snail with a house for a shell
# --------------------------------------------------------------------------
def nha(pal, stretch: int = 0, expr: str = "idle", smoke: int = 0, stalk: int = 0) -> Canvas:
    """``stretch``: 0/1 (body 1px longer), ``smoke`` 0..3, ``stalk`` -1/0/1 sway.
    expr: idle | blink | shy."""
    c = Canvas(S, S, pal)
    # soft body (foot) along the ground, head rising on the right
    foot_y = 27
    c.rect(3, foot_y, 24 + stretch, 4, "skin_2")
    c.ellipse(2, foot_y, 6, 4, "skin_2", fill=True)            # tail end rounded
    hx = 20 + stretch
    head = expr != "shy"
    if head:
        c.ellipse(hx, 18, 10, 13, "skin_2", fill=True)            # round head
        c.data[31:, :] = 255
    c.rect(4, 30, 24 + stretch, 1, "skin_1")                   # underside shade
    _shade_dome(c, "skin_2", "cream", "skin_1", k_lit=0.07, k_sh=0.12)
    # house shell: walls + gable roof + chimney + lit round window + door
    wx, wy, ww, wh = 4, 16, 15, 12
    c.rect(wx, wy, ww, wh, "haze")
    c.rect(wx + ww - 3, wy, 3, wh, "skin_1")                    # shaded side
    c.rect(wx, wy, ww, 1, "skin_1")                            # eave shadow
    for i in range(8):                                         # gable roof
        half = 9 - i
        c.rect(wx + ww // 2 - half, wy - 1 - i, 2 * half + 1, 1, "red")
        c.px(wx + ww // 2 - half, wy - 1 - i, "orange")       # lit left edge
        c.px(wx + ww // 2 + half, wy - 1 - i, "rose")
    c.rect(wx - 2, wy - 1, ww + 4, 1, "rose")                  # eave line
    c.rect(wx + ww // 2 - 3, wy - 6, 1, 1, "orange")
    c.rect(wx + 11, wy - 9, 3, 4, "wood_1").rect(wx + 13, wy - 9, 1, 4, "wood_0")  # chimney

    # round lit window
    c.circle(wx + 5, wy + 5, 2, "wood_0", fill=True)
    c.circle(wx + 5, wy + 5, 1, "sun_1", fill=True)
    c.px(wx + 5, wy + 6, "sun_2").px(wx + 6, wy + 6, "sun_2")
    # tiny door
    c.rect(wx + 9, wy + 6, 3, 6, "wood_1").px(wx + 11, wy + 9, "sun_2")
    if head:
        # eye stalks (thin, leaning out) with the eyes on the tips, like a real snail
        for i, sx in enumerate((hx + 3, hx + 7)):
            tip = sx + (-2 if i == 0 else 2) + stalk
            c.line(sx, 18, tip, 11, "skin_1")
            c.rect(tip - 1, 8, 3, 3, "cream")
            if expr == "idle":
                px_ = tip if i == 0 else tip - 1                  # pupils look inward
                c.rect(px_, 9, 2, 2, "night_1")
                c.px(px_ + (1 if i == 0 else 0), 9, "cream")
            else:
                c.rect(tip - 1, 10, 3, 1, "night_1")
        # face: smile + blush
        ey = 22
        c.rect(hx + 1, ey, 2, 1, "orange").rect(hx + 8, ey, 2, 1, "orange")
        c.px(hx + 4, ey + 1, "wood_1").px(hx + 5, ey + 2, "wood_1").px(hx + 6, ey + 1, "wood_1")
    else:
        # shy: hid in the house, two eyes peeking out of the door + sweat drop
        c.rect(wx + 9, wy + 6, 3, 6, "wood_0")
        c.px(wx + 9, wy + 8, "cream").px(wx + 11, wy + 8, "cream")
        c.px(wx + 16, wy - 3, "sky_3").rect(wx + 16, wy - 2, 1, 2, "sky_2")
    c.outline("wood_0", selective=True)
    c.data[S - 1][c.data[S - 1] == c._c("wood_0")] = 255
    # chimney smoke: 2 round puffs rising, 4 poses (FX, after outline)
    for k in range(2):
        u = ((smoke + 2 * k) % 4) / 4
        px_, py_ = wx + 12 + int(u * 3), wy - 11 - int(u * 6)
        c.rect(px_, py_, 2, 2, "cream" if u < 0.5 else "haze")
    return c


# --------------------------------------------------------------------------
# Dom - firefly spirit
# --------------------------------------------------------------------------
def dom(pal, bob: int = 0, wing: int = 0, glow: int = 0, expr: str = "idle") -> Canvas:
    """``bob`` 0/1 (hover), ``wing`` 0/1 (up/down), ``glow`` 0/1 (lantern
    pulse). expr: idle | blink | flustered."""
    c = Canvas(S, S, pal)
    oy = bob
    # glow halo first (FX ring around the lantern tail)
    # lantern tail: round, below the body
    c.circle(16, 23 + oy, 4, "sun_2", fill=True)
    c.circle(15, 22 + oy, 2, "sun_1", fill=True)
    c.px(14, 21 + oy, "cream")
    # wings behind body
    wy = 9 + oy - (2 if wing else 0)
    for sgn in (-1, 1):
        x = 16 + sgn * 9 - (3 if sgn < 0 else 0)
        c.ellipse(x, wy, 5, 7 if not wing else 6, "sky_3", fill=True)
        c.px(x + 1, wy + 1, "cream")
    # body: round indigo
    c.ellipse(7, 6 + oy, 18, 15, "sky_1", fill=True)
    _shade_dome(c, "sky_1", "sky_2", "night_3", k_lit=0.14, k_sh=0.2)
    # antennae with tiny glowing tips
    c.line(12, 6 + oy, 10, 2 + oy, "night_2").line(20, 6 + oy, 22, 2 + oy, "night_2")
    c.px(10, 1 + oy, "sun_1").px(22, 1 + oy, "sun_1")
    # big cream eyes with dark pupils, lower half of the head
    ey = 12 + oy
    if expr == "blink":
        c.rect(11, ey + 3, 3, 1, "night_1").rect(18, ey + 3, 3, 1, "night_1")
    elif expr == "flustered":                                   # > <
        for ex, d in ((10, 1), (18, -1)):
            c.line(ex + (0 if d > 0 else 3), ey + 1, ex + (2 if d > 0 else 1), ey + 2, "night_1")
            c.line(ex + (2 if d > 0 else 1), ey + 2, ex + (0 if d > 0 else 3), ey + 3, "night_1")
        c.rect(8, ey + 4, 3, 1, "red").rect(21, ey + 4, 3, 1, "red")
        c.rect(15, ey + 5, 2, 1, "rose")
    else:
        for i, ex in enumerate((11, 18)):
            c.rect(ex, ey, 3, 4, "night_1")
            c.px(ex + (0 if i == 0 else 2), ey, "cream").px(ex + 1, ey + 3, "night_3")
        c.rect(8, ey + 4, 2, 1, "orange").rect(22, ey + 4, 2, 1, "orange")
        c.px(15, ey + 4, "night_2").px(16, ey + 4, "night_2")
    c.outline("night_1", selective=True)
    # lantern sparkles (FX): 4 diagonal glints, bigger when glowing / flustered
    n = 2 if expr == "flustered" else glow
    for dx, dy in ((-6, -3), (6, -3), (-6, 4), (6, 4)):
        x, y = 16 + dx, 23 + oy + dy
        c.px(x, y, "sun_1")
        if n:
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1))[: 2 * n]:
                c.px(x + ax, y + ay, "sun_2")
    return c


def frames(pal, name: str) -> dict:
    """Standard set: ``idle`` (4 frames, ~250 ms each; frame 3 blinks) and
    ``emotion`` (one pose)."""
    if name == "bao":
        idle = [bao(pal, 0, "idle", 0), bao(pal, 1, "idle", 1), bao(pal, 0, "idle", 2),
                bao(pal, 0, "blink", 3)]
        return {"idle": idle, "emotion": bao(pal, 1, "teary", 1), "emotion_name": "teary",
                "extra": {"happy": bao(pal, -1, "happy", 2)}}
    if name == "nha":
        idle = [nha(pal, 0, "idle", 0, 0), nha(pal, 1, "idle", 1, 1), nha(pal, 0, "idle", 2, 0),
                nha(pal, 1, "blink", 3, -1)]
        return {"idle": idle, "emotion": nha(pal, 0, "shy", 0), "emotion_name": "shy"}
    if name == "dom":
        idle = [dom(pal, 0, 0, 0), dom(pal, 1, 1, 1), dom(pal, 0, 0, 1), dom(pal, 1, 1, 0, "blink")]
        return {"idle": idle, "emotion": dom(pal, 0, 1, 1, "flustered"), "emotion_name": "flustered"}
    raise KeyError(name)


NAMES = ("bao", "nha", "dom")
