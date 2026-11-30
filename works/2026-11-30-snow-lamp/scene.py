"""Snow lamp: a deep-blue snowy night on a small park corner. One warm street
lamp pools on fresh snow; bare trees carry snow, an empty bench, a small
figure with an umbrella walks away past the light. Snow falls in 3 depth
layers (particles on fixed wobble paths); lit snow glints by colour cycling.

Master 320x320 (16:9 = rows 70-250, 9:16 = cols 70-250, both x6).
Loop 96 frames @ 12 fps, seamless.

Run from the repo root:
    python3 works/2026-11-30-snow-lamp/scene.py            # wip stills + metrics
    python3 works/2026-11-30-snow-lamp/scene.py --final    # + final/ (PNGs, MP4, review)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from studio.animate import loop_seam_score  # noqa: E402
from studio.canvas import Canvas, line_points, pixel_perfect  # noqa: E402
from studio.export import save_mp4, save_png  # noqa: E402
from studio.fx import (CycleSpec, RampMap, add_cycle_slots, apply_cycles,  # noqa: E402
                       apply_field, check_loop, fog_layer, quantise, radial)
from studio.palette import Palette, _gamut_fit, oklab_to_srgb, rgb_to_hex, srgb_to_oklab  # noqa: E402

W = H = 320
FPS, NF = 12, 96
HORIZON = 188
LAMP = (200, 127)            # centre of the lantern glass
BASE_Y = 228                 # pole foot
POOL = (200, 229)
BENCH = (150, 186, 226)      # x0, x1, foot row
FIG = (138, 208)             # figure centre x, feet row
WIP = HERE / "wip"
FINAL = HERE / "final"

# ---------------------------------------------------------------- palette
# (name, OKLab L, C, hue deg). Cool ambient ramp n0..n13 leans violet when
# dark and cyan-blue when light; warm families only around the lamp.
SPEC = [
    ("n0", .100, .040, 278), ("n1", .120, .046, 276), ("n2", .140, .052, 273),
    ("n3", .160, .057, 270), ("n4", .180, .060, 267), ("n5", .200, .062, 264),
    ("n6", .220, .064, 261), ("n7", .245, .065, 258), ("n8", .280, .065, 255),
    ("n9", .320, .064, 252), ("n10", .370, .064, 249), ("n11", .430, .066, 247),
    ("n12", .500, .068, 245), ("n13", .560, .066, 243), ("n14", .640, .060, 240),
    ("hh0", .265, .040, 292), ("hh1", .310, .036, 335), ("hh2", .380, .045, 38),
    ("w0", .410, .050, 32), ("w1", .530, .070, 52), ("w2", .670, .095, 68),
    ("w3", .760, .150, 76),
    ("a0", .500, .110, 48), ("a1", .640, .140, 60), ("a2", .800, .150, 82),
    ("a3", .940, .060, 95),
    ("f0", .720, .055, 78), ("b0", .240, .030, 40), ("b1", .330, .045, 52),
    ("v0", .200, .040, 279), ("v1", .240, .042, 278), ("v2", .280, .042, 277),
    ("v3", .320, .040, 276),
]


def _hex(L, C, h):
    return rgb_to_hex(np.clip(np.round(oklab_to_srgb(_gamut_fit(L, C, h))), 0, 255))


BASE = Palette("snow-lamp", [_hex(L, C, h) for _, L, C, h in SPEC], [s[0] for s in SPEC],
               {"ramps": {"n": [f"n{i}" for i in range(15)]}})
NR = [BASE[f"n{i}"] for i in range(15)]
NTOP = len(NR) - 1
WARM_LADDER = [BASE[k] for k in ("hh0", "hh1", "hh2", "w0", "w1", "w2", "w3")]
L_OF = BASE.lab[:, 0]


def nshift_lut(steps):
    """Every colour -> the cool-ramp colour ``steps`` places lighter than the
    cool-ramp colour nearest to it in L."""
    lut = np.arange(256, dtype=np.uint8)
    nl = L_OF[NR]
    for i in range(len(BASE)):
        j = int(np.argmin(np.abs(nl - L_OF[i])))
        lut[i] = NR[min(NTOP, max(0, j + steps))]
    return lut


def lit_lut(k, dL, cap="w3", cool_below=0.255, warm=None):
    """Warm light, level ``k``: target L = L + k*dL, nearest colour on the
    ladder (cool ramp below ``cool_below``, warm above), never darker."""
    warm = WARM_LADDER if warm is None else [BASE[w] for w in warm]
    ladder = [i for i in NR if L_OF[i] < cool_below] + warm
    ladder = [i for i in ladder if L_OF[i] <= L_OF[BASE[cap]] + 1e-6]
    lut = np.arange(256, dtype=np.uint8)
    for i in range(len(BASE)):
        tgt = L_OF[i] + k * dL
        cand = [j for j in ladder if L_OF[j] > L_OF[i] + 0.01] or [i]
        lut[i] = min(cand, key=lambda j: abs(L_OF[j] - tgt))
    return lut


def ramp_map(n, dL, **kw):
    return RampMap([lit_lut(k, dL, **kw) for k in range(1, n + 1)])


# ------------------------------------------------------------ raster helpers
def stamp_line(mask, x0, y0, x1, y1, t):
    """Thick line into a bool mask: 1 px clean line if t < 1.6, else discs."""
    if t < 1.6:
        for x, y in pixel_perfect(line_points(round(x0), round(y0), round(x1), round(y1))):
            if 0 <= x < W and 0 <= y < H:
                mask[y, x] = True
        return
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    r = t / 2
    for s in np.linspace(0, 1, n):
        cx, cy = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
        ya, yb = int(max(0, math.floor(cy - r))), int(min(H, math.ceil(cy + r) + 1))
        xa, xb = int(max(0, math.floor(cx - r))), int(min(W, math.ceil(cx + r) + 1))
        if ya >= yb or xa >= xb:
            continue
        yy, xx = np.mgrid[ya:yb, xa:xb]
        mask[ya:yb, xa:xb] |= (xx + .5 - cx - .5) ** 2 + (yy + .5 - cy - .5) ** 2 <= r * r


def grow_tree(rng, x, y, ang, length, thick, depth, segs, spread=34, shrink=(.62, .8),
              forbid=None, bias=0.0):
    """Recursive bare tree. ang in degrees (90 = up). Appends
    (x0, y0, x1, y1, thick) to ``segs``. ``forbid(x, y)`` prunes twigs that
    would end inside a quiet zone."""
    # trunk segments get a slight kink
    a = ang + rng.uniform(-7, 7)
    x1 = x + math.cos(math.radians(a)) * length
    y1 = y - math.sin(math.radians(a)) * length
    if forbid is not None and forbid(x1, y1) and depth < 6:
        for turn in (18, 36, 54, 72):              # bend toward 'up' and retry
            a2 = a + turn * (1 if (a % 360) < 90 or (a % 360) > 270 else -1)
            ln = length * (1 - turn / 160)
            x1 = x + math.cos(math.radians(a2)) * ln
            y1 = y - math.sin(math.radians(a2)) * ln
            if not forbid(x1, y1):
                a, length = a2, ln
                break
        else:
            return
    segs.append((x, y, x1, y1, thick))
    if depth == 0 or length < 2.5:
        return
    kids = 2 if rng.random() < 0.7 else 3
    for i in range(kids):
        side = -1 if i % 2 == 0 else 1
        da = side * rng.uniform(spread * 0.45, spread) + bias
        if kids == 3 and i == 2:
            da = rng.uniform(-8, 8) + bias
        grow_tree(rng, x1, y1, a + da, length * rng.uniform(*shrink), max(1.0, thick * 0.64),
                  depth - 1, segs, spread, shrink, forbid, bias * 0.8)


def tree_masks(segs, snow_rng, snow_thick=1, keep=0.85):
    """Rasterise segments -> (wood mask, snow-cap mask). Snow sits on the
    top of branches flatter than ~50 deg, with small gaps."""
    wood = np.zeros((H, W), bool)
    snow = np.zeros((H, W), bool)
    for (x0, y0, x1, y1, t) in segs:
        stamp_line(wood, x0, y0, x1, y1, t)
    for (x0, y0, x1, y1, t) in segs:
        if abs(y1 - y0) > 1.2 * abs(x1 - x0) or abs(x1 - x0) < 2:
            continue
        m = np.zeros((H, W), bool)
        stamp_line(m, x0, y0, x1, y1, t)
        cols = np.nonzero(m.any(0))[0]
        if len(cols) < 3 or snow_rng.random() > keep:
            continue
        for cx in cols:
            top = int(np.argmax(m[:, cx]))
            th = snow_thick if t >= 3 else 1
            for k in range(1, th + 1):
                if top - k >= 0:
                    snow[top - k, cx] = True
    snow &= ~wood
    return wood, snow


# ------------------------------------------------------------- the scene
def build():
    """Static master. Returns dict with canvas (base palette), depth map,
    halo levels, ground mask, and named masks."""
    rng = np.random.default_rng(1130)
    c = Canvas(W, H, BASE, fill="n1")
    d = c.data
    depth = np.zeros((H, W), np.int8)          # 0 sky, 1 far, 2 mid, 3 near
    yy, xx = np.mgrid[0:H, 0:W]

    # --- sky: hard bands with 1-px stripe interleave at each seam
    bands = [(0, "n1"), (44, "n2"), (88, "n3"), (122, "n4"), (150, "n5"), (170, "n6"),
             (181, "n7")]
    for i, (y0, col) in enumerate(bands):
        if i == 0:
            d[:HORIZON] = BASE[col]
            continue
        wl = rng.uniform(44, 80)
        edge = y0 + 1.6 * np.sin(2 * math.pi * xx[0] / wl + rng.uniform(0, 6.3)) \
            + 0.8 * np.sin(2 * math.pi * xx[0] / (wl * 0.37) + rng.uniform(0, 6.3))
        if 140 <= y0 <= 176:                         # lyric band: a calm, flat seam
            edge = np.where((xx[0] >= 96) & (xx[0] <= 224), y0, edge)
        d[(yy >= np.round(edge)[None, :]) & (yy < HORIZON)] = BASE[col]
    # --- far plane: low roofs + fine treeline, lighter toward the sky
    far = np.zeros((H, W), bool)
    for hx, hw, hh in ((30, 26, 8), (236, 22, 7), (290, 18, 10)):
        far[HORIZON - hh:HORIZON + 1, hx - hw // 2:hx + hw // 2] = True      # walls
        for k in range(hw // 2 + 2):                                        # gable roof
            y = HORIZON - hh - (hw // 2 + 2 - k) // 2
            far[y:HORIZON - hh, hx - k:hx + k] = True
    roof_snow = far & ~np.roll(far, 1, 0)
    segs = []
    tx = -4.0
    while tx < W + 4:
        big = rng.random() < 0.25
        grow_tree(rng, tx, HORIZON + 1, 90, rng.uniform(7, 11) if big else rng.uniform(3, 7),
                  1.0, 4 if big else 3, segs, spread=42)
        tx += rng.uniform(3, 13)
    fw, _ = tree_masks(segs, rng, keep=0)
    far |= fw
    far[HORIZON - 2:HORIZON + 2] = True
    d[far] = BASE["n5"]
    d[roof_snow & (yy < HORIZON - 2)] = BASE["n8"]
    depth[far] = 1

    # --- ground: snow plane, brighter far (grazing sky light), dark near
    g = yy >= HORIZON
    dz = np.maximum(yy - HORIZON + 4, 1).astype(float)
    X = (xx - 160) / dz * 40
    Z = 420 / dz
    # wind drifts: long low ridges across the view. Crest = 1 step lighter
    # (faces the sky glow), lee side = 1 step darker; compressed by perspective.
    ph = Z * 0.55 + 0.9 * np.sin(X * 0.031 + 1.1) + 0.5 * np.sin(X * 0.077 + Z * 0.2 + 0.4)
    fr = (ph / (2 * math.pi)) % 1.0
    lee = 0.10 + 0.05 * np.sin(X * 0.05 + 2.0)
    shade = np.where(fr < 0.045 + 0.02 * np.sin(X * 0.13), 1, np.where(fr < 0.045 + lee, -1, 0))
    shade = shade * ((dz > 6) & (dz < 120))
    # brighter far (grazing sky light), darker toward the viewer
    yb = yy + 3.0 * np.sin(xx / 47.0 + 0.6) + 1.5 * np.sin(xx / 17.0 + 2.0)
    base_L = 0.345 - 0.16 * np.clip((yb - HORIZON) / 132.0, 0, 1) ** 0.7
    nl = L_OF[NR]
    gi = np.abs(base_L[..., None] - nl[None, None, :]).argmin(-1) + shade.astype(int)
    gi = np.clip(gi, 0, 12)
    # crest tops facing the sky: bright cool snow (1-2 px), strongest mid-field
    crest = (shade > 0) & (dz > 8) & (dz < 70)
    gi = np.where(crest, np.maximum(gi + 3, 11 + (fr < 0.02)), gi)
    ground_level = np.where(g, gi, -1)          # cool-ramp level of the ground

    # footprints: alternating dents along a curve, sized by depth
    pts = [(178, 322), (170, 268), (160, 238), (139, 209)]

    def bez(t):
        u = 1 - t
        return tuple(u ** 3 * pts[0][k] + 3 * u * u * t * pts[1][k] + 3 * u * t * t * pts[2][k]
                     + t ** 3 * pts[3][k] for k in (0, 1))
    dent = np.zeros((H, W), bool)
    rimm = np.zeros((H, W), bool)
    t, side = 0.0, 1
    while t < 0.985:
        px, py = bez(t)
        sz = 2 if py > 262 else 1
        fx = int(round(px + side * (1.2 if py > 250 else 0.6)))
        fy = int(round(py))
        if 0 <= fy < H:
            dent[fy, fx:fx + sz] = True
            if fy - 1 >= 0:
                rimm[fy - 1, fx:fx + sz] = True
        step = 3 + 2 * np.clip((py - 209) / 100, 0, 1)        # 3 px far -> 5 px near
        q, (ax, ay) = t, (px, py)
        while q < 1 and math.hypot(bez(q)[0] - ax, bez(q)[1] - ay) < step:
            q += 0.002
        t, side = q, -side
    rimm &= ~dent
    ground_level = np.where(g & dent, np.maximum(ground_level - 2, 0), ground_level)
    ground_level = np.where(g & rimm, np.minimum(ground_level + 1, NTOP), ground_level)
    d[g] = np.array(NR)[ground_level[g]]
    # lee sides of drifts and the insides of footprints take violet shadow
    VR = [BASE[f"v{i}"] for i in range(4)]
    vl = L_OF[VR]
    lee_m = g & ((shade < 0) | dent) & (L_OF[d] >= 0.19) & (L_OF[d] <= 0.34)
    d[lee_m] = np.array(VR)[np.abs(L_OF[d[lee_m]][:, None] - vl[None, :]).argmin(1)]
    depth[g] = np.where(yy[g] > 250, 3, 2)
    ground = g.copy()

    # fog band on the far plane / far ground
    fog_rm = RampMap([nshift_lut(1), nshift_lut(2)])
    fog_layer(c, (176, 197), fog_rm, density=0.9, profile="center", edge_amp=1.5,
              edge_wave=64, wisps=0.5, wisp_scale=50, seed=3, soft=0.35,
              mask=(depth <= 2) & (yy >= 176))

    # --- mid trees (behind lamp), pruned out of the quiet text zone
    def quiet(x, y):
        return (100 <= x <= 206 and 92 <= y <= 186) or math.hypot(x - LAMP[0], y - LAMP[1]) < 26

    mid_wood = np.zeros((H, W), bool)
    mid_snow = np.zeros((H, W), bool)
    mid_cols = {}
    for (tx, ty, th, col, seed) in ((44, 200, 70, "n4", 5), (86, 206, 92, "n3", 7),
                                    (268, 208, 98, "n3", 11), (240, 199, 54, "n4", 13),
                                    ):
        r2 = np.random.default_rng(seed)
        segs = []
        trunk_len = th * 0.34
        grow_tree(r2, tx, ty, 90, trunk_len, max(2.0, th / 26), 6, segs, spread=36,
                  shrink=(.62, .78), forbid=quiet)
        w_, s_ = tree_masks(segs, r2, snow_thick=1, keep=0.9)
        new = w_ & ~mid_wood
        d[new] = BASE[col]
        mid_cols[col] = mid_cols.get(col, np.zeros((H, W), bool)) | new
        sn = s_ & ~mid_wood & ~w_
        d[sn] = BASE["n11" if col == "n3" else "n10"]
        mid_wood |= w_
        mid_snow |= sn
        # snow drift at the foot
        foot = ((xx - tx) / (th / 12 + 3)) ** 2 + ((yy - ty - 1) / 1.6) ** 2 <= 1
        d[foot & (yy <= ty)] = BASE["n9"]
    depth[mid_wood | mid_snow] = 2

    # --- lamp
    lamp = np.zeros((H, W), bool)
    lx, ly = LAMP

    def put(x, y, col):
        if 0 <= x < W and 0 <= y < H:
            d[y, x] = BASE[col]
            lamp[y, x] = True
    put(lx, ly - 11, "n1")
    for x in range(lx - 1, lx + 2):
        put(x, ly - 10, "n1")
    for x in range(lx - 3, lx + 4):
        put(x, ly - 9, "n10")                    # snow on the roof
    for x in range(lx - 4, lx + 5):
        put(x, ly - 8, "n1")                     # eave
    for x in range(lx - 3, lx + 4):
        put(x, ly - 7, "a0")                     # eave underside, lit
    for y in range(ly - 6, ly + 5):
        put(lx - 3, y, "n1")
        put(lx + 3, y, "n1")
        for x in range(lx - 2, lx + 3):
            dx = abs(x - lx)
            edge = y in (ly - 6, ly + 4)
            col = "a1" if (dx == 2 or edge) else ("a2" if dx == 1 else "a3")
            put(x, y, col)
    for x in range(lx - 4, lx + 5):
        put(x, ly + 5, "n1")
    for x in range(lx - 2, lx + 3):
        put(x, ly + 6, "n1")
    for x in range(lx - 1, lx + 2):
        put(x, ly + 7, "n1")
    for y in range(ly + 8, BASE_Y):
        put(lx - 1, y, "n1")
        put(lx, y, "n2")
    for y in range(ly + 8, ly + 16):           # warm spill on the top of the pole
        put(lx, y, "hh1" if y < ly + 12 else "hh0")
        if y < ly + 11:
            put(lx - 1, y, "hh0")
    for y in range(BASE_Y - 7, BASE_Y + 1):     # plinth
        wdt = 2 if y < BASE_Y - 3 else 3
        for x in range(lx - wdt, lx + wdt):
            put(x, y, "n1")
    depth[lamp] = 2

    # --- bench (empty, snow on the seat and the backrest)
    bx0, bx1, by = BENCH
    bench = np.zeros((H, W), bool)

    def bput(x, y, col):
        d[y, x] = BASE[col]
        bench[y, x] = True
    for x in range(bx0 + 1, bx1):
        bput(x, by - 19, "n10")                  # snow on backrest
        bput(x, by - 18, "b0")
        bput(x, by - 17, "n1")
        bput(x, by - 14, "b0")
        bput(x, by - 13, "n1")
        for y in (by - 11, by - 10):
            bput(x, y, "n10")                    # snow on the seat
        bput(x, by - 9, "b0")                    # seat front edge
        bput(x, by - 8, "n1")
    for x0 in (bx0 + 3, bx1 - 4):
        for y in range(by - 17, by + 1):
            if y not in (by - 11, by - 10, by - 9):
                bput(x0, y, "n1")
                if y > by - 8:
                    bput(x0 + 1, y, "n1")
    # bumps in the snow line on the seat
    for x in range(bx0 + 2, bx1 - 1, 5):
        bput(x, by - 12, "n10")
        bput(x + 1, by - 12, "n10")
    # shadow under the seat (the lamp is up and to the right)
    depth[bench] = 2

    # --- figure with umbrella, walking away
    fx_, fy_ = FIG
    fig = np.zeros((H, W), bool)
    rows = {fy_ - 20: (-2, 2), fy_ - 19: (-4, 4), fy_ - 18: (-5, 5), fy_ - 17: (-6, 6)}
    for y, (a, b) in rows.items():
        for x in range(fx_ + a, fx_ + b + 1):
            d[y, x] = BASE["n1"]
            fig[y, x] = True
    for x in range(fx_ - 3, fx_ + 4):            # snow on the umbrella
        d[fy_ - 21, x] = BASE["n9"]
        fig[fy_ - 21, x] = True
    for x in (fx_ - 5, fx_ - 4, fx_ + 4, fx_ + 5):
        d[fy_ - 20, x] = BASE["n9"]
        fig[fy_ - 20, x] = True
    body = {fy_ - 16: (-1, 1), fy_ - 15: (-2, 2), fy_ - 14: (-2, 2), fy_ - 13: (-2, 2),
            fy_ - 12: (-2, 2), fy_ - 11: (-2, 3), fy_ - 10: (-3, 3), fy_ - 9: (-3, 3),
            fy_ - 8: (-3, 3), fy_ - 7: (-3, 3), fy_ - 6: (-3, 3)}
    for y, (a, b) in body.items():
        for x in range(fx_ + a, fx_ + b + 1):
            d[y, x] = BASE["n0"]
            fig[y, x] = True
    for y in range(fy_ - 5, fy_ + 1):            # legs, mid-stride
        for x in ((fx_ - 2, fx_ - 1) if y < fy_ - 1 else (fx_ - 2,)) + (fx_ + 1,):
            d[y, x] = BASE["n0"]
            fig[y, x] = True
    d[fy_ - 1, fx_ + 2] = BASE["n0"]
    fig[fy_ - 1, fx_ + 2] = True
    # lamp-facing warm rim: right edge of the umbrella, shoulder and coat
    for y in range(fy_ - 21, fy_ - 4):
        xs = np.nonzero(fig[y])[0]
        if xs.size:
            d[y, xs.max()] = BASE["hh1" if y < fy_ - 12 else "hh0"]
    depth[fig] = 2

    # --- near frame trees: trunks off the edges, limbs arching over the top
    def central(x, y):
        return 66 <= x <= 254 and y >= 58

    near_wood = np.zeros((H, W), bool)
    near_snow = np.zeros((H, W), bool)
    for (tx, ang, bias, seed) in ((-6, 84, -6, 21), (326, 97, 6, 23)):
        r3 = np.random.default_rng(seed)
        segs = []
        # trunk in pieces so limbs leave at several heights
        x, y, a = tx, 334, ang
        for piece in range(7):
            ln = 52
            x1 = x + math.cos(math.radians(a)) * ln
            y1 = y - math.sin(math.radians(a)) * ln
            segs.append((x, y, x1, y1, 16 - piece * 1.3))
            if piece >= 1:
                out = 1 if tx < 0 else -1
                la = 90 - out * r3.uniform(38, 62)
                grow_tree(r3, x1, y1, la, r3.uniform(26, 40), 6 - piece * 0.45, 5, segs,
                          spread=30, shrink=(.66, .82), forbid=central, bias=-out * 8)
            x, y, a = x1, y1, a + r3.uniform(-4, 4)
        w_, s_ = tree_masks(segs, r3, snow_thick=2, keep=0.95)
        near_wood |= w_
        near_snow |= s_
    near_snow &= ~near_wood
    d[near_wood] = BASE["n0"]
    d[near_snow] = BASE["n12"]
    # second (lower) snow row is the shaded side of the cap
    d[near_snow & np.roll(near_snow, 1, 0)] = BASE["n9"]
    # sky-glow rim on the inner edge of trunks (the lit side faces the lamp)
    rim = near_wood & ~np.roll(near_wood, 1, 1) & (xx > 200) & (yy > 60) & (yy < 250)
    rim |= near_wood & ~np.roll(near_wood, -1, 1) & (xx < 120) & (yy > 60) & (yy < 250)
    dist = np.hypot(xx - LAMP[0], yy - LAMP[1])
    d[rim] = np.where(dist[rim] < 120, BASE["n6"], np.where(dist[rim] < 170, BASE["n4"], BASE["n2"]))
    depth[near_wood | near_snow] = 3

    # --- foreground: near-black snow mound framing the bottom, cool 1-px rim,
    # and two soft ridges in front of it (the trail crosses them)
    stalks = np.zeros((H, W), bool)
    bank = np.zeros((H, W), bool)
    for (cx, cy, rx, ry) in ((40, 318, 120, 26), (300, 322, 110, 30), (150, 334, 40, 14)):
        wob = 1.5 * np.sin(xx / 9.0 + cx) + 1.0 * np.sin(xx / 4.3)
        bank |= ((xx - cx) / rx) ** 2 + ((yy - cy - wob) / ry) ** 2 <= 1
    bank &= ~near_wood
    d[bank] = BASE["n1"]
    top = bank & ~np.roll(bank, 1, 0)
    d[top] = BASE["n10"]
    d[bank & np.roll(top, 1, 0)] = BASE["n5"]
    # a few soft drifts in the open snow (crest lit by sky, lee in violet)
    for (cx, cy, rx) in ((96, 258, 30), (244, 266, 36), (205, 284, 22)):
        for x in range(cx - rx, cx + rx + 1):
            u = (x - cx) / rx
            y = int(round(cy - 3 * (1 - u * u)))
            if 0 <= x < W and not bank[y, x] and not near_wood[y, x]:
                d[y, x] = BASE["n10" if abs(u) < 0.7 else "n9"]
                d[y + 1:y + 3 + int(2 * (1 - abs(u))), x] = BASE["v1"]
    depth[bank | stalks] = 3

    # clean orphan pixels in the sky / tree layers (recipes §0)
    from studio.parts._util import remove_orphans
    remove_orphans(c, (0, 0, W, HORIZON + 1), keep=("n12", "n11", "n10", "hh0", "hh1"))
    d = c.data                                   # remove_orphans swaps the array

    # ----------------------------------------------------- lighting
    bay = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
    B = bay[yy % 4, xx % 4]
    # light volume in the falling snow: tall ellipse round the glass + a
    # trapezoid flaring down to the pool; one step only, 2-px Bayer edges
    lx_, ly_ = LAMP
    # the lantern roof blocks the light above: a bell, not a disc
    ry_up = np.where(yy < ly_, 13.0, 34.0)
    e_d = np.hypot((xx - lx_) / np.where(yy < ly_, 16.0, 30.0), (yy - ly_ - 4) / ry_up)
    v_c = np.clip((1 - e_d) * 16 / 2.0 + 0.5, 0, 1)
    tt = np.clip((yy - (ly_ + 7)) / (BASE_Y - ly_ - 7), 0, 1)
    halfw = 6 + 44 * tt
    v_t = np.clip((halfw - np.abs(xx - lx_)) / 2.5 + 0.5, 0, 1) * (yy > ly_ + 7) * (yy < BASE_Y)
    vol_f = np.maximum(v_c, v_t * 0.999)
    vol = vol_f > B
    vmask = vol & (depth <= 2) & ~lamp & ~ground & ~mid_wood
    d[vmask] = nshift_lut(1)[d[vmask]]
    # tight warm glow hugging the glass (r <= 9, taller than wide)
    glow = (np.hypot((xx - lx_) / 7.5, (yy - ly_) / 9.0) < 1 + (B - 0.5) * 0.25) & ~lamp
    d[glow] = lit_lut(2, 0.06, cap="w1")[d[glow]]
    halo_f = np.where(glow, 1.0, np.where(vol, 0.45, 0.0))
    halo_k = np.where(glow, 3, np.where(vol, 1, 0)).astype(np.int16)

    # lit pool: warped rings (noise lobes per ring), Bayer sides, hard front
    px0, py0 = POOL
    dxp, dyp = xx - px0, (yy - py0) / 0.17
    dist = np.hypot(dxp, dyp)
    th = np.arctan2(dyp, dxp)
    rr = np.random.default_rng(77)
    level = np.zeros((H, W), np.int16)
    for R in (82, 63, 45, 27, 9):
        n1, n2 = rr.integers(6, 11), rr.integers(3, 6)
        rk = R * (1 + 0.08 * np.sin(n1 * th + rr.uniform(0, 6.3))
                  + 0.05 * np.sin(n2 * th + rr.uniform(0, 6.3)))
        soft = np.where(dyp > 0, 0.0, 3.0 / R)
        level += (dist / rk < 1 + (B - 0.5) * soft).astype(np.int16)
    level = np.where(level > 0, level + (shade > 0) - (shade < 0) - dent, 0)
    # bench shadow: parallelogram cast left-down from the seat, plus under-seat
    sh_y = yy - by
    cast = (sh_y >= -7) & (sh_y <= 6) & (xx >= bx0 - np.maximum(sh_y, 0) * 1.1) \
        & (xx <= bx1 - 4 - np.maximum(sh_y, 0) * 1.1)
    shadow = cast & ~bench
    level = np.where(shadow, level - 2, level)
    level = np.clip(level, 0, 5)
    pool_cols = [None, None, BASE["w0"], BASE["w1"], BASE["w2"], BASE["w3"]]
    pm = ground & ~lamp & ~fig & ~bench & (level > 0)
    up1 = nshift_lut(1)
    lit_px = np.where(level == 1, up1[d], np.array([0, 0] + pool_cols[2:])[level])
    d[pm] = lit_px[pm]
    pool_f = level / 5.0
    # up-facing snow on the bench catches the lamp strongly
    bsnow = bench & (d == BASE["n10"])
    top_f = np.clip(radial(W, H, LAMP[0], BASE_Y - 10, 64, "linear") * 1.2, 0, 1)
    apply_field(c, top_f, ramp_map(3, 0.12), 3, dither="bayer4", soft=0.3, mask=bsnow)
    # spill on objects standing near the lamp (bench, plinth, figure, trunks)
    spill_f = radial(W, H, LAMP[0], LAMP[1] + 40, 74, "quad")
    trunks = mid_wood & (yy > 186)
    obj = ((bench & ~bsnow) | (lamp & (yy > BASE_Y - 8)) | fig | trunks) & (depth == 2)
    apply_field(c, spill_f, ramp_map(3, 0.07), 3, dither="bayer4", soft=0.5, mask=obj)

    core = (np.hypot(xx - lx_, yy - ly_) < 20) | ((np.abs(xx - lx_) < halfw * 0.55) & (v_t > 0.5))
    cone_f = np.where(vol, np.where(core, np.clip(1 - np.hypot(xx - lx_, yy - ly_) / 120, 0.4, 1),
                                    0.2), 0.0)
    return dict(canvas=c, depth=depth, halo_k=halo_k, cone_f=cone_f, ground=ground, lamp=lamp,
                fig=fig, bench=bench, pool_f=pool_f)


# ---------------------------------------------------- animation: snow + glints
FLAKE_LAYERS = (   # name, chains, speeds (px/frame), path wavelength, sway amp, lift steps
    ("far", 300, (1 / 3, 1 / 2, 2 / 3), 24, 1, 5, 1),
    ("mid", 300, (1.0,), 32, 1, 7, 2),
    ("near", 90, (2.0,), 24, 1, 10, 3),
    ("lit", 45, (1 / 2, 1.0, 1.0), 20, 1, 0, 2),     # only visible inside the lamp light
)


def flakes(seed=7):
    """Chains of flakes: chain c, flake m at y = y0 + m*D (+ v*f), D = v*NF,
    so the set maps onto itself after one loop. Sway is a function of y
    (a fixed wobble path), so the loop stays seamless."""
    r = np.random.default_rng(seed)
    out = []
    for name, n, speeds, lam, amp, lift, maxdepth in FLAKE_LAYERS:
        for _ in range(n):
            v = float(r.choice(speeds))
            D = v * NF
            k = int(math.ceil((H + 8) / D))
            x0 = r.uniform(0, W) if name != "lit" else LAMP[0] + r.normal(0, 22)
            out.append(dict(layer=name, x=x0, y0=r.uniform(0, D), v=v, D=D,
                            span=k * D, lam=lam * r.uniform(0.8, 1.25), ph=r.uniform(0, 6.283),
                            amp=amp, lift=lift, maxdepth=maxdepth))
    return out


def make_glints(S, seed=5):
    """Colour-cycled glints on lit snow: one range per background colour,
    [bg]*(n-1) + [bright]; n differs per range so they never sync."""
    c = S["canvas"]
    r = np.random.default_rng(seed)
    ok = S["ground"] & (S["pool_f"] > 0.1)
    ys, xs = np.nonzero(ok)
    pick = r.choice(len(ys), 46, replace=False)
    bright = {"w0": "w2", "w1": "w3", "w2": "w3", "n10": "n13", "n11": "n14",
              "n9": "n12", "n12": "n14"}
    lens = [8, 12, 16, 12, 8, 16, 12, 8, 16]
    groups = {}
    for i in pick:
        y, x = ys[i], xs[i]
        nm = BASE.names[c.data[y, x]]
        if nm in bright:
            groups.setdefault(nm, []).append((y, x))
    ranges = {}
    for j, nm in enumerate(sorted(groups)):
        n = lens[j % len(lens)]
        ranges["g_" + nm] = [nm] * (n - 1) + [bright[nm]]
    pal, slots = add_cycle_slots(BASE, ranges)
    specs = []
    data = c.data.copy()
    for key, (lo, hi) in slots.items():
        n = hi - lo + 1
        for (y, x) in groups[key[2:]]:
            data[y, x] = lo + int(r.integers(0, n))
        specs.append(CycleSpec.slots((lo, hi), n * (1 if n <= 8 else 1)))
    check_loop(specs, NF)
    cyc = Canvas(W, H, pal)
    cyc.data = data
    return cyc, specs


def renderer(S):
    base = S["canvas"].data
    depth = S["depth"]
    halo_k = S["halo_k"]
    cyc, specs = make_glints(S)
    pal = cyc.palette
    air = ramp_map(3, 0.06, cap="w2")
    luts = {L[0]: nshift_lut(L[5]) for L in FLAKE_LAYERS if L[0] != "lit"}
    shade_near = nshift_lut(7)
    cone_f = S["cone_f"]
    lit_cols = [BASE["n12"], BASE["f0"], BASE["w3"]]
    fl = flakes()

    def colour(lut, y, x):
        i = lut[base[y, x]]
        k = halo_k[y, x]
        return lit_cols[min(2, int(k))] if k > 0 else i

    def frame(f):
        out = apply_cycles(cyc, specs, f)
        dd = out.data
        for q in fl:
            for m in range(int(round(q["span"] / q["D"]))):
                y = int(math.floor((q["y0"] + m * q["D"] + q["v"] * f) % q["span"])) - 4
                x = int(round(q["x"] + q["amp"] * math.sin(2 * math.pi * y / q["lam"] + q["ph"]))) % W
                if not (0 <= y < H):
                    continue
                if q["layer"] == "near":
                    for (oy, ox, lut) in ((0, 0, luts["near"]), (0, 1, shade_near),
                                          (1, 0, shade_near), (1, 1, shade_near)):
                        yy_, xx_ = y + oy, (x + ox) % W
                        if yy_ < H:
                            dd[yy_, xx_] = colour(lut, yy_, xx_)
                elif q["layer"] == "lit":
                    cf = cone_f[y, x]
                    if cf > 0 and depth[y, x] <= 2 and not S["lamp"][y, x]:
                        dd[y, x] = lit_cols[0 if cf < 0.3 else 1 if cf < 0.75 else 2]
                elif depth[y, x] <= q["maxdepth"]:
                    dd[y, x] = colour(luts[q["layer"]], y, x)
        return out
    return frame, pal


# -------------------------------------------------------------- measuring
def _lab_of(canvas):
    return canvas.palette.lab[canvas.data]


def measure(canvas, label=""):
    lab = _lab_of(canvas).reshape(-1, 3)
    L = lab[:, 0]
    C = np.hypot(lab[:, 1], lab[:, 2])
    h = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    n = L.size
    rgb = canvas.palette.rgb[canvas.data].reshape(-1, 3)
    _, cnt = np.unique(rgb, axis=0, return_counts=True)
    cols_all, cols_02 = len(cnt), int((cnt >= 0.002 * n).sum())
    warm = (h >= 20) & (h <= 110)
    acc = warm & ((C >= 0.10) | (L >= 0.85))
    # dominant family: best 90 deg window, chroma-weighted
    hist = np.bincount(h.astype(int) % 360, weights=C, minlength=360)
    ext = np.concatenate([hist, hist])
    win = np.array([ext[i:i + 90].sum() for i in range(360)])
    fam = win.max() / max(hist.sum(), 1e-9)
    famh = int(win.argmax() + 45) % 360
    bgL = np.median(L)
    r = dict(colors=f"{cols_02} (>=0.2%) / {cols_all} used",
             L_lt_25=f"{(L < .25).mean():.1%}", L_lt_40=f"{(L < .40).mean():.1%}",
             L_gt_75=f"{(L > .75).mean():.2%}",
             L_p05_med_p99=f"{np.percentile(L, 5):.2f} / {np.median(L):.2f} / {np.percentile(L, 99):.2f}",
             L_min=f"{L.min():.3f}",
             C_mean_dark_light=f"{C.mean():.3f} / {C[L < .35].mean():.3f} / "
                               f"{C[L >= .35].mean() if (L >= .35).any() else 0:.3f}",
             C_gt_12=f"{(C > .12).mean():.1%}",
             accent=f"{acc.mean():.2%} area, C {C[acc].mean():.3f}, L {L[acc].mean():.2f}, "
                    f"dL vs median {L[acc].mean() - bgL:+.2f}",
             warm_family=f"{(warm & (C > 0.03)).mean():.1%}",
             hue_family=f"{fam:.2f} (90deg window centred h{famh})")
    if label:
        print(f"[{label}]")
        for k, v in r.items():
            print(f"  {k:18s} {v}")
    return r


def crops(canvas):
    return {"master": canvas, "16x9": canvas.crop(0, 70, 320, 180),
            "9x16": canvas.crop(70, 0, 180, 320)}


def motion_stats(frames):
    ch = [float((frames[i].data != frames[(i + 1) % len(frames)].data).mean())
          for i in range(len(frames))]
    return np.mean(ch), np.max(ch)


def phone_view(canvas, path):
    """What a phone shows: 16:9 crop at 1080 px wide (x3.375 -> nearest x3)
    and a 1/4 squint thumbnail side by side."""
    im = canvas.to_image(1).convert("RGB")
    a = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    t = im.resize((im.width // 4, im.height // 4), Image.BOX).resize((im.width // 2, im.height // 2),
                                                                     Image.NEAREST)
    out = Image.new("RGB", (a.width + t.width + 8, a.height), (40, 40, 46))
    out.paste(a, (0, 0))
    out.paste(t, (a.width + 8, 0))
    out.save(path)


def main(final=False, stage="v1"):
    WIP.mkdir(exist_ok=True)
    S = build()
    still = S["canvas"]
    frame, pal = renderer(S)
    f0 = frame(0)
    save_png(f0, WIP / f"{stage}_master_x2.png", 2)
    for k, cv in crops(f0).items():
        save_png(cv, WIP / f"{stage}_{k}_x3.png", 3)
    phone_view(crops(f0)["16x9"], WIP / f"{stage}_phone16x9.png")
    for k, cv in crops(f0).items():
        measure(cv, k)
    if final or "--frames" in sys.argv:
        frames = [frame(i) for i in range(NF)]
        mean_c, max_c = motion_stats(frames)
        seam = loop_seam_score(frames)
        print(f"  motion: mean {mean_c:.2%} max {max_c:.2%} px/frame, seam {seam:.3f}")
        if final:
            write_final(frames, S, (mean_c, max_c, seam))
    return S


def write_final(frames, S, mot):
    from studio.review import review, review_sheet
    FINAL.mkdir(exist_ok=True)
    f0 = frames[0]
    save_png(f0, FINAL / "master.png", 1)
    cr = crops(f0)
    save_png(cr["16x9"], FINAL / "16x9.png", 6)
    save_png(cr["9x16"], FINAL / "9x16.png", 6)
    clip = [fr.crop(0, 70, 320, 180) for fr in frames]
    save_mp4(clip, FINAL / "loop_16x9.mp4", fps=FPS, scale=6)
    lines = ["snow-lamp v1 — studio.review + reference-study §2 numbers", ""]
    rep = review(clip, "scene", max_colors=40,
                 focal=(LAMP[0] - 6, LAMP[1] - 70 - 12, 13, 24), text=[(110, 78, 100, 22)],
                 mask=np.ones((180, 320), bool) & False)
    lines.append("studio.review (16:9 loop, kind=scene, max_colors=40):")
    lines.append(str(rep))
    lines.append("")
    for k, cv in cr.items():
        r = measure(cv)
        lines.append(f"[{k}]")
        lines += [f"  {a:18s} {b}" for a, b in r.items()]
    lines.append(f"  motion (16:9): mean {mot[0]:.2%}, max {mot[1]:.2%} px changed per frame; "
                 f"loop seam {mot[2]:.3f}")
    (FINAL / "review.txt").write_text("\n".join(lines) + "\n")
    review_sheet(cr["16x9"], WIP / "review_sheet.png", report=rep)
    print("\n".join(lines))


if __name__ == "__main__":
    stage = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--stage=")), "v1")
    main(final="--final" in sys.argv, stage=stage)
