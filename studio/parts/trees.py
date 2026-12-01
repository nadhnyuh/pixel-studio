"""Trees: round broadleaf, pine, and peach/cherry blossom.

Recipes §3. Broadleaf crown = several circles, shaded per puff with a lit
crescent toward the light and a shadow crescent away from it (~45% shadow,
35% base, 20% light [recipe]), then a repeated leaf-clump stamp, then a
selective outline. Trunk tapers and is darker right under the crown. The
crown top can be offset by ``sway`` px (wind) while the trunk stays put.
"""
from __future__ import annotations

import numpy as np

from ..canvas import Canvas
from ._util import colors as _merge, disc_mask, rng, shift_mask

ROUND = {"shadow": "grass_1", "base": "grass_2", "light": "grass_3", "high": "grass_4",
         "outline": "grass_0", "trunk": "wood_1", "trunk_dark": "wood_0"}
BLOSSOM = {"shadow": "skin_0", "base": "skin_1", "light": "skin_2", "high": "cream",
           "outline": "rose", "trunk": "wood_1", "trunk_dark": "wood_0"}
PINE = {"shadow": "grass_0", "base": "grass_1", "light": "grass_2", "high": "grass_3",
        "trunk": "wood_0"}

#: leaf-clump stamps (1 = paint), drawn in the light tone on the lit side and
#: the shadow tone inside the base tone [recipe: 3x3..5x4 clumps]
_CLUMPS = [np.array(m, bool) for m in (
    [[0, 1, 1, 0], [1, 1, 1, 1], [0, 1, 0, 0]],
    [[0, 1, 0], [1, 1, 1], [1, 1, 0]],
    [[1, 1, 0, 0], [0, 1, 1, 1]],
)]


def _stamp(data, m, x, y, val, allowed):
    h, w = m.shape
    H, W = data.shape
    for j in range(h):
        for i in range(w):
            xx, yy = x + i, y + j
            if m[j, i] and 0 <= xx < W and 0 <= yy < H and data[yy, xx] in allowed:
                data[yy, xx] = val


def crown_sprite(pal, size: int, seed: int = 0, sway: int = 0, colors=None,
                 light=(-1, -1), petals: bool = False) -> Canvas:
    """A ``size x size`` tree sprite: crown + trunk, trunk base at the bottom
    row, centred. Returned canvas is transparent around the tree."""
    col = _merge(ROUND, colors)
    g = rng(seed)
    S = size
    c = Canvas(S, S, pal)
    ids = {k: c._c(v) for k, v in col.items()}
    cx = S / 2 - 0.5
    crown_h = S * 0.66                                       # crown share [tuned]
    R = S * 0.30
    n = int(g.integers(3, 6))                                # 3-6 circles [recipe]
    puffs = [(cx, crown_h * 0.55, R)]
    for i in range(n):
        a = -np.pi / 2 + (i - (n - 1) / 2) * 1.0 + g.uniform(-0.3, 0.3)
        d = R * g.uniform(0.45, 0.7)
        r = R * g.uniform(0.5, 0.72)
        puffs.append((cx + d * np.cos(a) * 1.25, crown_h * 0.55 + d * np.sin(a) * 0.9 + R * 0.35, r))
    # trunk: tapers, darker right side and under the crown
    tw = max(2, int(S / 9))
    top = int(crown_h * 0.6)
    for y in range(top, S):
        k = (y - top) / max(S - top, 1)
        w = tw + (1 if k > 0.8 else 0)
        x0 = int(round(cx - w / 2 + 0.5))
        c.data[y, x0:x0 + w] = ids["trunk"]
        c.data[y, x0 + w - 1] = ids["trunk_dark"]
    c.px(int(cx) - tw // 2 - 1 + 1, S - 1, col["trunk"])      # root flare
    c.px(int(cx) + tw // 2 + 1, S - 1, col["trunk_dark"])
    # crown on its own layer so the top can sway
    cr = Canvas(S, S, pal)
    lx, ly = light
    order = sorted(puffs, key=lambda p: p[1])   # top first, lower puffs drawn in front
    for (px_, py_, r) in order:
        m = disc_mask(S, S, px_, py_, r)
        s = max(1, int(round(r * 0.42)))       # shadow crescent [tuned] -> ~45% shadow
        sl = max(1, int(round(r * 0.28)))
        lit = m & ~shift_mask(m, -lx * sl, -ly * sl)
        shade = m & ~shift_mask(m, lx * s, ly * s)
        cr.data[m] = ids["base"]
        cr.data[shade] = ids["shadow"]
        cr.data[lit] = ids["light"]
    # bottom of the whole crown in shadow (form shadow, light from above)
    solid = cr.data != 255
    below = solid & ~shift_mask(solid, 0, -3)
    cr.data[below] = ids["shadow"]
    if S >= 24:                                            # clumps only on big trees
        for _ in range(int(S * 0.5)):
            m = _CLUMPS[int(g.integers(len(_CLUMPS)))]
            if g.random() < 0.5:
                m = m[:, ::-1]
            x, y = int(g.integers(0, S - 3)), int(g.integers(0, int(crown_h)))
            if cr.data[y, x] == ids["light"]:
                _stamp(cr.data, m, x, y, ids["high"] if g.random() < 0.3 else ids["light"],
                       {ids["base"], ids["light"]})
            elif cr.data[y, x] == ids["base"]:
                _stamp(cr.data, m, x, y, ids["light"] if g.random() < 0.5 else ids["shadow"],
                       {ids["base"]})
            elif cr.data[y, x] == ids["shadow"]:
                _stamp(cr.data, m, x, y, ids["base"], {ids["shadow"]})
        # 1-2 sky holes in the crown [recipe]
        for _ in range(int(g.integers(0, 2))):
            ys, xs = np.nonzero(cr.data == ids["shadow"])
            if len(xs):
                i = int(g.integers(len(xs)))
                if 0 < xs[i] < S - 2 and 0 < ys[i] < S - 1 and cr.data[ys[i], xs[i] + 1] != 255:
                    cr.data[ys[i], xs[i]:xs[i] + 2] = 255
    if petals:                                              # a few open blooms
        for _ in range(int(S * 0.25)):
            ys, xs = np.nonzero((cr.data == ids["light"]) | (cr.data == ids["base"]))
            if len(xs):
                i = int(g.integers(len(xs)))
                cr.data[ys[i], xs[i]] = ids["high"]
    cr.outline(col["outline"], selective=True, light=light)
    # sway: upper half of the crown shifts sideways
    if sway:
        cut = int(crown_h * 0.45)
        top_part = cr.data[:cut].copy()
        cr.data[:cut] = 255
        cr.data[:cut] = np.roll(top_part, sway, axis=1)
    c.blit(cr, 0, 0)
    return c


def round_tree(c, x: int, ground_y: int, size: int = 32, seed: int = 0, sway: int = 0,
               colors=None, light=(-1, -1), shadow: bool = True):
    """Broadleaf tree with its trunk base centred on ``(x, ground_y)``."""
    spr = crown_sprite(c.palette, size, seed, sway, colors, light)
    if shadow:
        _ground_shadow(c, x, ground_y, size * 0.36)
    c.blit(spr, x - size // 2, ground_y - size + 1)
    return c


def blossom_tree(c, x: int, ground_y: int, size: int = 32, seed: int = 0, sway: int = 0,
                 colors=None, light=(-1, -1), t=None, period: float = 4.0, petals: int = 6,
                 shadow: bool = True):
    """Peach/cherry blossom tree (4 pinks, never grey shadows) with falling
    petals drifting diagonally when ``t`` is given (period divides the loop)."""
    col = _merge(BLOSSOM, colors)
    spr = crown_sprite(c.palette, size, seed, sway, col, light, petals=True)
    if shadow:
        _ground_shadow(c, x, ground_y, size * 0.36)
    c.blit(spr, x - size // 2, ground_y - size + 1)
    if t is not None:
        from ..animate import saw, cycle
        g = rng(seed + 7)
        for i in range(petals):
            ph = g.random()
            u = saw(t, period, ph)
            px_ = x - size // 3 + int(g.integers(0, size // 2)) + int(u * size * 0.6)
            py_ = ground_y - int(size * 0.55) + int(u * size * 0.55)
            c.px(px_, py_, col["light"])
            if cycle(t, period / 4, 2, ph):                 # 1px <-> 2px flutter [recipe]
                c.px(px_ + 1, py_, col["base"])
    return c


def _ground_shadow(c, x, y, rx):
    """Cast shadow under a tree: darken whatever is below by one step."""
    pal = c.palette
    for dy in range(0, 3):
        half = int(rx * (1 - dy * 0.3))
        for xx in range(int(x - half), int(x + half + 1)):
            v = c.get(xx, y + dy)
            if v != 255:
                c.px(xx, y + dy, pal.shade(v, -0.12))


def pine_tree(c, x: int, ground_y: int, h: int = 36, seed: int = 0, colors=None,
              far: bool = False, light=(-1, -1)):
    """Pine: 3-6 stacked tiers, each ~20% wider than the one above, with
    downward 1-2px teeth on each tier's lower edge [recipe]. Lit side toward
    ``light``. ``far=True`` draws a 1-colour silhouette (the ``base`` colour)."""
    col = _merge(PINE, colors)
    g = rng(seed)
    tiers = max(3, min(6, h // 9))
    w_top = max(3, h * 0.16)
    trunk_h = max(2, h // 8)
    body_h = h - trunk_h
    th = body_h / tiers
    c.rect(x - (1 if h > 20 else 0), ground_y - trunk_h + 1, 2 if h > 20 else 1, trunk_h, col["trunk"])
    for i in range(tiers):
        top = ground_y - h + 1 + int(i * th * 0.85)
        bot = ground_y - trunk_h - int((tiers - 1 - i) * th) + 1
        half = w_top / 2 * (1.25 ** i) + 1
        for yy in range(top, bot + 1):
            f = (yy - top) / max(bot - top, 1)
            hw = int(round(half * f))
            for xx in range(x - hw, x + hw + 1):
                if far:
                    tone = col["base"]
                else:
                    side = (xx - x) * (-light[0])          # >0 = lit side
                    tone = col["light"] if side > hw * 0.25 else (col["shadow"] if side < -hw * 0.1 else col["base"])
                c.px(xx, yy, tone)
        # teeth hanging below the tier edge
        hw = int(round(half))
        for xx in range(x - hw, x + hw + 1, 2 + int(g.integers(0, 2))):
            tone = col["base"] if far else col["shadow"]
            c.px(xx, bot + 1, tone)
        if not far:                                   # a few lit needles on the rim
            for _ in range(2):
                xx = x - light[0] * int(g.integers(1, max(2, hw)))
                c.px(xx, bot - int(g.integers(0, 3)), col["high"])
    return c


def treeline(c, ground, seed: int = 0, x0: int = 0, colors=None, size=(3, 6),
             pines: float = 0.25):
    """Distant tree line along ``ground`` (top y per column from ``x0``):
    overlapping crowns of varied size (never an even row of beads), some
    pine spikes; 2 tones, lit tops [recipe: far = 1-2 tones]."""
    col = _merge({"body": "sky_1", "light": "sky_2"}, colors)
    g = rng(seed)
    x = x0 - 3
    tmp = Canvas(c.w, c.h, c.palette)
    while x < x0 + len(ground) + 3:
        gy = int(ground[min(max(x - x0, 0), len(ground) - 1)]) + 1
        if g.random() < pines:
            hh = int(g.integers(size[1] + 2, size[1] * 2 + 2))
            for k in range(hh):
                half = k // 3
                tmp.rect(x - half, gy - hh + k, 2 * half + 1, 1, col["body"])
            x += int(g.integers(2, 5))
        else:
            r = int(g.integers(size[0], size[1] + 1))
            cy = gy - r + int(g.integers(0, 3))
            tmp.circle(x, cy, r, col["body"], fill=True)
            tmp.circle(x - 1, cy - 1, max(r - 2, 1), col["light"], fill=True)
            tmp.circle(x, cy, max(r - 2, 1), col["body"], fill=True)
            x += int(g.integers(max(2, r - 1), r + 3))
    c.blit(tmp, 0, 0)
    return c


# ---------------------------------------------------------------- bare tree
BARE = {"wood": "wood_0", "wood_light": "wood_1", "snow": "cream", "snow_shade": "sky_3"}


def _stamp_line(m: np.ndarray, x0, y0, x1, y1, t: float) -> None:
    """Thick line into bool mask ``m`` (round brush of diameter ``t``)."""
    H, W = m.shape
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    r = t / 2
    for s in np.linspace(0, 1, n):
        cx, cy = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
        ya, yb = int(max(0, np.floor(cy - r))), int(min(H, np.ceil(cy + r) + 1))
        xa, xb = int(max(0, np.floor(cx - r))), int(min(W, np.ceil(cx + r) + 1))
        if ya >= yb or xa >= xb:
            continue
        yy, xx = np.mgrid[ya:yb, xa:xb]
        m[ya:yb, xa:xb] |= (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + 0.25


def _grow(g, x, y, ang, length, thick, depth, segs, spread, shrink):
    a = ang + g.uniform(-7, 7)
    x1 = x + np.cos(np.radians(a)) * length
    y1 = y - np.sin(np.radians(a)) * length
    segs.append((x, y, x1, y1, thick))
    if depth == 0 or length < 2.5:
        return
    kids = 2 if g.random() < 0.7 else 3
    for i in range(kids):
        side = -1 if i % 2 == 0 else 1
        da = side * g.uniform(spread * 0.45, spread)
        if kids == 3 and i == 2:
            da = g.uniform(-8, 8)
        _grow(g, x1, y1, a + da, length * g.uniform(*shrink), max(1.0, thick * 0.64),
              depth - 1, segs, spread, shrink)


def bare_tree(c, x: int, ground_y: int, h: int = 48, seed: int = 0, snow_cap: bool = False,
              colors=None, depth: int = 5, spread: float = 34, trunk: float = 3.0):
    """Leafless winter tree (recursive branches) rooted at ``(x, ground_y)``
    (``ground_y`` = lowest row of the trunk). First limb ~``h*0.3`` px; each
    fork shrinks 0.62-0.8x and turns +-(15..34) deg; thickness floors at 1 px.
    ``snow_cap=True`` lays a snow cap (1 px, 2 px on thick wood) on top of
    every branch flatter than ~50 deg, with small gaps; it never covers wood.
    Deterministic per ``seed``. Draws in place (clipped), returns the canvas."""
    col = _merge(BARE, colors)
    g = rng(seed)
    segs: list = []
    _grow(g, float(x), float(ground_y), 90.0, h * 0.3, trunk, depth, segs, spread, (0.62, 0.8))
    wood = np.zeros((c.h, c.w), bool)
    for s in segs:
        _stamp_line(wood, *s)
    wood[ground_y + 1:] = False
    sn = np.zeros_like(wood)
    if snow_cap:
        for (x0, y0, x1, y1, t) in segs:
            if abs(y1 - y0) > 1.2 * abs(x1 - x0) or abs(x1 - x0) < 2:
                continue
            m = np.zeros_like(wood)
            _stamp_line(m, x0, y0, x1, y1, t)
            on = True
            for cx in np.nonzero(m.any(0))[0]:
                if g.random() > (0.85 if on else 0.35):
                    on = not on
                if not on:
                    continue
                top = int(np.argmax(m[:, cx]))
                for k in range(1, (2 if t >= 3 else 1) + 1):
                    if top - k >= 0:
                        sn[top - k, cx] = True
        sn &= ~wood
    c.data[wood] = c._c(col["wood"])
    c.data[sn] = c._c(col["snow"])
    return c
