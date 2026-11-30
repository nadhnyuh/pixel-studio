"""Cloud sea at golden hour: jagged peaks piercing a sea of clouds, a low sun
half-hidden behind the far cloud horizon, a dark pine ridge with a tiny
traveller. Square 320x320 world; 16:9 = rows 70-249, 9:16 = cols 70-249.

Run from the repo root:  python3 works/2026-11-30-cloud-sea/scene.py [stage]
stages: value | still | all (default all)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from studio.canvas import TRANSPARENT, Canvas  # noqa: E402
from studio.palette import Palette, _gamut_fit, oklab_to_srgb, rgb_to_hex  # noqa: E402

N = 320                     # square master
CROP = 70                   # 16:9 rows / 9:16 cols start
WIP = HERE / "wip"
OUT = HERE / "out"
FINAL = HERE / "final"


# ---------------------------------------------------------------------------
# value thumbnail (stage 1): 80x80, 6 greys, big masses only
# ---------------------------------------------------------------------------
def value_study():
    g = Image.new("L", (80, 80))
    px = np.zeros((80, 80), np.uint8)
    yy, xx = np.mgrid[0:80, 0:80]
    # sky: dark top -> bright glow at horizon around the sun
    sx, sy = 52, 36
    px[:] = np.clip(70 + (yy * 2.2) + 60 * np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / 300), 0, 235)
    # far peaks (hazy, mid-light)
    far = 37 - np.maximum(0, 14 - np.abs(xx - 24) * 0.9) - np.maximum(0, 7 - np.abs(xx - 68) * 0.8)
    px[(yy > far) & (yy < 38)] = 165
    # cloud sea, darker toward viewer
    for y0, v in ((37, 175), (41, 150), (46, 130), (53, 112), (62, 98)):
        px[yy >= y0] = v
    px[(np.hypot(xx - sx, yy - sy) < 3)] = 255
    # mid ridges (violet) piercing
    mid = 44 - np.maximum(0, 9 - np.abs(xx - 8) * 0.6) - np.maximum(0, 7 - np.abs(xx - 74) * 0.7)
    px[(yy > mid) & (yy < 47) & ((xx < 22) | (xx > 64))] = 110
    # near ridge, near-black, diagonal from left + right wing
    near_l = 50 + xx * 0.32
    near_r = 52 + (80 - xx) * 0.45
    px[(yy > near_l) & (xx < 60)] = 35
    px[(yy > near_r) & (xx > 58)] = 55
    g = Image.fromarray(px)
    WIP.mkdir(exist_ok=True)
    big = g.resize((320, 320), Image.NEAREST)
    # mark crops
    from PIL import ImageDraw
    big = big.convert("RGB")
    d = ImageDraw.Draw(big)
    d.rectangle((0, 70, 319, 249), outline=(255, 60, 60))
    d.rectangle((70, 0, 249, 319), outline=(60, 160, 255))
    d.rectangle((70, 70, 249, 249), outline=(255, 255, 0))
    big.resize((640, 640), Image.NEAREST).save(WIP / "01_value_thumb.png")



# ---------------------------------------------------------------------------
# palette: OKLCh recipes (reference-study §4 recipe 5, hue-shifted ramps)
# ---------------------------------------------------------------------------
LCH = [
    # sky, top -> horizon (violet -> mauve -> rose -> peach -> gold)
    ("s0", .26, .055, 288), ("s1", .30, .065, 292), ("s2", .35, .075, 298),
    ("s3", .41, .085, 306), ("s4", .445, .088, 312), ("s5", .48, .09, 318), ("s6", .55, .09, 332),
    ("s7", .59, .088, 339), ("s8", .63, .085, 346), ("s9", .71, .08, 2), ("s10", .79, .08, 30),
    ("s11", .86, .075, 58), ("s12", .92, .06, 80),
    # sun (the single accent family)
    ("sun_rim", .80, .16, 68), ("sun_body", .88, .12, 78), ("sun_core", .97, .045, 95),
    # cloud ramp, shared by every cloud row and the mid peaks (reuse = unity)
    ("c0", .32, .06, 294), ("c1", .37, .065, 300), ("c2", .42, .07, 308),
    ("c3", .47, .075, 316), ("c4", .52, .078, 325), ("c5", .57, .08, 334),
    ("c6", .62, .08, 345), ("c7", .68, .08, 358), ("c8", .74, .075, 14),
    ("w0", .72, .09, 30), ("w1", .81, .09, 38),
    # far peaks
    ("fp_dk", .41, .055, 300), ("fp_sh", .46, .06, 306), ("fp_lit", .56, .07, 334),
    ("fp_snow", .62, .072, 348), ("fp_rim", .77, .09, 42),
    # near ridge silhouettes
    ("n0", .13, .03, 285), ("n1", .17, .04, 290), ("n2", .21, .045, 296),
]


def lch_hex(L, C, h):
    return rgb_to_hex(np.clip(np.round(oklab_to_srgb(_gamut_fit(L, C, h))), 0, 255).astype(int))


def build_palette():
    names = [n for n, *_ in LCH]
    cols = [lch_hex(L, C, h) for _, L, C, h in LCH]
    return Palette("cloud-sea", cols, names, {"source": "original, OKLCh recipe"})


PAL = build_palette()
I = {n: PAL.index(n) for n in PAL.names}
SKY = [I[f"s{k}"] for k in range(13)]
CLD = [I[f"c{k}"] for k in range(9)] + [I["w1"]]

SUN = (206, 145, 10)          # cx, cy, r
HORIZON = 150


def rng(seed):
    return np.random.default_rng(seed)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
STRIPE = np.array([0.72, 0.28, 0.5, 0.88])   # row thresholds: 2-4 px steps with 1 px stripes


def quant_rows(field, levels, sharp=2.6):
    """Quantise a continuous level field with horizontal-stripe transitions
    (reference-study §3: hard bands, 1 px stripes, no checker)."""
    base = np.floor(field)
    frac = np.clip((field - base - 0.5) * sharp + 0.5, 0, 1)
    yy = np.arange(field.shape[0])[:, None]
    up = frac > STRIPE[yy % 4]
    k = np.clip(base + up, 0, len(levels) - 1).astype(int)
    return np.asarray(levels)[k]


def ridge_profile(x0, x1, pts, rough, seed, step_limit=None):
    """Polyline control points + midpoint displacement -> int top y per column."""
    g = rng(seed)
    xs = np.arange(x0, x1)
    px, py = zip(*pts)
    base = np.interp(xs, px, py)
    # midpoint displacement noise on a power-of-two grid
    n = 1
    while n < len(xs):
        n *= 2
    noise = np.zeros(n + 1)
    amp = rough * min(n, 256) / 12
    seg = n
    while seg > 1:
        for a in range(0, n, seg):
            m = a + seg // 2
            noise[m] = (noise[a] + noise[a + seg]) / 2 + g.uniform(-amp, amp)
        seg //= 2
        amp *= 0.66
    top = base + noise[:len(xs)]
    return np.round(top).astype(int)


def crags(top, seed, n=10, hmax=5, wmax=7, zone=None):
    """Sharp rock teeth / notches on a ridge line (jagged, not lumpy)."""
    g = rng(seed)
    top = top.copy()
    L = len(top)
    for _ in range(n):
        i = int(g.integers(2, L - 2)) if zone is None else int(g.integers(*zone))
        hgt = int(g.integers(2, hmax + 1)) * (1 if g.random() < 0.7 else -1)
        wl, wr = int(g.integers(1, wmax)), int(g.integers(1, wmax))
        for j in range(-wl, wr + 1):
            k = i + j
            if 0 <= k < L:
                f = 1 - (abs(j) / (wl + 1) if j < 0 else j / (wr + 1))
                top[k] = min(top[k], top[i] - int(round(hgt * f))) if hgt > 0 else max(top[k], top[i] + int(round(-hgt * f)))
    return top


def ribs(c, x0, top, base_y, n, seed, on_sh, on_lit, shcol, litcol, k=1.1):
    """Rock ribs / couloirs: fall lines from the ridge, 1 px, short, low contrast."""
    g = rng(seed)
    d = c.data
    for _ in range(n):
        i = int(g.integers(3, len(top) - 3))
        x, y = x0 + i, top[i] + int(g.integers(2, 6))
        length = int(g.integers(6, 22))
        dirx = 1 if g.random() < 0.5 else -1
        fx = float(x)
        for s_ in range(length):
            yy = y + s_
            fx += dirx * (1 / k) * g.uniform(0.3, 0.9)
            xx = int(round(fx))
            if not (0 <= xx < N and 0 <= yy < base_y - 4):
                break
            v = d[yy, xx]
            if v == PAL.index(on_sh):
                d[yy, xx] = PAL.index(shcol)
            elif v == PAL.index(on_lit):
                d[yy, xx] = PAL.index(litcol)
            else:
                break


def despeckle(data, keep=()):
    """Orphan pixels (no same-colour 8-neighbour) take their neighbours'
    majority colour (craft rule: clusters, no lone pixels)."""
    from studio.convert import orphan_mask
    m = orphan_mask(data)
    if keep:
        m &= ~np.isin(data, list(keep))
    ys, xs = np.nonzero(m)
    H, W = data.shape
    src = data.copy()
    for y, x in zip(ys, xs):
        nb = [src[j, i] for j in range(max(y - 1, 0), min(y + 2, H)) for i in range(max(x - 1, 0), min(x + 2, W))
              if (j, i) != (y, x) and src[j, i] != TRANSPARENT]
        if nb:
            v, n = np.unique(nb, return_counts=True)
            data[y, x] = v[np.argmax(n)]
    return int(m.sum())


def fill_below(shape_hw, x0, top):
    h, w = shape_hw
    m = np.zeros((h, w), bool)
    yy = np.arange(h)[:, None]
    for i, t in enumerate(top):
        x = x0 + i
        if 0 <= x < w:
            m[max(t, 0):, x] = True
    return m


def paint(c, mask, idx):
    c.data[mask] = idx


# ---------------------------------------------------------------------------
# layers
# ---------------------------------------------------------------------------
def sky_layer():
    c = Canvas(N, N, PAL, fill=SKY[0])
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    sx, sy, _ = SUN
    g = rng(5)
    jit = np.zeros(N)
    x = 0
    while x < N:                                     # ragged band edges: 3-9 px runs, +-1-2 rows
        run = int(g.integers(3, 10))
        jit[x:x + run] = g.choice([-2, -1, 0, 0, 1, 1, 2])
        x += run
    yj = yy + jit[None, :]
    v = 0.6 + 2.6 * (np.clip(yj, 0, 115) / 115) ** 2 + 5.6 * np.clip((yj - 115) / 35, 0, 1.1) ** 1.2
    d2 = ((xx - sx) / 2.6) ** 2 + ((yy - sy) / 0.55) ** 2
    v += 3.2 * np.exp(-d2 / (2 * 26 ** 2))          # warm glow around the sun
    v += 1.4 * np.exp(-((yy - HORIZON) / 9) ** 2)   # bright rim of the world at the horizon
    c.data[:] = quant_rows(np.minimum(v, 10.4), SKY[:11], sharp=8.0)
    return c


def sun_layer(c):
    return c


def sun_disk(c):
    """Core + solid halo bands, each band darker than the one inside it
    (recipes §1); no outline ring. Drawn over the streaks."""
    sx, sy, r = SUN
    yy, xx = np.mgrid[0:N, 0:N]
    d = np.hypot(xx - sx, (yy - sy) * 1.08)
    sky = d > r + 0.3
    c.data[(d <= r + 3.4) & (c.data != I["c3"])] = I["sun_rim"]       # amber band (accent)
    c.data[d <= r + 0.3] = I["sun_body"]
    c.data[d <= r - 2.3] = I["sun_core"]
    # one thin tapered streak across the lower disk, >= .15 L darker than the disk
    for x in range(sx - 7, sx + 8):
        c.px(x, sy + 3, "c7")
    for x in range(sx - 4, sx + 5):
        c.px(x, sy + 4, "c7")


def cirrus(c):
    sx, sy, r = SUN
    # high cirrus: long thin streaks, pink undersides (quiet, low contrast)
    g = rng(8)
    for (y, xa, xb, col) in ((30, 120, 300, "s2"), (52, 0, 150, "s2")):
        x = xa + int(g.integers(0, 8))
        while x < xb:
            run = int(g.integers(4, 15))
            dy = int(g.integers(-1, 2))
            for k in range(run):
                if 0 <= x + k < N:
                    c.px(x + k, y + dy, col)
            if run >= 7:                           # 2nd row, 1 px shorter each end (tapered)
                for k in range(2, run - 2):
                    c.px(x + k, y + dy + 1, col)
            x += run + int(g.integers(4, 22))
    # thin altostratus streaks crossing / near the sun (lit undersides)
    g = rng(7)
    for (y, xa, xb, col, under) in ((143, 160, 250, "c3", "c3"),
                                    (127, 126, 186, "s6", "s9"),
                                    (121, 236, 300, "s5", "s8")):
        x = xa
        while x < xb:
            run = int(g.integers(5, 16))
            dy = int(g.integers(0, 2)) if x > xa else 0
            for k in range(run):
                xx_ = x + k
                if xx_ >= xb:
                    break
                taper = min(xx_ - xa, xb - xx_)
                c.px(xx_, y + dy, col)
                if taper > 6 and abs(xx_ - sx) < 40:
                    c.px(xx_, y + dy + 1, under if abs(xx_ - sx) < r + 4 else col)
            x += run + int(g.integers(0, 4))
    return c


def cone_owner(x0, top, h, k):
    """For every pixel: the ridge column whose 'cone' (slope k) bounds it -
    a 1D distance transform that turns a ridge line into faces and spurs."""
    xs = np.arange(x0, x0 + len(top))
    W = N
    owner = np.full((h, W), -10 ** 6, int)
    cols = np.arange(W)
    lo, hi = max(x0, 0), min(x0 + len(top), W)
    env = top[None, :] + k * np.abs(cols[lo:hi, None] - xs[None, :])     # (x, x')
    own = xs[np.argmin(env, axis=1)]
    owner[:, lo:hi] = own[None, :]
    return owner


def peak_shading(c, x0, top, base_y, cols, seed, snow_depth, k=1.15, haze_rows=6, light=1):
    """Fill a range below `top`: faces right of their owning ridge point face
    the sun (lit), others are shadow; spur edges get a 1 px light line;
    snow caps; haze stripes toward the cloud surface."""
    g = rng(seed)
    h, w = c.data.shape
    xs = np.arange(x0, x0 + len(top))
    # smooth slope for pixels right under their own ridge point
    sm = np.convolve(np.pad(top.astype(float), 3, mode="edge"), np.ones(7) / 7, "valid")
    slope = np.gradient(sm)
    owner = cone_owner(x0, top, h, k)[0]
    lit_col = np.zeros(w, bool)
    for x in range(max(x0, 0), min(x0 + len(top), w)):
        o = owner[x]
        lit_col[x] = (o < x) if light > 0 else (o > x)
        if o == x:
            lit_col[x] = slope[x - x0] * light > 0
    # owner is per column only (cones are vertical-invariant); add depth so
    # faces bend: deeper pixels take owners further away -> diagonal spurs
    for x in range(max(x0, 0), min(x0 + len(top), w)):
        t = top[x - x0]
        for y in range(max(t, 0), min(base_y, h)):
            depth = y - t
            # sample the lit state up-slope along the fall line
            xa = int(np.clip(x - depth * 0.45, x0, x0 + len(top) - 1))
            xb = int(np.clip(x + depth * 0.45, x0, x0 + len(top) - 1))
            lit = lit_col[min(max(int(round(x - depth * 0.6)), 0), w - 1)] if depth >= 2 else lit_col[x]
            snowy = depth < snow_depth[x - x0]
            if snowy:
                col = cols["snow"] if lit else cols["snow_sh"]
            else:
                col = cols["lit"] if lit else cols["sh"]
            hz = base_y - y
            if hz < haze_rows and STRIPE[y % 4] > (hz / haze_rows) ** 0.8:
                col = cols["haze"]
            c.data[y, x] = PAL.index(col)
    # spur edges: shadow->lit boundary gets the dark accent line on the shadow side
    if cols.get("dk"):
        d = c.data
        L = PAL.lab[:, 0]
        m = np.zeros_like(d, bool)
        sh, li = PAL.index(cols["sh"]), PAL.index(cols["lit"])
        m[:, :-1] = (d[:, :-1] == sh) & (d[:, 1:] == li)
        rows = np.arange(h)[:, None]
        m &= (rows % 3 != 0)
        d[m] = PAL.index(cols["dk"])
    return c


def snow_line(x0, x1, cx, depth, fall, seed):
    """Snow depth per column: big at the summit, ragged but smooth (no comb)."""
    g = rng(seed)
    xs = np.arange(x0, x1)
    base = np.clip(depth - np.abs(xs - cx) * fall, 1.5, depth)
    wob = np.convolve(g.uniform(-3, 3, len(xs) + 6), np.ones(4) / 4, "same")[3:3 + len(xs)]
    teeth = (g.random(len(xs)) < 0.18) * g.integers(1, 4, len(xs))
    return base + wob + teeth


def very_far(c):
    """Sixth plane: low hazy summits on the horizon, one flat colour."""
    for x0, pts, seed in ((140, [(140, 151), (156, 143), (170, 146), (184, 140), (196, 147), (210, 151)], 51),
                          (228, [(228, 151), (236, 146), (246, 149)], 52)):
        top = ridge_profile(x0, pts[-1][0], pts, 0.35, seed)
        m = fill_below(c.data.shape, x0, top) & (np.arange(N)[:, None] <= HORIZON + 1)
        c.data[m & (c.data != I["sun_core"]) & (c.data != I["sun_body"])] = I["s9"]


def far_peaks(c):
    very_far(c)
    top_l = ridge_profile(-4, 184, [(-4, 128), (16, 118), (34, 112), (50, 102), (62, 96), (74, 86),
                                    (84, 80), (92, 72), (100, 82), (108, 90), (116, 104), (124, 110),
                                    (134, 106), (142, 113), (152, 126), (166, 138), (184, 151)], 0.7, 3)
    top_l = np.round(HORIZON - (HORIZON - top_l) * 0.64).astype(int)      # summit ~y 100: sky above, text zone free
    top_r = ridge_profile(232, 324, [(232, 152), (244, 142), (254, 137), (262, 131), (268, 126),
                                     (276, 133), (286, 137), (296, 132), (306, 138), (324, 144)], 0.5, 5)
    cols = dict(sh="fp_sh", lit="fp_lit", snow="fp_snow", snow_sh="c4", dk="fp_dk", haze="s8")
    top_l = crags(top_l, 61, n=14, hmax=5, wmax=5)
    top_r = crags(top_r, 62, n=6, hmax=4, wmax=4)
    snow_l = snow_line(-4, 184, 92, 17, 0.2, 11)
    snow_r = snow_line(232, 324, 268, 8, 0.2, 12)
    peak_shading(c, -4, top_l, HORIZON + 2, cols, 21, snow_l, k=1.1, haze_rows=10)
    peak_shading(c, 232, top_r, HORIZON + 2, cols, 22, snow_r, k=1.1, haze_rows=8)
    for x0_, tp in ((-4, top_l), (232, top_r)):
        for i, t in enumerate(tp):
            x = x0_ + i
            if 0 <= x < N and 0 <= t < N and c.data[t, x] in (I["fp_snow"], I["fp_lit"]) \
                    and i + 1 < len(tp) and tp[i + 1] >= t:
                c.data[t, x] = I["fp_rim"]
    ribs(c, -4, top_l, HORIZON, 26, 71, "fp_sh", "fp_lit", "fp_dk", "fp_sh")
    ribs(c, -4, top_l, HORIZON, 8, 72, "c4", "fp_snow", "fp_sh", "c4")
    ribs(c, 232, top_r, HORIZON, 10, 73, "fp_sh", "fp_lit", "fp_dk", "fp_sh")
    return c


def mid_peaks(c):
    top_l = ridge_profile(-4, 92, [(-4, 160), (10, 150), (22, 140), (30, 134), (38, 141), (50, 150),
                                    (62, 166), (74, 182), (92, 200)], 0.7, 8)
    top_r = ridge_profile(244, 324, [(244, 190), (262, 172), (276, 160), (286, 150), (294, 146),
                                     (304, 156), (316, 160), (324, 166)], 0.7, 9)
    cols = dict(sh="c0", lit="c2", snow="c4", snow_sh="c1", dk=None, haze="c3")
    top_l = crags(top_l, 63, n=8, hmax=4, wmax=4)
    top_r = crags(top_r, 64, n=6, hmax=4, wmax=4)
    sn_l = snow_line(-4, 92, 30, 11, 0.2, 13)
    sn_r = snow_line(244, 324, 294, 10, 0.2, 14)
    peak_shading(c, -4, top_l, 192, cols, 31, sn_l, k=1.2, haze_rows=12)
    peak_shading(c, 244, top_r, 192, cols, 32, sn_r, k=1.2, haze_rows=12)
    ribs(c, -4, top_l, 180, 6, 74, "c0", "c2", "c1", "c1")
    ribs(c, 244, top_r, 180, 5, 75, "c0", "c2", "c1", "c1")
    return c


# ---- cloud sea ------------------------------------------------------------
TOWERS = {5: [(58, 14)], 3: [(262, 10)], 7: [(236, 15)]}   # row -> [(x, r)] cumulus congestus
# (centre line y, r range, tone base into CLD, ping-pong amplitude px, seed)
ROWS = [
    (152, (2, 4), 6, 1, 101), (156, (3, 5), 5, 1, 102), (161, (3, 6), 5, 2, 103),
    (167, (4, 7), 4, 2, 104), (175, (5, 9), 4, 2, 105), (185, (6, 11), 3, 3, 106),
    (198, (8, 13), 3, 3, 107), (214, (9, 15), 2, 4, 108), (234, (11, 18), 2, 4, 109),
    (258, (13, 21), 1, 5, 110), (290, (16, 26), 0, 6, 111), (320, (18, 28), 0, 6, 112),
]
MARGIN = 10


def cloud_row(yc, rr, base, seed, towers=()):
    """Strip (N + 2*MARGIN wide) of cumulus tops on a transparent canvas.
    Billow clusters alternate with flat stratus stretches (rest areas);
    puffs are flattened ellipses (seen from above at a low angle)."""
    W = N + 2 * MARGIN
    c = Canvas(W, N, PAL)
    g = rng(seed)
    sx, sy, _ = SUN
    near = 1 - base / 6                     # 0 far .. 1 near
    flat_y = 0.55 + 0.25 * near             # ry / rx
    # low-frequency billow amount along the row
    ph = g.uniform(0, 6.3, 3)
    xs_ = np.arange(W)
    bill = 0.5 + 0.3 * np.sin(xs_ / 37 + ph[0]) + 0.2 * np.sin(xs_ / 13.5 + ph[1])
    puffs = []
    x = -rr[1]
    while x < W + rr[1]:
        b_ = bill[int(np.clip(x, 0, W - 1))]
        if b_ < 0.38 and base > 0:          # stratus: low, wide, few bumps
            r = max(2, int(rr[0] * 0.8))
            puffs.append((x, yc + max(1, r // 2), r * 2.2, max(2.0, r * 0.6), g.random() * 0.5, None))
            x += int(r * g.uniform(2.5, 4))
            continue
        r = int(np.clip(rr[0] + (rr[1] - rr[0]) * (b_ - 0.3) * 1.4 + g.integers(-1, 2), rr[0], rr[1]))
        cy = yc + int(g.integers(-1, 2)) * max(1, r // 5)
        rx, ry = r * 1.2, r * flat_y * 1.2
        puffs.append((x, cy, rx, ry, 0.5 + g.random(), False))
        if r >= 5 and b_ > 0.55:   # cauliflower shoulders, in front
            for _ in range(int(g.integers(1, 3))):
                r2 = max(2, r * g.uniform(0.45, 0.65))
                ox = int(g.uniform(-0.7, 0.7) * rx)
                puffs.append((x + ox, cy - int(ry * g.uniform(0.3, 0.55)) + int(r2 * flat_y * 0.6),
                              r2 * 1.2, r2 * flat_y * 1.2, 1.5 + g.random(), False))
        x += int(max(2, rx * g.uniform(0.9, 1.5)))
    for (tx, tr) in towers:          # stacked heaps rising out of the sea
        tx += MARGIN
        y_ = yc
        r_ = float(tr)
        for lvl in range(4):
            for j in range(int(g.integers(2, 4))):
                ox = g.uniform(-0.8, 0.8) * r_ * (1.2 - lvl * 0.2)
                puffs.append((tx + ox, y_ - g.uniform(0, 0.3) * r_, r_ * g.uniform(0.8, 1.05),
                              r_ * g.uniform(0.7, 0.85), 2 + lvl + g.random(), True))
            y_ -= r_ * 0.75
            r_ *= 0.68
    puffs.sort(key=lambda p: p[4])
    data = c.data
    shade, body, lit, rim = (CLD[min(base + k, 9)] for k in range(4))
    mid_tone = CLD[min(base + 2, 9)]
    lit = CLD[min(base + 3, 9)]
    rim = CLD[min(base + 4, 9)]
    if base <= 2:          # contrast rises toward the viewer
        rim = CLD[base + 5]
    data[yc + 1:, :] = shade
    yy, xx = np.mgrid[0:N, 0:W]
    for (px_, cy, rx, ry, _, tower) in puffs:
        y0, y1 = int(max(cy - ry - 1, 0)), int(min(cy + ry + 2, N))
        x0, x1 = int(max(px_ - rx - 1, 0)), int(min(px_ + rx + 2, W))
        if y0 >= y1 or x0 >= x1:
            continue
        Y, X = yy[y0:y1, x0:x1], xx[y0:y1, x0:x1]
        nx, ny = (X - px_) / rx, (Y - cy) / ry
        d = np.hypot(nx, ny)
        inside = (d <= 1.0 + 0.3 / ry) & (Y <= yc + ry / 3)
        if not inside.any():
            continue
        wx = (sx - (px_ - MARGIN)) / 170.0
        lx = float(np.clip(wx, -0.7, 0.7))
        lam = (nx * lx - ny) / math.hypot(lx, 1.0)      # facing the light behind/above
        # distance to the edge in px along y (top edge thickness)
        dpx = (1 - d) * ry
        sun_side = nx * (1 if (px_ - MARGIN) < sx else -1) > 0     # half facing the sun
        top = ny < -0.5                                           # ~120 deg cap only
        tone = np.full(d.shape, shade, np.uint8)
        tone[lam > -0.1] = body
        mid_b = top & (dpx < 3.6 + (X % 5 == 0) + (X % 3 == 1))  # ragged mid band under the rim
        tone[mid_b] = mid_tone
        if base < 4:                                       # far rows: rim + mid only (no thin lit dashes)
            tone[top & (dpx < 2.0)] = lit
        rim_m = top & ((dpx < 0.95) | (sun_side & (dpx < 1.9)))
        if tower is None:                                          # stratus: no rim, flat volume
            rim_m[:] = False
        tone[rim_m] = rim
        # sunlight on tops near the sun column only (glints tied to cloud tops)
        dxs = abs((px_ - MARGIN) - sx)
        warm = math.exp(-(dxs / 24.0) ** 2) * max(0.0, (base - 1.5) / 4.5)
        if warm > 0.45:
            tone[rim_m] = I["sun_rim"]
        elif warm > 0.22:
            tone[rim_m] = I["w1"]
        elif warm > 0.08:
            tone[rim_m] = I["w0"]
        if tower:   # heaps rising higher catch more light: brighter, warmer rims
            tone[top & (dpx < 3.5)] = lit
            tone[rim_m] = I["w1"] if dxs < 40 else (I["w0"] if dxs < 80 else CLD[8])
        sub = data[y0:y1, x0:x1]
        sub[inside] = tone[inside]
    # delete rim/glint runs without >= 2 px of cloud body right below them
    lightc = np.array(sorted({lit, rim, I["sun_rim"], I["w1"], I["w0"], CLD[8]}))
    isl = np.isin(data, lightc)
    body_below = np.zeros_like(isl)
    body_below[:-2] = (~np.isin(data[1:-1], lightc) & (data[1:-1] != TRANSPARENT)) | isl[1:-1]
    body_below[:-2] &= ~np.isin(data[2:], lightc) & (data[2:] != TRANSPARENT)
    data[isl & ~body_below] = mid_tone
    despeckle(data, keep={I["sun_rim"]})
    return c


def build_rows():
    return [cloud_row(yc, rr, base, seed, TOWERS.get(k, ())) for k, (yc, rr, base, amp, seed) in enumerate(ROWS)]


# ---- near ridges, pines, traveller ------------------------------------------
def pine_mask(m, x, gy, h, g):
    """Jagged silhouette pine into bool mask m (top at gy-h)."""
    tiers = max(3, h // 5)
    lean = g.uniform(-0.12, 0.12)
    for k in range(h):
        y = gy - h + k
        f = k / h
        # tiered width: saw-tooth growth per tier
        tier_f = (f * tiers) % 1.0
        half = (0.6 + f * h * 0.17) * (0.55 + 0.45 * tier_f)
        if k < 2:
            half = 0.4
        cx = x + lean * (h - k)
        a = int(round(cx - half + g.uniform(-0.4, 0.4)))
        b = int(round(cx + half + g.uniform(-0.4, 0.4)))
        if 0 <= y < m.shape[0]:
            m[y, max(a, 0):max(min(b + 1, m.shape[1]), 0)] = True
    m[gy - 2:gy + 3, x:x + 1] = True


def near_ridge(c):
    """Left spur (near black) with pines and the traveller; right indigo ridge."""
    h, w = c.data.shape
    g = rng(41)
    # right second ridge (indigo, L .26-.30)
    top_r = ridge_profile(214, 324, [(214, 300), (226, 262), (238, 246), (252, 236), (270, 224), (296, 210), (324, 202)], 0.5, 42)
    top_r = crags(top_r, 66, n=9, hmax=3, wmax=4)
    mr = fill_below((h, w), 214, top_r)
    pr = np.zeros((h, w), bool)
    for x in range(236, 300, 6):
        gx = x + int(g.integers(-2, 3))
        if g.random() < 0.7:
            pine_mask(pr, gx, int(top_r[gx - 214]) + 2, int(np.interp(gx, [236, 300], [8, 16]) * g.uniform(0.8, 1.2)), g)
    mr |= pr
    paint(c, mr, SKY[1])
    # its lit crest: 1 px rim from the sky glow
    rim_r = mr & ~np.roll(mr, 1, axis=0)
    paint(c, rim_r, I["c3"])
    # facets on the right ridge: darker diagonal gullies
    yy, xx = np.mgrid[0:h, 0:w]
    below = yy - top_r[np.clip(xx - 214, 0, len(top_r) - 1)]
    gul = mr & ~rim_r & ~pr & (below > 3) & (below < 40) & ((xx // 3 - yy // 2) % 7 == 0) & ((yy // 9 + xx // 13) % 3 == 0)
    paint(c, gul, SKY[0])
    paint(c, pr & ~rim_r, SKY[0])
    # left near spur
    top_l = ridge_profile(-4, 200, [(-4, 206), (24, 210), (52, 215), (80, 222), (104, 226), (122, 228),
                                     (136, 229), (142, 233), (148, 244), (156, 252), (162, 266), (172, 278),
                                     (180, 296), (192, 330)],
                          0.45, 43)
    top_l = crags(top_l, 65, n=10, hmax=4, wmax=4, zone=(150, 190))
    # rock outcrop the traveller stands on (foot ~y 204, inside the 9:16 safe area)
    xs_ = np.arange(-4, -4 + len(top_l))
    out = np.interp(xs_, [100, 110, 116, 122, 124, 133, 136, 140, 146, 152], [228, 222, 215, 210, 205, 205, 209, 216, 229, 242])
    top_l = np.where((xs_ >= 96) & (xs_ <= 152), np.minimum(top_l, np.round(out)).astype(int), top_l)
    ml = fill_below((h, w), -4, top_l)
    # cliff face: jag the right edge of the steep part (rows 232-300)
    for y in range(208, 300):
        xe = np.nonzero(ml[y])[0]
        if len(xe):
            e = xe.max()
            cut = int(g.integers(0, 4)) if (y // 3) % 2 else 0
            ml[y, max(e - cut + 1, 0):e + 1] = False
    # pines on the spur (bigger toward the frame edge = nearer)
    pm = np.zeros((h, w), bool)
    for x in list(range(2, 96, 7)):
        gx = x + int(g.integers(-2, 3))
        gy = int(top_l[gx + 4]) + 2
        hh = int(np.interp(gx, [0, 110], [34, 11]) * g.uniform(0.7, 1.15))
        if g.random() < 0.85:
            pine_mask(pm, gx, gy, hh, g)
    # pines on the right ridge's far end (frame edge, near black)
    for x in (300, 309, 316):
        gy = int(top_r[min(x - 214, len(top_r) - 1)]) + 2
        pine_mask(pm, x, gy, int(g.integers(18, 28)), g)
    sil = ml | pm
    paint(c, sil, I["n0"])
    # rock facets on the spur body: 1-step lighter planes facing the sun
    bl = yy - top_l[np.clip(xx + 4, 0, len(top_l) - 1)]
    fac = ml & ~pm & (bl > 1) & (bl < 9) & ((xx // 4 + yy // 3) % 5 == 0)
    paint(c, fac, I["n1"])
    # rim light on edges facing the sun (right/up), colour by distance to sun
    sx, sy, _ = SUN
    right_edge = sil & ~np.roll(sil, -1, axis=1)
    top_edge = sil & ~np.roll(sil, 1, axis=0)
    rim = (right_edge | top_edge)
    rim[:, -1] = False
    dist = np.hypot(xx - sx, (yy - sy) * 1.2)
    paint(c, rim & (dist > 190), I["c2"])
    paint(c, rim & (dist <= 190), I["c4"])
    paint(c, rim & (dist <= 120), I["c6"])
    # second, inner rim step on the right faces nearest the light: 2 px soft rim
    inner = sil & ~rim & np.roll(right_edge, -1, axis=1) & (dist <= 150)
    paint(c, inner, I["n2"])
    return c, top_l


TRAVELLER = [
    "..##...",
    "..##...",
    ".###...",
    "####...",
    "####.#.",
    "####.#.",
    ".###.#.",
    ".#.#.#.",
    ".#.#.#.",
    ".#..#..",
]


def traveller(c, x, foot_y):
    h = len(TRAVELLER)
    for j, row in enumerate(TRAVELLER):
        for i, ch in enumerate(row):
            if ch == "#":
                c.px(x + i, foot_y - h + 1 + j, "n0")
    # rim: right edges facing the sun
    for j, row in enumerate(TRAVELLER):
        for i in range(len(row) - 1, -1, -1):
            if row[i] == "#":
                c.px(x + i, foot_y - h + 1 + j, "w0" if j < 4 else "c6")
                break
    c.px(x + 3, foot_y - h + 1, "w0")


def foreground_tips():
    """Near-black pine tips rising from the bottom edge (rows ~285-320):
    a dark anchor for the 9:16 crop, invisible in 16:9."""
    c = Canvas(N, N, PAL)
    g = rng(77)
    m = np.zeros((N, N), bool)
    for x, hh in ((64, 24), (72, 32), (79, 22), (86, 36), (93, 26), (101, 16), (224, 18), (232, 28),
                  (240, 38), (247, 26), (255, 32), (264, 22)):
        pine_mask(m, x, N + 4, hh + 6, g)
    c.data[m] = I["n0"]
    rim = m & ~np.roll(m, -1, axis=1) & (np.arange(N)[:, None] < 312)
    c.data[rim] = I["n2"]
    return c


FG = foreground_tips()


def compose(rows, frame=0, static_back=None, static_mid=None, static_near=None):
    """Back-to-front composite of one frame."""
    c = static_back.copy()
    for k, (row, spec) in enumerate(zip(rows, ROWS)):
        amp = spec[3]
        u = (frame / 96 + k * (96 / 7) / 96) % 1.0
        tri_ = 4 * abs(u - 0.5) - 1                       # constant speed, no stall
        off = int(round(amp * tri_)) if amp else 0
        c.blit(row.crop(MARGIN - off, 0, N, N), 0, 0)
        if k == 4:
            c.blit(static_mid, 0, 0)
        if k == 9:
            c.blit(static_near, 0, 0)
    c.blit(FG, 0, 0)
    return c


def build_static():
    back = sky_layer()
    cirrus(back)
    sun_disk(back)
    far_peaks(back)
    despeckle(back.data, keep={I["sun_rim"], I["sun_body"], I["sun_core"]})
    mid = Canvas(N, N, PAL)
    mid_peaks(mid)
    despeckle(mid.data)
    near = Canvas(N, N, PAL)
    _, top_l = near_ridge(near)
    traveller(near, 126, int(top_l[130 + 4]) - 1)
    return back, mid, near


# ---- motion ---------------------------------------------------------------
from studio.fx.cycle import CycleSpec, add_cycle_slots, apply_cycles  # noqa: E402

WISP_MID = ["s7"] * 5 + ["s8"] * 4 + ["s9"] * 2 + ["s8"] * 2 + ["s7"] * 3
WISP_FAR = ["s7"] * 4 + ["s8"] * 4 + ["s9"] * 3 + ["s8"] * 2 + ["s7"] * 3
PALC, SLOTS = add_cycle_slots(PAL, {"wisp_mid": WISP_MID, "wisp_far": WISP_FAR})
FOLD = np.arange(256, dtype=np.uint8)
FOLD[len(PAL):len(PALC)] = [PAL.index(h) for h in PALC.colors[len(PAL):]]
SPECS = [CycleSpec.slots(SLOTS["wisp_mid"], 96, name="wisp_mid"),
         CycleSpec.slots(SLOTS["wisp_far"], 48, direction=-1, name="wisp_far")]


def wisp_band(c, only_idx, y0, y1, x0, x1, slots, seed):
    """Ragged fog band laid only over pixels of the given colours; pixels
    get cycle phases along x (2 px per phase) so the haze drifts."""
    g = rng(seed)
    lo, hi = slots
    n = hi - lo + 1
    xs = np.arange(x0, x1)
    ph = g.uniform(0, 6.3, 2)
    top = y0 + np.round(1.2 * np.sin(xs / 9 + ph[0]) + 0.8 * np.sin(xs / 4.1 + ph[1])).astype(int)
    bot = y1 + np.round(1.0 * np.sin(xs / 7 + ph[1])).astype(int)
    jit = g.integers(0, 2, len(xs))
    for i, x in enumerate(xs):
        if not 0 <= x < N:
            continue
        for y in range(top[i], bot[i]):
            if c.data[y, x] in only_idx:
                c.data[y, x] = lo + ((x + 3 * (y - y0)) % n)


BIRDS = [  # x0, y0, Ax, Ay, a, b, phase, flap offset
    (250, 122, 9, 2, 1, 2, 0.0, 0), (259, 118, 7, 2, 1, 1, 0.3, 2), (242, 126, 6, 2, 1, 2, 0.6, 1)]
FLAP = [["x.x", ".x."], ["xxx"], [".x.", "x.x"], ["xxx"]]   # 24-frame flap cycle (3rd period)


def draw_birds(c, f):
    for k, (x0, y0, ax, ay, a, b, ph, fo) in enumerate(BIRDS):
        x = int(round(x0 + ax * math.sin(2 * math.pi * (a * f / 96 + ph))))
        y = int(round(y0 + ay * math.sin(2 * math.pi * (b * f / 96 + ph + 0.25))))
        st = (f // 3 + fo) % 8
        spr = FLAP[st] if st < 4 else FLAP[1]          # flap half the time, glide the rest
        for j, row in enumerate(spr):
            for i, ch in enumerate(row):
                if ch == "x":
                    c.px(x + i - 1, y + j, "s0")


def frames_all():
    rows = build_rows()
    back, mid, near = build_static()
    far_ids = {I[k] for k in ("fp_sh", "fp_lit", "fp_dk", "fp_snow", "c4", "s8")}
    wisp_band(back, far_ids, 145, 148, 0, 184, SLOTS["wisp_far"], 93)
    wisp_band(back, far_ids, 146, 149, 232, 320, SLOTS["wisp_mid"], 94)
    out = []
    for f in range(96):
        c = compose(rows, f, back, mid, near)
        draw_birds(c, f)
        cc = Canvas(N, N, PALC)
        cc.data = c.data
        fr = apply_cycles(cc, SPECS, f)
        base = Canvas(N, N, PAL)
        base.data = FOLD[fr.data]          # slot -> the base index of the same colour
        out.append(base)
    return out


def previews(c, tag):
    """16:9 and 9:16 crops at x3, and a phone-size sheet (each crop as it
    appears on a ~390 pt wide phone: 16:9 ~360 px wide, 9:16 ~180 px wide)."""
    h16 = c.crop(0, CROP, N, 180)
    v916 = c.crop(CROP, 0, 180, N)
    h16.to_image(3).save(WIP / f"{tag}_16x9_x3.png")
    v916.to_image(2).save(WIP / f"{tag}_9x16_x2.png")
    sheet = Image.new("RGB", (360 + 20 + 180, 360), (20, 20, 24))
    sheet.paste(h16.to_image(1).resize((360, 203), Image.LANCZOS), (0, 0))
    sheet.paste(v916.to_image(1), (380, 20))
    sheet.paste(h16.to_image(1).resize((80, 45), Image.LANCZOS), (0, 230))
    sheet.paste(v916.to_image(1).resize((45, 80), Image.LANCZOS), (100, 230))
    sheet.save(WIP / f"{tag}_phone.png")


def upscale_png(c, path, s):
    c.to_image(s).save(path)


def still():
    return frames_all()[0]


TEXT16 = (110, 6, 140, 36)      # quiet sky band for lyrics in the 16:9 crop (crop coords)
FOCAL16 = (176, 55, 60, 40)      # sun + its cloud-top glints (crop coords)


def report(frames):
    from measure import fmt, measure, motion
    from studio.animate import loop_seam_score
    from studio.review import review
    m = frames[0]
    h16 = [f.crop(0, CROP, N, 180) for f in frames]
    v916 = [f.crop(CROP, 0, 180, N) for f in frames]
    lines = ["# cloud-sea v2 review (all numbers on the 1x art)", ""]
    for nm, fr, foc in (("16:9 loop", h16, FOCAL16), ("9:16 loop", v916, (106, 125, 60, 40)),
                        ("master", frames, (176, 125, 60, 40))):
        rep = review(fr, "cinematic", mood="day", focal=foc)
        lines += [f"## studio.review(kind='cinematic', mood='day') on the {nm}", str(rep), ""]
    for name, fr, foc, txt in (("16:9 (320x180)", h16, FOCAL16, TEXT16),
                               ("9:16 (180x320)", v916, (106, 125, 60, 40), (40, 76, 140, 36)),
                               ("master 320x320", frames, None, None)):
        d = measure(fr[0], focal=foc, text=txt)
        d.update(motion(fr))
        d["loop_seam_score"] = loop_seam_score(fr)
        lines += [f"## {name}", fmt(d), ""]
    return "\n".join(lines)


def export_all():
    from studio.export import save_mp4, save_png
    frames = frames_all()
    FINAL.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    m = frames[0]
    save_png(m, FINAL / "master.png", 1)
    save_png(m.crop(0, CROP, N, 180), FINAL / "16x9.png", 6)
    save_png(m.crop(CROP, 0, 180, N), FINAL / "9x16.png", 6)
    save_mp4([f.crop(0, CROP, N, 180) for f in frames], FINAL / "loop_16x9.mp4", fps=12, scale=6)
    save_mp4([f.crop(CROP, 0, 180, N) for f in frames], OUT / "loop_9x16.mp4", fps=12, scale=6)
    txt = report(frames)
    (FINAL / "review.txt").write_text(txt + "\n")
    print(txt)
    previews(m, "04")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage == "value":
        value_study()
    if stage == "still":
        c = still()
        c.to_image(3).save(WIP / "02_blockin_x3.png")
        c.to_image(1).save(WIP / "02_blockin_x1.png")
        previews(c, "03")
        from measure import measure, fmt
        print(fmt(measure(c.crop(0, CROP, N, 180), focal=FOCAL16, text=TEXT16)))
    if stage == "all":
        value_study()
        export_all()
