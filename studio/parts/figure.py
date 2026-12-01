"""A person that reads as a person at 20-40 px: ``person(c, x, ground_y, h, ...)``.

Built from rounded spans, not boxes: head ~1/7 of the height with a narrower
chin, rounded shoulders, a coat that flares at the hem, arms that hang apart
from the torso, legs with boots. Every body part is shaded in 3 tones from
``light_dir`` (lit band, mid, shadow band) and gets a 1px warm rim on the lit
silhouette edge; a cast shadow (tinted ground, so snow texture stays) falls
away from the light plus a 1px contact line under the boots.

Poses: ``stand`` | ``walk`` | ``sit`` (hips ``seat_h`` above the feet, legs
forward) | ``fish`` (rod held forward; seated when ``seat_h`` is given).
Tools: ``rod`` (default for ``fish``), ``umbrella``, ``None``.

``h`` is the standing height *including hat* (a seated figure is shorter);
``x`` is the centre column, ``ground_y`` the row of the soles. The optional
``out`` dict receives ``rect`` (x, y, w, h of everything drawn on the figure
itself, tool included, fishing line and shadow excluded).
"""
from __future__ import annotations

import numpy as np

from ..canvas import TRANSPARENT, Canvas
from ._util import apply_lut, colors as _merge, tint_lut
from .props import contact_shadow

POSES = ("stand", "walk", "sit", "fish")

# [tuned] night-snow figure; ramps are (shadow, mid, lit)
FIGURE = {
    "coat": ("night_2", "night_3", "sky_1"), "pants": ("night_1", "night_2", "night_3"),
    "skin": ("skin_0", "skin_1", "skin_2"), "hair": "wood_0", "hat": ("night_1", "night_2", "night_3"),
    "scarf": None, "boot": "ink", "rim": "sun_2", "shadow": "night_2", "shadow_core": "night_1",
    "rod": "wood_2", "line": "haze", "canopy": ("night_1", "night_2", "night_3"), "shaft": "ink",
}


def _side(light_dir) -> int:
    """+1 = the light is on the right of the figure, -1 = on the left."""
    if isinstance(light_dir, str):
        return -1 if light_dir.lower().startswith("l") else 1
    if isinstance(light_dir, (tuple, list)):
        light_dir = light_dir[0]
    return -1 if float(light_dir) < 0 else 1


def _span(sp, y, xa, xb, ramp, s):
    """One row of a shaded blob (inclusive world columns): lit band on the lit
    side (``s``), shadow band on the far third, mid between."""
    if xb < xa:
        return
    dark, mid, lit = ramp
    n = xb - xa + 1
    for x in range(xa, xb + 1):
        k = (x - xa) if s < 0 else (xb - x)               # 0 = lit edge
        if n >= 5:
            col = lit if k <= 1 else dark if k >= n - max(1, n // 3) else mid
        elif n >= 3:
            col = lit if k == 0 else dark if k == n - 1 else mid
        else:
            col = lit if k == 0 else dark
        sp.px(x, y, col)


def _thick_line(sp, x0, y0, x1, y1, w, col):
    for o in range(w):
        sp.line(x0 + o, y0, x1 + o, y1, col)


def _shift(m, dx):
    out = np.zeros_like(m)
    if dx > 0:
        out[:, dx:] = m[:, :-dx]
    elif dx < 0:
        out[:, :dx] = m[:, -dx:]
    else:
        out = m.copy()
    return out


def person(c, x: int, ground_y: int, h: int = 28, pose: str = "stand", facing: int = 1,
           light_dir=1, colors=None, coat: bool = True, hat: str | None = "beanie",
           tool: str | None = None, seed: int = 0, seat_h: int | None = None,
           shadow: bool = True, shadow_len: float = 1.0, line_to: int | None = None,
           out: dict | None = None):
    """Draw a person standing/walking/sitting/fishing. See the module docstring.

    Args:
        h: standing height incl. hat, 14-80 px (head = round(h/7)).
        facing: +1 looks/walks right, -1 left.
        light_dir: side the light comes from: +1/'right' (lamp on the right,
            rim on the right edge, shadow falls left), -1/'left', or a ``(dx, dy)``.
        colors: overrides of :data:`FIGURE` (ramps are (shadow, mid, lit);
            ``scarf`` is one colour name, default none = no accent).
        coat: long padded coat (wider torso, flared hem hides the hips).
        hat: ``'beanie'`` | ``'cap'`` | ``'hood'`` | ``None`` (hair).
        tool: ``'rod'`` | ``'umbrella'`` | ``None`` (``fish`` implies ``'rod'``).
        seat_h: ``sit``/``fish`` only: seat height above ``ground_y``
            (default 25% of ``h``); ``fish`` + ``seat_h`` = seated angler.
        shadow / shadow_len: cast shadow on/off, length factor (1 = ~0.9 h).
        line_to: fishing line goes down to this row (default ``ground_y + h//3``;
            pass ``ground_y`` for no line below the soles).
        seed: reserved (the drawing is fully deterministic).
        out: dict that receives ``rect`` (x, y, w, h).
    Returns ``c``.
    """
    if pose not in POSES:
        raise ValueError(f"pose must be one of {POSES}, not {pose!r}")
    if not 14 <= h <= 80:
        raise ValueError("h must be 14..80 px")
    if tool not in (None, "rod", "umbrella"):
        raise ValueError("tool must be None, 'rod' or 'umbrella'")
    if hat not in (None, "beanie", "cap", "hood"):
        raise ValueError("hat must be None, 'beanie', 'cap' or 'hood'")
    col = _merge(FIGURE, colors)
    f = 1 if facing >= 0 else -1
    s = _side(light_dir)
    tool = tool or ("rod" if pose == "fish" else None)
    sat = pose == "sit" or (pose == "fish" and seat_h is not None)
    sh_h = max(3, seat_h if seat_h is not None else round(h * 0.25))

    hd = max(3, round(h / 7))
    hw = max(3, round(hd * 0.9))
    half = max(2, round(hd * 0.8)) + (1 if coat and h >= 24 else 0)
    ll = round(h * 0.42)
    lw = 2 if h >= 22 else 1 if h < 18 else 2
    aw = 2 if half >= 3 else 1
    tl = h - hd - ll if not sat else h - hd - ll                       # same torso either way
    cl = round(ll * 0.4) if coat else 0                                # coat hem below the hips

    W, H = 4 * h + 12, 2 * h + 12
    cx, gy = W // 2, H - 1
    sp = Canvas(W, H, c.palette)
    if sat:
        th0 = gy - sh_h - lw + 1                                       # thigh top row
        y_hip = th0 + lw - tl                                          # first torso row
        y_sh = y_hip
        y_top = y_sh - hd
    else:
        y_top = gy - h + 1
        y_sh = y_top + hd
        y_hip = y_sh + tl
    lean = {"walk": 1, "fish": -1}.get(pose, 0) * (0 if sat else 1)
    stride = round(h * 0.12)

    def px_ramp(name):
        r = col[name]
        return r if isinstance(r, (tuple, list)) else (r, r, r)

    coat_r, pants_r, skin_r = px_ramp("coat"), px_ramp("pants"), px_ramp("skin")
    far_ramp = (coat_r[0], coat_r[0], coat_r[1])                       # arm in shadow

    def tx(i):                                                          # torso lean at torso row i
        return cx + f * round(lean * (1 - i / max(tl, 1)))

    # ---- legs --------------------------------------------------------------
    def boot(fx, fy, toe):
        sp.rect(fx, fy - 1, lw, 2, col["boot"])
        if toe:
            sp.px(fx + (lw if toe > 0 else -1), fy, col["boot"])

    if sat:
        th_len = max(3, round(h * 0.24))
        for who in ("far", "near"):                                     # far leg first, 1px lower
            q = -f if who == "far" else f
            ramp = pants_r if (who == "near" and q == s) or (who == "far" and q == s) else \
                (pants_r[0], pants_r[0], pants_r[1])
            dy = 1 if who == "far" else 0
            ex = cx + f * (th_len - 1) - (0 if f > 0 else lw - 1) - (f if who == "far" else 0)
            xa0 = min(cx, ex)
            xb0 = max(cx, ex + lw - 1)
            for yy in range(th0 + dy, th0 + dy + lw):
                _span(sp, yy, xa0, xb0, ramp, s)
            for yy in range(th0 + lw + dy, gy + 1):                    # shin down to the feet
                _span(sp, yy, ex, ex + lw - 1, ramp, s)
            boot(ex, gy, f)
    else:
        if pose == "walk":
            feet = ((-f * stride, "far"), (f * stride, "near"))
        else:
            feet = ((-lw - 0, "L"), (1, "R"))
        for fx, tag in feet:
            if pose == "walk":
                hx = cx - lw // 2 + (-f if tag == "far" else f) * 0   # hip x
                fxx = cx - lw // 2 + fx
                lit_side = (fx * s) > 0
                ramp = pants_r if lit_side else (pants_r[0], pants_r[0], pants_r[1])
                for o in range(lw):
                    sp.line(hx + o, y_hip, fxx + o, gy - 2, ramp[1] if o else ramp[2 if lit_side else 0])
                boot(fxx, gy, f)
            else:
                xa = cx + fx
                lit_side = (xa + lw // 2 - cx) * s > 0
                ramp = pants_r if lit_side else (pants_r[0], pants_r[0], pants_r[1])
                for yy in range(y_hip, gy + 1):
                    _span(sp, yy, xa, xa + lw - 1, ramp, s)
                boot(xa, gy, 0)

    # ---- torso / coat ------------------------------------------------------
    rows = tl + cl
    for i in range(rows):
        y = y_sh + i
        ci = min(i, tl - 1)
        hh = half - (2 if i == 0 else 1 if i == 1 else 0)               # sloped, rounded shoulders
        if i >= tl * 0.5:
            hh = half - 1                                               # waist
        if coat and i >= tl:
            hh = half + (i - tl + 1) * 2 // max(cl, 1)                  # hem flares out
        elif not coat and i >= tl * 0.75:
            hh = half
        hh = max(hh, 1)
        xc = tx(ci)
        _span(sp, y, xc - hh, xc + hh, coat_r, s)
    if coat and cl:                                                     # belt line + hem fold
        sp.rect(tx(tl - 1) - half, y_sh + tl - 2, 2 * half + 1, 1, coat_r[0])
        sp.px(tx(tl) + f, y_sh + rows - 1, coat_r[0])

    # ---- arms --------------------------------------------------------------
    alen = max(3, round(tl * 0.85))
    hand_pos = {}
    for who in ("far", "near"):
        q = -f if who == "far" else f
        ramp = coat_r if q == s else far_ramp
        xo = tx(0) + q * half
        xa = xo - aw + 1 if q > 0 else xo
        if pose == "walk":
            sw = round(h * 0.1) * (1 if who == "near" else -1) * -1 * f
            _thick_line(sp, xa, y_sh + 1, xa + sw, y_sh + alen, aw, ramp[1])
            hand_pos[who] = (xa + sw + (aw - 1) // 2, y_sh + alen + 1)
        elif pose == "fish" and who == "near":
            hx = tx(0) + f * (half + max(2, hd - 1))
            hy = y_sh + round(tl * 0.5)
            _thick_line(sp, xa, y_sh + 1, hx - (aw - 1) * (f > 0), hy, 1, ramp[1])
            for o in range(aw):
                sp.line(xa + o, y_sh + 1, hx, hy, ramp[1])
            hand_pos[who] = (hx, hy)
        elif tool == "umbrella" and who == "near":
            hx = tx(0) + q * (half + 1)
            hy = y_sh + round(tl * 0.45)
            for o in range(aw):
                sp.line(xa + o, y_sh + 1, hx, hy, ramp[1])
            hand_pos[who] = (hx, hy)
        else:
            for y in range(y_sh + 1, y_sh + 1 + alen):
                sp.rect(xa, y, aw, 1, ramp[1] if q == s else ramp[1])
                if aw == 2 and q == s:
                    sp.px(xa + (0 if q < 0 else 1), y, ramp[2])
            if h >= 24:                                                 # gap line to the torso
                gx = xa + aw if q < 0 else xa - 1
                for y in range(y_sh + 2, y_sh + alen):
                    if sp.get(gx, y) != TRANSPARENT:
                        sp.px(gx, y, coat_r[0])
            hand_pos[who] = (xa + (aw - 1) // 2 * 0 + (0 if aw == 1 else (0 if q < 0 else 1)), y_sh + 1 + alen)
    for who, (hx, hy) in hand_pos.items():
        sp.px(hx, hy, skin_r[1] if (hx - cx) * s <= 0 else skin_r[2])
    if pose == "fish":                                                  # far hand on the rod grip
        hx, hy = hand_pos["near"]
        sp.px(hx - f, hy + 1, skin_r[0])

    # ---- head --------------------------------------------------------------
    hx0 = tx(0) + f                                                     # head centre column
    hxa = hx0 - hw // 2
    for r in range(hd):
        xa, xb = hxa, hxa + hw - 1
        if r == hd - 1 and hd >= 3:
            xa += 1 if hw >= 3 else 0
            xb -= 1 if hw >= 3 else 0
        elif r == 0 and hw >= 5:
            xa, xb = xa + 1, xb - 1
        _span(sp, y_top + r, xa, xb, skin_r, s)
    for r in range(0 if hat else 1):                                    # hair (top row)
        for xx in range(hxa, hxa + hw):
            if sp.get(xx, y_top + r) != TRANSPARENT:
                sp.px(xx, y_top + r, col["hair"])
    back = hxa if f > 0 else hxa + hw - 1
    for r in range(1, hd - 1):
        sp.px(back, y_top + r, col["hair"])
    if hw >= 4 and hd >= 5:                                             # eye
        sp.px(hxa + hw - 2 if f > 0 else hxa + 1, y_top + hd // 2, col["hair"])
    if hat:
        hr = max(1, round(hd * 0.3))
        hr_ = px_ramp("hat")
        if hat == "hood":
            hr_ = coat_r
            for r in range(hd + 1):
                inset = 1 if r == 0 and hw >= 4 else 0
                _span(sp, y_top + r, hxa - 1 + inset, hxa + hw + inset * -1, hr_, s)
            fw = max(1, hw - 2)
            fa = hxa + 1 + (1 if f > 0 else -1 if hw > 3 else 0) * (1 if hw >= 4 else 0)
            fa = hxa + (hw - fw) + (0 if f > 0 else -(hw - fw)) if hw > 3 else hx0
            sp.rect(fa, y_top + 1, fw, max(1, hd - 2), skin_r[1])
        else:
            for r in range(hr):
                brim = 0
                _span(sp, y_top + r, hxa - brim, hxa + hw - 1 + brim, hr_, s)
            if hat == "cap":
                vx = hxa + hw if f > 0 else hxa - 1
                sp.px(vx, y_top + hr - 1, hr_[0])
                sp.px(vx + f, y_top + hr - 1, hr_[0])
    if col["scarf"]:
        for xx in range(hx0 - hw // 2 - 1, hx0 + hw // 2 + 1 + (hw % 2)):
            sp.px(xx, y_sh, col["scarf"])
        for r in range(1, max(2, round(tl * 0.5))):
            sp.px(tx(0) - f * (half - 1), y_sh + r, col["scarf"])

    # ---- warm rim on the lit silhouette edge ---------------------------------
    m = sp.data != TRANSPARENT
    rim = m & ~_shift(m, -s) & _shift(m, s)
    # rows of the soles stay boot-coloured
    rim[gy - 1:, :] = False
    sp.data[rim] = sp.palette.index(col["rim"])

    # ---- tools ---------------------------------------------------------------
    line_pts = None
    if tool == "rod" and "near" in hand_pos:
        hx, hy = hand_pos["near"]
        L = round(h * 0.95)
        tipx, tipy = hx + f * L, hy - round(h * 0.45)
        sp.line(hx - f * 2, hy + 1, tipx, tipy, col["rod"])
        sp.px(tipx, tipy, col["rod"])
        line_pts = (tipx, tipy)
    elif tool == "rod":                                                 # rod needs the fish pose arm
        hx, hy = tx(0) + f * (half + 1), y_sh + round(tl * 0.5)
        tipx, tipy = hx + f * round(h * 0.95), hy - round(h * 0.45)
        sp.line(hx - f * 2, hy + 1, tipx, tipy, col["rod"])
        line_pts = (tipx, tipy)
    if tool == "umbrella" and "near" in hand_pos:
        hx, hy = hand_pos["near"]
        ramp = px_ramp("canopy")
        cw = max(9, round(hw * 3.0)) | 1
        ch = max(3, round(h * 0.13))
        top = y_top - ch - 1 if hy - ch > y_top - 3 else y_top - ch - 1
        sp.line(hx, hy, hx, top + ch, col["shaft"])
        for r in range(ch):
            wr = round(cw / 2 * np.sqrt(1 - ((ch - 1 - r) / ch) ** 2)) if r < ch else cw // 2
            wr = max(1, wr) if r else max(1, wr - 1)
            _span(sp, top + r, hx - wr, hx + wr, ramp, s)
        sp.px(hx, top - 1, col["shaft"])
                                                                        # lit rim on the canopy edge
        sp.px(hx + s * max(1, cw // 2 - 1), top + ch - 1, col["rim"])
        sp.px(hx + s * max(1, cw // 2 - 2), top + ch - 2 if ch > 2 else top, col["rim"])

    ys, xs = np.nonzero(sp.data != TRANSPARENT)
    X0, Y0 = x - cx, ground_y - gy
    rect = (int(xs.min()) + X0, int(ys.min()) + Y0, int(xs.max() - xs.min() + 1),
            int(ys.max() - ys.min() + 1))
    if out is not None:
        out["rect"] = rect

    # ---- cast shadow (before the body so the soles stay on top) -------------
    if shadow:
        Ls = max(4, round(h * 0.9 * shadow_len))
        pal = c.palette
        strong = tint_lut(pal, col["shadow"], 0.65)
        weak = tint_lut(pal, col["shadow"], 0.4)
        for t in range(Ls + 1):
            xx = x - s * t
            th = 3 if t < Ls * 0.15 else (3 if t > Ls * 0.8 else 2)
            y0 = ground_y + (1 if t > 2 else 0) + int(t * 0.08) - 1
            for yy in range(y0, y0 + th):
                if 0 <= xx < c.w and 0 <= yy < c.h:
                    lut = strong if t < Ls * 0.5 else weak
                    c.data[yy, xx] = lut[c.data[yy, xx]]
        w_ = 2 * half + 1
        contact_shadow(c, x - half, ground_y + 1, w_, col["shadow_core"])

    c.blit(sp, X0, Y0)

    if tool == "rod" and line_pts is not None:
        end = ground_y + h // 3 if line_to is None else line_to
        tx_, ty_ = line_pts[0] + X0, line_pts[1] + Y0
        if end > ty_:
            c.line(tx_, ty_ + 1, tx_, end, col["line"])
    return c
