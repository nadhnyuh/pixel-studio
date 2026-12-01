"""The Last Train — night lake, stone causeway, a lone traveller waiting at a tiny station."""
import sys, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from studio.palette import Palette
from studio.canvas import Canvas, TRANSPARENT
from studio.export import save_png, save_gif
from studio.parts.land import ridge_profile

W, H = 320, 180
FPS, SECS = 12, 7.0
NF = int(FPS * SECS)
WATER_Y = 112
OUT = Path(__file__).parent / "out"

COLS = [
    ("ink", "#05070f"),
    ("s0", "#0a0e22"), ("s1", "#0f1731"), ("s2", "#15213f"), ("s3", "#1c2d4d"),
    ("s4", "#2c4766"), ("s5", "#3f627b"), ("s6", "#5a7e90"),
    ("c0", "#141c34"), ("c1", "#1f2c4b"), ("c2", "#2f4366"), ("c3", "#5a7497"), ("c4", "#9fb6cc"),
    ("m0", "#eef2e2"), ("m1", "#cdd8d2"), ("m2", "#9aaebb"),
    ("f0", "#1a2741"), ("f1", "#30476a"), ("f2", "#4f6c8c"),
    ("d0", "#090e1b"), ("d1", "#0e1526"), ("d2", "#172033"), ("d3", "#26314a"),
    ("w0", "#070b18"), ("w1", "#0c1429"), ("w2", "#13203a"), ("w3", "#1d3150"), ("w4", "#4c6c8c"),
    ("a0", "#fff2be"), ("a1", "#ffc862"), ("a2", "#f0903e"), ("a3", "#b0552c"), ("a4", "#5a2c2c"),
    ("r0", "#7a2632"), ("r1", "#b8413f"), ("r2", "#e87a4c"),
    ("b0", "#3a2a26"), ("b1", "#5e4232"),
    ("h0", "#262a40"), ("h1", "#3d344a"), ("h2", "#6a4a48"),
]
PAL = Palette("last-train", [h for _, h in COLS], names=[n for n, _ in COLS])
I = {n: i for i, (n, _) in enumerate(COLS)}
RGB = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for _, h in COLS], float)


def nearest(rgb, cands):
    cands = [I[c] for c in cands]
    d = ((RGB[cands] - np.asarray(rgb)) ** 2).sum(1)
    return cands[int(d.argmin())]


# LUTs -------------------------------------------------------------------
DARK = ["ink", "w0", "w1", "w2", "w3", "w4", "s1", "s2", "s3", "d1", "d2", "a2", "a3", "a4", "r0", "c2", "c3", "m2"]
WATER_LUT = np.arange(256, dtype=np.uint8)
for n, i in I.items():
    WATER_LUT[i] = nearest(RGB[i] * 0.62 + RGB[I["w1"]] * 0.18, DARK)
for a, b in (("a0", "w1"), ("a1", "w1"), ("a2", "w1"), ("a3", "w1"), ("h2", "a4"), ("h1", "w2"), ("h0", "w2"), ("r1", "a4"), ("r2", "a4"), ("b0", "w1"), ("b1", "w2")):
    WATER_LUT[I[a]] = I[b]
UP = {"s0": "s1", "s1": "s2", "s2": "s3", "s3": "s4", "s4": "s5", "s5": "s6", "s6": "s6",
      "c0": "c1", "c1": "c2", "c2": "c3", "c3": "c4", "f0": "f1", "f1": "f2"}
UP_LUT = np.arange(256, dtype=np.uint8)
for a, b in UP.items():
    UP_LUT[I[a]] = I[b]
WARM_LUT = np.arange(256, dtype=np.uint8)          # headlight / lamp spill tint
for n, i in I.items():
    if n[0] in "sfdcwh" or n == "ink":
        WARM_LUT[i] = nearest(RGB[i] * 0.7 + RGB[I["a2"]] * 0.3, [n, "h0", "h1", "h2", "a3"])
WARM1_LUT = np.arange(256, dtype=np.uint8)
for n, i in I.items():
    if n[0] in "sfdcw" or n == "ink":
        WARM1_LUT[i] = nearest(RGB[i] * 0.8 + RGB[I["a2"]] * 0.2, [n, "h0", "h1"])

rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W]


def vnoise(h, w, sx, sy, seed):
    r = np.random.default_rng(seed)
    gh, gw = int(h / sy) + 3, int(w / sx) + 3
    g = r.random((gh, gw))
    fy, fx = np.mgrid[0:h, 0:w].astype(float)
    fy /= sy; fx /= sx
    y0, x0 = fy.astype(int), fx.astype(int)
    ty, tx = fy - y0, fx - x0
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    a = g[y0, x0] * (1 - tx) + g[y0, x0 + 1] * tx
    b = g[y0 + 1, x0] * (1 - tx) + g[y0 + 1, x0 + 1] * tx
    return a * (1 - ty) + b * ty


def fbm(h, w, sx, sy, seed, oct=5):
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(oct):
        out += amp * vnoise(h, w, sx / 2 ** o, sy / 2 ** o, seed + o * 17)
        tot += amp; amp *= 0.5
    return out / tot


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


# ---------------------------------------------------------------- static
def build_static():
    d = np.full((H, W), I["s0"], np.uint8)
    # sky: stepped gradient with 1px dithered band edges, brighter towards horizon
    steps = ["s0", "s1", "s2", "s3", "s4", "s5"]
    v = (yy / WATER_Y) ** 1.35 * (len(steps) - 0.01)
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    vv = v + (bay[yy % 4, xx % 4] - 0.5) * 0.55
    for k, n in enumerate(steps):
        d[(np.floor(np.clip(vv, 0, 5.99)) == k)] = I[n]
    # moon halo: irregular, squashed, two steps up
    mx, my = 246, 38
    ang = np.arctan2(yy - my, xx - mx)
    warp = 1 + 0.13 * np.sin(ang * 3 + 1.1) + 0.08 * np.sin(ang * 5 + 0.3)
    r = np.hypot((xx - mx) / 1.25, (yy - my)) / warp
    sky = yy < WATER_Y
    for rad in (36, 20):
        m = sky & (r + (bay[yy % 4, xx % 4] - 0.5) * 5 < rad)
        d[m] = UP_LUT[d[m]]
    # clouds: fBm density in two decks, lit from the moon, thin edges dissolve
    n1 = fbm(H, W, 30, 13, 101)
    n2 = fbm(H, W, 22, 7, 202)
    grpA = np.clip((fbm(H, W, 120, 80, 77, oct=2) - 0.42) * 5, 0, 1)
    grpB = np.clip((fbm(H, W, 70, 60, 78, oct=2) - 0.48) * 5, 0, 1)
    deckA = np.exp(-((yy - 47) / 10.0) ** 2) * grpA
    deckB = np.exp(-((yy - 70) / 4.0) ** 2) * grpB
    dens = np.maximum(n1 * 1.35 * deckA, n2 * 1.2 * deckB) - 0.33
    dens[(yy > 56 + 2 * np.sin(xx / 17.0)) & (yy < 64)] = -1        # flat cumulus bases
    dens[yy > 74 + np.sin(xx / 11.0)] = -1
    dens[yy >= 96] = -1
    dens -= np.clip(0.25 - np.hypot(xx - mx, (yy - my) * 1.2) / 140, 0, 1)      # clear around the moon
    def sh(a, dx, dy):
        return np.roll(np.roll(a, dy, 0), dx, 1)
    toward = np.where(xx < mx, sh(dens, -2, 2), sh(dens, 2, 2))   # density one step toward light
    below = sh(dens, 0, -3)
    lit = dens - toward                                   # >0: light-facing edge
    cloud = dens > 0
    thin = (dens > 0) & (dens < 0.05)
    tone = np.full((H, W), I["c1"], np.uint8)
    tone[(dens > 0.12) & (below < dens - 0.03)] = I["c0"]           # heavy underside
    tone[lit > 0.025] = I["c2"]
    tone[lit > 0.06] = I["c3"]
    near_moon = np.hypot(xx - mx, yy - my) < 75
    tone[(lit > 0.06) & near_moon & (dens < 0.12)] = I["c4"]          # silver lining
    keep = ~thin | (bay[yy % 4, xx % 4] < dens / 0.05)
    m = cloud & keep
    d[m] = tone[m]
    # moon disc
    md = np.hypot(xx - mx, yy - my)
    disc = md <= 11.5
    d[disc] = I["m0"]
    d[disc & (np.hypot(xx - mx - 3, yy - my - 2) > 10.2)] = I["m1"]       # soft terminator lower-left
    for (cx, cy, rx, ry) in ((242, 34, 2.6, 1.8), (249, 42, 2.0, 1.4), (251, 32, 1.4, 1.0)):
        d[disc & (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1)] = I["m1"]
    d[35, 241] = I["m2"]; d[42, 248] = I["m2"]
    # mountains: ridged noise profiles, faces lit from the moon (right), gullies, foot mist
    def ridge(base, amp, scale, seed):
        r = np.random.default_rng(seed)
        prof = np.zeros(W)
        a, sc = amp, scale
        for o in range(4):
            g = r.random(int(W / sc) + 3)
            x = np.arange(W) / sc
            i0 = x.astype(int); tt = x - i0; tt = tt * tt * (3 - 2 * tt)
            v = g[i0] * (1 - tt) + g[i0 + 1] * tt
            prof += a * (1 - np.abs(v * 2 - 1))
            a *= 0.38; sc /= 2.3
        return base - prof
    gul = fbm(H, W, 7, 9, 404, oct=3)
    for (base, amp, scale, seed, body, lite, dark, top) in (
            (104, 40, 130, 7, "f1", "f2", "f0", 98),
            (106, 16, 80, 8, "f0", "f1", "d2", 104)):
        prof = ridge(base, amp, scale, seed)
        slope = np.convolve(np.gradient(prof), np.ones(7) / 7, mode='same')
        for x in range(W):
            y0 = int(prof[x])
            if y0 >= WATER_Y:
                continue
            col = np.full(WATER_Y - y0, I[body], np.uint8)
            depth = np.arange(WATER_Y - y0)
            g = gul[y0:WATER_Y, x]
            if slope[x] > 0.15:
                col[(g > 0.38) & (depth < 4 + 14 * g)] = I[lite]
            elif slope[x] < -0.15:
                col[g > 0.55] = I[dark]
            else:
                col[(g > 0.62) & (depth < 8)] = I[lite]
            col[0] = I[lite] if slope[x] >= -0.1 else I[body]
            d[y0:WATER_Y, x] = col
        for y in range(top - 6, top + 1):
            u = (y - (top - 6)) / 6
            m = (d[y] == I[body]) | (d[y] == I[dark]) | (d[y] == I[lite])
            m &= bay[y % 4, np.arange(W) % 4] < u
            d[y, m] = I["s5"] if body == "f1" else I["f1"]
    # distant water strip behind the causeway reflects horizon glow
    d[106:WATER_Y, :] = I["w3"]
    d[106, :] = I["s5"]
    r3 = np.random.default_rng(4)
    for y in range(107, WATER_Y):
        for x0 in r3.integers(0, W, 10):
            d[y, x0:x0 + r3.integers(4, 14)] = I["w2"]
    return d


STATIC = build_static()

# stars
SPOTS = [(x, y) for x, y in zip(rng.integers(0, W, 140), rng.integers(0, 70, 140))]
STAR_PH = rng.random(len(SPOTS))


# --------------------------------------------------------------- structures
def causeway(d):
    """track runs the full width: stone embankment on the left, arched bridge over the lake."""
    x0 = 120
    d[99:105, :] = I["d2"]
    d[99, :] = I["d3"]                                   # ballast top, moonlit
    d[104, :] = I["d1"]
    d[105:WATER_Y, :x0] = I["d1"]                        # solid embankment
    for x in range(0, x0, 9):
        d[106 + (x // 9) % 3, x:x + 5] = I["d0"]         # stone courses
    for px in range(x0, W + 24, 24):
        a0, a1 = px + 4, px + 22
        for x in range(a0, min(a1, W)):
            u = (x - a0) / (a1 - a0) * 2 - 1
            d[105:WATER_Y, x] = I["d1"]
            d[105 + 4 - int(round(4 * (1 - u * u))):WATER_Y, x] = I["w2"]
        for x in range(px, min(px + 4, W)):
            d[105:WATER_Y, x] = I["d1"]
        if px < W:
            d[105:WATER_Y, px] = I["d2"]
    d[98, :] = I["ink"]                                   # rails
    for x in range(0, W, 4):
        d[98, x] = I["d3"]                                # sleepers glint


def station(d, t, flick):
    """side platform IN FRONT of the track (track keeps going left past it)."""
    x1 = 112
    d[101:106, 0:x1] = I["b0"]                           # platform slab
    d[101, 0:x1] = I["b1"]                               # edge stripe
    d[106:WATER_Y, 0:x1] = I["d0"]                       # front face
    for px in range(6, x1, 16):
        d[106:WATER_Y, px:px + 2] = I["d1"]
    # bench
    d[97:98, 22:36] = I["b1"]; d[98:101, 23] = I["d1"]; d[98:101, 34] = I["d1"]; d[94:97, 22] = I["b0"]
    # station sign on two posts
    d[86:101, 8] = I["d1"]; d[86:101, 18] = I["d1"]; d[84:88, 6:21] = I["d2"]; d[85:87, 8:19] = I["c3"]
    # lamp post
    lx = 86
    d[78:101, lx] = I["d1"]; d[78:101, lx + 1] = I["d0"]
    d[77, lx - 2:lx + 4] = I["d1"]
    d[78:82, lx - 1:lx + 3] = I["a1"]
    d[79:81, lx:lx + 2] = I["a0"] if flick > 0.15 else I["a1"]
    return lx + 1, 80


def lamp_glow(d, cx, cy, strength):
    ang = np.arctan2(yy - cy, xx - cx)
    warp = 1 + 0.18 * np.sin(ang * 3 + 0.7) + 0.1 * np.sin(ang * 7)
    r = np.hypot((xx - cx) / 1.15, yy - cy) / warp
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    th = bay[yy % 4, xx % 4]
    m = (r < 12 * strength) & (yy < 100)
    d[m] = WARM1_LUT[d[m]]
    m = (r < 5.5 * strength) & (yy < 100)
    d[m] = WARM_LUT[d[m]]
    # warm spill on the platform boards under the lamp
    m = (yy >= 101) & (yy < 106) & (np.abs(xx - cx) < 16 * strength + (yy - 101) * 2)
    d[m & (d == I["b0"])] = I["b1"]
    d[(yy == 101) & (np.abs(xx - cx) < 6 * strength)] = I["a3"]


FIG = [
    "...kkk...",
    "..kr1Rk..",
    "..kr1Rk..",
    "..krr1Rk.",
    ".krrr1Rk.",
    ".krrr1Rk.",
    ".krrr1Rk.",
    ".krrrr1Rk",
    ".krrrr1Rk",
    "kkrrrr1Rk",
    "..kk.kk..",
    "..kk.kk..",
    "..kk.kk..",
]
CASE = ["bbbb", "bBBb", "bbbb"]


def person(d, x, gy):
    m = {"k": "ink", "r": "r0", "1": "r1", "R": "r2", "b": "b0", "B": "b1"}
    for j, row in enumerate(FIG):
        for i, ch in enumerate(row):
            if ch in m:
                d[gy - len(FIG) + j, x + i] = I[m[ch]]
    for j, row in enumerate(CASE):
        for i, ch in enumerate(row):
            d[gy - 4 + j, x - 3 + i] = I[m[ch]]
    d[gy - 5, x - 2:x] = I["ink"]                            # case handle / hand
    d[gy, x - 4:x + 12] = np.where(d[gy, x - 4:x + 12] == I["b1"], I["b0"], d[gy, x - 4:x + 12])  # shadow


def train(d, fx):
    """loco nose at x=fx, cars trail to the right; rails at y 98."""
    fx = int(round(fx))
    def rect(x0, y0, x1, y1, col):
        x0c, x1c = max(x0, 0), min(x1, W)
        if x1c > x0c:
            d[y0:y1, x0c:x1c] = I[col]
    # locomotive
    L = 34
    rect(fx + 3, 86, fx + L, 97, "d1")
    rect(fx, 90, fx + 3, 97, "d1")
    rect(fx + 1, 88, fx + 4, 90, "d1")
    rect(fx + 3, 86, fx + L, 87, "d3")                      # roof rim
    rect(fx + 24, 84, fx + 34, 86, "d2")                    # cab roof
    rect(fx + 25, 88, fx + 31, 92, "a1"); rect(fx + 26, 89, fx + 30, 91, "a0")   # cab window
    rect(fx + 8, 82, fx + 11, 86, "d1"); rect(fx + 7, 81, fx + 12, 82, "d2")   # chimney
    rect(fx + 3, 93, fx + L, 94, "a3")                      # warm stripe
    rect(fx - 1, 91, fx + 1, 93, "a0")                      # headlight
    for wx in range(fx + 5, fx + L - 2, 7):
        rect(wx, 97, wx + 4, 98, "ink")
    # carriages
    x = fx + L + 2
    for k in range(4):
        cl = 46
        rect(x, 87, x + cl, 97, "d1")
        rect(x, 87, x + cl, 88, "d3")
        rect(x, 95, x + cl, 96, "d0")
        for wx in range(x + 3, x + cl - 3, 6):
            lit = ((wx * 7 + k) % 11) != 0
            rect(wx, 89, wx + 4, 93, "a1" if lit else "a4")
            if lit:
                rect(wx + 1, 90, wx + 3, 92, "a0")
        for wx in (x + 4, x + cl - 9):
            rect(wx, 97, wx + 5, 98, "ink")
        rect(x + cl, 90, x + cl + 2, 94, "ink")            # coupling
        x += cl + 2


def headbeam(d, fx, strength):
    if strength <= 0:
        return
    fx = int(round(fx))
    for x in range(max(fx - 70, 0), min(max(fx - 1, 0), W)):
        u = (fx - x) / 70
        half = 1 + u * 7
        y0, y1 = int(92 - half), int(92 + half * 0.6)
        m = np.zeros(H, bool); m[max(y0, 0):min(y1, 100)] = True
        col = d[:, x]
        if u > 0.85 * strength:
            continue
        col[m] = WARM1_LUT[col[m]]
        if u < 0.4 * strength:
            m2 = np.zeros(H, bool); m2[int(92 - half * 0.5):int(92 + half * 0.35) + 1] = True
            col[m2] = WARM_LUT[col[m2]]


def smoke(d, fx, t, speed):
    fx = int(round(fx))
    for k in range(9):
        age = (k + (t * 3) % 1)
        px = fx + 10 + age * (6 + speed * 5)
        py = 80 - age * 2.2 - math.sin(age * 1.3 + t) * 0.8
        rr = 1.2 + age * 0.55
        m = np.hypot(xx - px, (yy - py) * 1.3) <= rr
        m &= yy < 100
        col = "c2" if age < 4 else "c1"
        d[m] = I[col]
        d[m & (np.hypot(xx - px - 0.8, yy - py + 0.8) > rr - 0.6) & (yy < py)] = I["c3"]


def reflect(d, t):
    out = d.copy()
    for y in range(WATER_Y, H):
        k = y - WATER_Y
        sy = WATER_Y - 1 - k
        if sy < 0:
            break
        sy = WATER_Y - 1 - int(k * 0.85)
        amp = 0.5 + k * 0.03
        dx = int(round(amp * math.sin(y * 0.33 + t * 2 * math.pi / 1.75) + amp * 0.5 * math.sin(y * 0.71 - t * 2 * math.pi / 3.5)))
        row = np.roll(d[sy], dx)
        out[y] = WATER_LUT[row]
    # ripple breaks: dark dashes drifting, light dashes near bright reflections
    r2 = np.random.default_rng(11)
    for y in range(WATER_Y + 1, H):
        k = y - WATER_Y
        n = 4 + k // 6
        xs = r2.integers(0, W, n)
        ln = r2.integers(3, 9 + k // 5, n)
        ph = r2.random(n)
        for x0, l, p in zip(xs, ln, ph):
            x0 = int(x0 + 8 * math.sin(2 * math.pi * (t / 3.5 + p))) % W
            out[y, x0:x0 + l] = I["w0"]
        hl = r2.integers(0, W, 2 + k // 10)
        for x0 in hl:
            x0 = int(x0 + 6 * math.sin(2 * math.pi * (t / 1.75 + x0 * 0.01))) % W
            if out[y, x0] in (I["w2"], I["w3"]):
                out[y, x0:x0 + 3] = I["w4"]
    # warm light columns: lit windows / lamp become broken vertical streaks
    warm = np.isin(d[74:97], [I["a0"]])
    cols = [x for x in np.where(warm.any(0))[0] if x % 2 == 0]
    for x in cols:
        src_y = 74 + int(np.where(warm[:, x])[0].max())
        y0 = WATER_Y + int((WATER_Y - 1 - src_y) / 0.85) - 2
        for y in range(max(y0, WATER_Y + 1), min(y0 + 16, H)):
            k = y - y0
            if (y * 5 + x * 3 + int(t * 6)) % 4 == 0 or k > 5 + (x * 7) % 9:
                continue
            xo = x + int(round(0.7 * math.sin(y * 0.25 + t * 2 * math.pi / 3.5)))
            if 0 <= xo < W:
                out[y, xo] = I["a2"] if k < 2 else (I["a3"] if k < 5 else I["a4"])
    # moon glitter: sparse irregular dashes widening downwards
    r4 = np.random.default_rng(21)
    for y in range(WATER_Y + 2, H):
        k = y - WATER_Y
        half = 2 + k * 0.22
        for j in range(2):
            u, ln, p = r4.uniform(-1, 1), int(r4.integers(1, 5)), r4.random()
            if r4.random() < 0.35:
                continue
            x = int(246 + u * half + 2 * math.sin(2 * math.pi * (t / 1.75 + p)))
            if 0 <= x < W - 5:
                out[y, x:x + ln] = I["c3"] if k < 25 else I["w4"]
    out[WATER_Y, :] = np.where(out[WATER_Y] == I["w0"], I["w1"], out[WATER_Y])
    return out


REED_X = list(range(2, 70, 5)) + list(range(276, 320, 6))
REED_R = np.random.default_rng(5)
REED_H = REED_R.integers(8, 26, len(REED_X))
REED_PH = REED_R.random(len(REED_X))


def foreground(d, t):
    # rocks bottom-left, moonlit top-right edges
    for (cx, cy, rx, ry) in ((22, 176, 30, 12), (58, 179, 20, 7), (300, 179, 26, 8)):
        m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
        d[m] = I["d0"]
        rim = m & ~np.roll(np.roll(m, 1, 0), -1, 1)
        d[rim] = I["d3"]
    for i, x in enumerate(REED_X):
        h = REED_H[i]
        base = 178
        sway = 2.2 * math.sin(2 * math.pi * (t / 3.5 + REED_PH[i]))
        for j in range(h):
            u = j / h
            xx_ = int(round(x + sway * u * u + (i % 3 - 1) * u * 3))
            if 0 <= xx_ < W:
                d[base - j, xx_] = I["ink"]
                if j > h - 4 and i % 4 == 0:
                    d[base - j, xx_] = I["d1"]


def scene(fi):
    t = fi / FPS
    d = STATIC.copy()
    # stars twinkle
    for (x, y), p in zip(SPOTS, STAR_PH):
        if d[y, x] in (I["s0"], I["s1"], I["s2"]):
            v = 0.5 + 0.5 * math.sin(2 * math.pi * (t / 1.75 + p))
            d[y, x] = I["m1"] if v > 0.85 else (I["c3"] if v > 0.4 else I["s3"])
    # train approaches and stops
    arrive = 4.6
    u = t / arrive
    fx = 14 + (W + 60 - 14) * (1 - ease(u))
    speed = 0 if t >= arrive else 3 * (1 - u) ** 2
    if fx < W + 30:
        headbeam(d, fx, 1.0 if t < arrive + 0.8 else max(0.0, 1 - (t - arrive - 0.8) / 1.2))
    causeway(d)
    smoke(d, fx, t, speed)
    train(d, fx)
    flick = 0.5 + 0.5 * math.sin(t * 9.0) * math.sin(t * 2.3)
    lx, ly = station(d, t, flick)
    lamp_glow(d, lx, ly, 0.95 + 0.05 * flick + (0.15 if t > arrive else 0))
    person(d, 66, 102)
    d = reflect(d, t)
    foreground(d, t)
    c = Canvas(W, H, PAL)
    c.data[:] = d
    return c


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    frames = [scene(i) for i in range(NF)]
    save_png(frames[0], OUT / "f000.png", scale=4)
    save_png(frames[int(NF * 0.45)], OUT / "f_mid.png", scale=4)
    save_png(frames[-1], OUT / "f_end.png", scale=4)
    save_gif(frames, OUT / "last_train.gif", fps=FPS, scale=3)
    print("ok", NF)
