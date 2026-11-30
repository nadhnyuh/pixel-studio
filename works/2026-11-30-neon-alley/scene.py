"""Neon alley in the rain: a narrow Vietnamese hem at night, one warm "PHO"
blade sign, wet ground with long reflections, rain by colour cycling, mist.

Square master 320x320 (16:9 = rows 70-250, 9:16 = cols 70-250), 96 frames
@12 fps. Geometry is a tiny z-buffered rasteriser of axis-aligned world
rectangles in one-point perspective (local helper, see notes.md), so every
texture, light falloff and reflection is placed in world units.

Run:  python3 works/2026-11-30-neon-alley/scene.py [thumb|block|full]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import numpy as np  # noqa: E402

from studio.canvas import TRANSPARENT, Canvas, line_points  # noqa: E402
from studio.export import crop_master, save_mp4, save_png  # noqa: E402
from studio.fx import (CycleSpec, RampMap, add_cycle_slots, apply_cycles,  # noqa: E402
                       apply_field, check_loop, reflection, toward_lut)
from studio.palette import Palette, _gamut_fit, oklab_to_srgb, rgb_to_hex  # noqa: E402

OUT, WIP, FINAL = HERE / "out", HERE / "wip", HERE / "final"
N_FRAMES = 96

# ---------------------------------------------------------------------------
# palette (OKLCh -> hex). Indigo ambient, teal plaster, warm "neon-lit"
# ramp, neon accent. 25 base colours.
# ---------------------------------------------------------------------------
LCH = [
    ("a0", .100, .022, 272), ("a1", .130, .030, 270), ("a2", .160, .036, 266),
    ("a3", .195, .042, 262), ("a4", .235, .046, 258), ("a5", .285, .050, 254),
    ("a6", .345, .052, 250), ("a7", .415, .050, 246), ("a8", .500, .046, 242),
    ("c1", .585, .048, 232), ("c2", .680, .050, 225), ("c3", .800, .040, 215),
    ("p1", .175, .034, 222), ("p2", .225, .040, 216), ("p3", .285, .044, 210),
    ("w1", .245, .040, 325), ("w2", .305, .058, 20), ("w3", .385, .080, 36),
    ("w4", .470, .100, 46),
    ("n1", .600, .185, 34), ("n2", .735, .150, 56), ("n3", .890, .075, 80),
    ("g1", .200, .040, 178), ("g2", .265, .048, 168),
    ("r1", .330, .090, 28),           # wet warm reflection (dim, < accent L)
]


def lch_hex(L, C, h):
    lab = _gamut_fit(L, C, h)
    return rgb_to_hex(np.clip(np.round(oklab_to_srgb(lab)), 0, 255).astype(int))


BASE = Palette("neon-alley", [lch_hex(L, C, h) for _, L, C, h in LCH],
               [n for n, *_ in LCH])
AMB = ["a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"]
PLA = ["a0", "a1", "p1", "p2", "p3"]
WARM = ["w1", "w2", "w3", "w4"]

# ---------------------------------------------------------------------------
# camera / world (metres). One-point perspective, camera at X=0, h=EYE.
# ---------------------------------------------------------------------------
S = 1.0                    # resolution scale (0.25 for the thumbnail study)
W = H = 320
F, VX, VY, EYE = 140.0, 154.0, 175.0, 1.6
Z_MOUTH, Z_FAR = 14.0, 18.5


def setup(scale):
    global S, W, H, F, VX, VY
    S = scale
    W = H = int(round(320 * scale))
    F, VX, VY = 140.0 * scale, 154.0 * scale, 175.0 * scale


def P(X, h, z):
    """World -> screen (continuous px)."""
    return VX + X * F / z, VY + (EYE - h) * F / z


class Scene:
    """Indexed canvas + z-buffer + normal id per pixel."""
    NRM = {0: (0, 0, 0), 1: (1, 0, 0), 2: (-1, 0, 0), 3: (0, 1, 0), 4: (0, 0, -1),
           5: (0, -1, 0)}

    def __init__(self, pal):
        self.c = Canvas(W, H, pal, fill="a2")
        self.z = np.full((H, W), np.inf)
        self.n = np.zeros((H, W), np.int8)
        self.mat = np.zeros((H, W), np.int16)      # material tag (for later passes)
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        self.xc, self.yc = xx + 0.5, yy + 0.5

    def world(self):
        z = np.where(np.isfinite(self.z), self.z, 60.0)
        X = (self.xc - VX) * z / F
        h = EYE - (self.yc - VY) * z / F
        return X, h, z

    def _put(self, m, z, col, nid, mat):
        m = m & (z < self.z) & (z > 0.3)
        if callable(col):
            idx = col(m)
            self.c.data[m] = idx[m] if np.ndim(idx) else idx
        else:
            self.c.data[m] = self.c._c(col)
        self.z[m] = z[m] if np.ndim(z) else z
        self.n[m] = nid
        self.mat[m] = mat
        return m

    # axis-aligned world rectangles -------------------------------------
    def xplane(self, X, z0, z1, h0, h1, col, mat=0):
        """Rectangle in the plane X=const (walls, side faces)."""
        dx = self.xc - VX
        with np.errstate(divide="ignore", invalid="ignore"):
            z = np.where(dx * X > 0, X * F / dx, -1.0)
        h = EYE - (self.yc - VY) * z / F
        m = (z >= z0) & (z <= z1) & (h >= h0) & (h <= h1)
        self.u, self.v = z, h
        return self._put(m, z, col, 1 if X < 0 else 2, mat)

    def zplane(self, z, X0, X1, h0, h1, col, mat=0):
        """Rectangle facing the camera at depth z."""
        X = (self.xc - VX) * z / F
        h = EYE - (self.yc - VY) * z / F
        m = (X >= X0) & (X <= X1) & (h >= h0) & (h <= h1)
        self.u, self.v = X, h
        return self._put(m, np.full((H, W), float(z)), col, 4, mat)

    def hplane(self, h, X0, X1, z0, z1, col, mat=0):
        """Horizontal rectangle at height h (ground, slabs, undersides)."""
        dy = self.yc - VY
        with np.errstate(divide="ignore", invalid="ignore"):
            z = np.where(dy * (EYE - h) > 0, (EYE - h) * F / dy, -1.0)
        X = (self.xc - VX) * z / F
        m = (z >= z0) & (z <= z1) & (X >= X0) & (X <= X1)
        self.u, self.v = X, z
        return self._put(m, z, col, 3 if h < EYE else 5, mat)

    def seg(self, a, b, col, mat=0, nid=4):
        """3-D line segment (wires, bars), 1 px, z-tested."""
        (xa, ya), (xb, yb) = P(*a), P(*b)
        pts = line_points(int(math.floor(xa)), int(math.floor(ya)),
                          int(math.floor(xb)), int(math.floor(yb)))
        za, zb = a[2], b[2]
        nn = max(len(pts) - 1, 1)
        ci = self.c._c(col)
        for i, (x, y) in enumerate(pts):
            if 0 <= x < W and 0 <= y < H:
                t = i / nn
                z = 1 / ((1 - t) / za + t / zb)
                if z < self.z[y, x]:
                    self.c.data[y, x] = ci
                    self.z[y, x] = z
                    self.n[y, x] = nid
                    self.mat[y, x] = mat

    def sprite(self, rows, x0, y0, z, cmap, mat=0):
        """2-D silhouette (list of strings) placed at depth z."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in cmap:
                    x, y = x0 + i, y0 + j
                    if 0 <= x < W and 0 <= y < H and z < self.z[y, x]:
                        self.c.data[y, x] = self.c._c(cmap[ch])
                        self.z[y, x] = z
                        self.n[y, x] = 4
                        self.mat[y, x] = mat


def lv(ramp, k):
    """Ramp colour index at level k (clamped), vectorised."""
    ids = np.array([BASE.index(c) for c in ramp], np.uint8)
    return ids[np.clip(k, 0, len(ids) - 1)]


# material tags
M_WALL, M_GROUND, M_SKY, M_SHUT, M_WIN, M_NEON, M_LAMP, M_FIG, M_SCOOT, M_WIRE, \
    M_POLE, M_AC, M_BAL, M_PLANT, M_GLASS, M_FAR, M_DOOR = range(1, 18)

# ---------------------------------------------------------------------------
# houses: (z0, z1, X, height, plaster?) per side
# ---------------------------------------------------------------------------
RIGHT = [(0.6, 4.2, 2.00, 13.0, 0), (4.2, 8.0, 1.85, 11.0, 1),
         (8.0, 11.0, 2.00, 9.6, 0), (11.0, Z_MOUTH, 1.90, 8.4, 1)]
LEFT = [(0.6, 3.6, -2.00, 14.0, 1), (3.6, 7.2, -1.80, 10.4, 0),
        (7.2, 10.5, -2.00, 12.0, 1), (10.5, Z_MOUTH, -1.90, 9.0, 0)]
SIGN = dict(z=5.0, X0=1.15, X1=1.80, h0=2.65, h1=4.55)
LAMP = (-1.2, 5.6, 15.6)               # cross-street lamp head (X, h, z)


def wall_col(sc, plaster):
    """Base wall colour from world height (+ grime streaks, storey bands)."""
    ramp = PLA if plaster else AMB

    def f(m):
        h, z = sc.v, sc.u
        k = np.where(h < 3.1, 3, np.where(h < 6.3, 2, 1))
        if not plaster:
            k = k + 0
        band = (np.abs(h - 3.15) < 0.12) | (np.abs(h - 6.35) < 0.10)   # floor slabs
        k = np.where(band, k - 1, k)
        grime = (np.sin(z * 9.1) * np.sin(z * 3.7 + 1) > 0.55) & (h > 3.2) & ((h % 3.2) < 1.4)
        k = np.where(grime, k - 1, k)
        return lv(ramp, k)
    return f


def build(scale=1.0, detail=True):
    setup(scale)
    sc = Scene(BASE)
    # sky (narrow slit), faint city glow toward the horizon
    yy = sc.yc
    sky = np.where(yy < VY - 120 * S, lv(AMB, 2), np.where(yy < VY - 70 * S, lv(AMB, 3),
                                                           lv(AMB, 4)))
    sc.c.data[:] = sky
    sc.mat[:] = M_SKY
    # far facade across the cross street (lit, foggy)
    sc.zplane(Z_FAR, -14, 14, 0, 10.5, "a5", M_FAR)
    for i, (x0, x1) in enumerate([(-6, -4.2), (-3.4, -2.2), (-1.0, 0.4), (1.2, 2.6),
                                  (3.4, 4.8)]):
        for hh in (3.6, 6.8):
            sc.zplane(Z_FAR - 0.01, x0, x1, hh, hh + 1.5, "a7" if (i + int(hh)) % 3 else "a8",
                      M_WIN)
    sc.zplane(Z_FAR - 0.02, -14, 14, 2.6, 2.9, "a4", M_FAR)           # awning line
    # cross-street ground
    sc.hplane(0, -14, 14, Z_MOUTH - 0.2, Z_FAR, "a5", M_GROUND)
    # alley ground
    sc.hplane(0, -2.1, 2.1, 0.3, Z_MOUTH, "a2", M_GROUND)
    # houses
    for side in (LEFT, RIGHT):
        for z0, z1, X, Hh, pl in side:
            sc.xplane(X, z0, z1, 0, Hh, wall_col(sc, pl), M_WALL)
            # end faces where a house steps out from its neighbour
            sc.zplane(z0, min(X, np.sign(X) * 2.0), max(X, np.sign(X) * 2.0), 0, Hh, "a1",
                      M_WALL)
            # roof parapet lip
            sc.xplane(X - np.sign(X) * 0.15, z0, z1, Hh - 0.25, Hh, "a1", M_WALL)
    if not detail:
        return sc
    details(sc)
    return sc


def shutter(sc, X, z0, z1, h1=2.8):
    """Rolling steel shutter: horizontal ridges every 0.12 m (world-space)."""
    def f(m):
        r = (sc.v % 0.12) < 0.035
        return np.where(r, lv(AMB, 2), lv(AMB, 3))
    sc.xplane(X - np.sign(X) * 0.02, z0, z1, 0.05, h1, f, M_SHUT)
    sc.xplane(X - np.sign(X) * 0.05, z0 - 0.05, z1 + 0.05, h1, h1 + 0.28, "a2", M_SHUT)  # box


def window(sc, X, z0, z1, h0, h1, lit=None):
    s = np.sign(X)
    sc.xplane(X - s * 0.03, z0 - 0.08, z1 + 0.08, h0 - 0.1, h1 + 0.08, "a1", M_WALL)  # frame
    col = lit or "a0"
    sc.xplane(X - s * 0.04, z0, z1, h0, h1, col, M_WIN if lit else M_GLASS)
    # bars (security grille)
    zz = z0
    while zz < z1:
        sc.seg((X - s * 0.06, h0, zz), (X - s * 0.06, h1, zz), "a1", M_WALL)
        zz += 0.18


def balcony(sc, X, z0, z1, h, depth=0.75):
    s = np.sign(X)
    Xi = X - s * depth
    lo, hi = sorted((X, Xi))
    sc.hplane(h, lo, hi, z0, z1, "a1", M_BAL)                       # underside
    sc.xplane(Xi, z0, z1, h, h + 0.14, "a3", M_BAL)                 # slab edge
    sc.zplane(z0, lo, hi, h, h + 0.14, "a2", M_BAL)
    top = h + 1.05
    for zz in np.arange(z0 + 0.05, z1, 0.14):
        sc.seg((Xi, h + 0.14, zz), (Xi, top, zz), "a1", M_BAL)
    for XX in np.arange(lo + 0.05, hi, 0.14):
        sc.seg((XX, h + 0.14, z0 + 0.02), (XX, top, z0 + 0.02), "a1", M_BAL)
    sc.seg((Xi, top, z0), (Xi, top, z1), "a3", M_BAL)
    sc.seg((X, top, z0), (Xi, top, z0), "a3", M_BAL)


def ac_unit(sc, X, z0, h0, drip=False):
    s = np.sign(X)
    Xi = X - s * 0.32
    lo, hi = sorted((X, Xi))
    z1, h1 = z0 + 0.8, h0 + 0.58

    def front(m):
        u, v = sc.u, sc.v
        r = np.hypot((u - (z0 + 0.5)) / 1.0, v - (h0 + 0.29))
        grille = (r < 0.22) & ((r * 40).astype(int) % 2 == 0)
        return np.where(grille, lv(AMB, 2), np.where(r < 0.24, lv(AMB, 3), lv(AMB, 4)))
    sc.xplane(Xi, z0, z1, h0, h1, front, M_AC)
    sc.zplane(z0, lo, hi, h0, h1, "a3", M_AC)
    sc.hplane(h0, lo, hi, z0, z1, "a1", M_AC)
    sc.hplane(h1, lo, hi, z0, z1, "a5", M_AC)
    # bracket
    sc.seg((Xi, h0 - 0.02, z0 + 0.1), (X, h0 - 0.35, z0 + 0.1), "a0", M_AC)
    sc.seg((Xi, h0 - 0.02, z1 - 0.1), (X, h0 - 0.35, z1 - 0.1), "a0", M_AC)
    return (Xi, h0, z0 + 0.15)


def pole(sc, X, z, h1):
    """Concrete utility pole (square post), + cross arm."""
    w = 0.13
    sc.zplane(z - w, X - w, X + w, 0, h1, lambda m: np.where(
        np.abs(sc.u - (X + w)) < 0.05, lv(AMB, 3), np.where(
            ((sc.v * 2.2).astype(int) % 5 == 0), lv(AMB, 0), lv(AMB, 1))), M_POLE)
    sc.xplane(X + w, z - w, z + w, 0, h1, "a2", M_POLE)
    sc.zplane(z - w - 0.01, X - 0.9, X + 0.9, 5.2, 5.32, "a1", M_POLE)   # cross arm
    sc.zplane(z - w - 0.01, X - 0.7, X + 0.7, 6.0, 6.1, "a1", M_POLE)


def catenary(sc, a, b, sag, col="a0", n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        p = [a[k] + (b[k] - a[k]) * t for k in range(3)]
        p[1] -= sag * 4 * t * (1 - t)
        pts.append(tuple(p))
    for p, q in zip(pts, pts[1:]):
        sc.seg(p, q, col, M_WIRE)


def wires(sc, rng):
    tangle = (-1.55, 5.6, 4.0)
    # bundle hugging the left wall toward the vanishing point
    for k in range(7):
        a = (tangle[0] + rng.uniform(-.15, .15), tangle[1] + rng.uniform(-.5, .5), tangle[2])
        b = (-1.85 + rng.uniform(-.05, .1), 5.0 + rng.uniform(-.6, 1.2), 9.5 + rng.uniform(0, 4))
        catenary(sc, a, b, rng.uniform(0.2, 0.7))
    # toward the camera (out of frame)
    for k in range(6):
        a = (tangle[0] + rng.uniform(-.15, .15), tangle[1] + rng.uniform(-.4, .4), tangle[2])
        b = (-1.9 + rng.uniform(0, 0.6), 4.6 + rng.uniform(0, 2.5), 1.2)
        catenary(sc, a, b, rng.uniform(0.1, 0.5))
    # across the alley
    for k in range(5):
        a = (tangle[0], tangle[1] + rng.uniform(-.4, .5), tangle[2])
        b = (1.85, 5.2 + rng.uniform(-.6, 1.6), tangle[2] + rng.uniform(0.5, 4.5))
        catenary(sc, a, b, rng.uniform(0.3, 0.9))
    for zz, hh in ((8.6, 6.2), (10.2, 5.6), (12.4, 6.6), (9.3, 7.0)):
        catenary(sc, (-2.0, hh + rng.uniform(-.3, .3), zz), (1.9, hh + rng.uniform(-.4, .4), zz),
                 rng.uniform(.4, .9))
    # coils at the tangle
    cx, cy = P(tangle[0], tangle[1], tangle[2])
    for i in range(10):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(1.5, 4.5) * S
        sc.c.ellipse(int(cx - r + math.cos(a)), int(cy - r * 0.6), int(2 * r), int(r * 1.2), "a0")


# --- tiny glyphs for the sign: 5x7, 1-px neon strokes ----------------------
GLYPH = {
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}

FIGURE = [  # umbrella + person from behind (back view), 13x24
    "....aaaaa....",
    "..aaaaaaaaa..",
    ".aaaaaaaaaaa.",
    "aaaaaaaaaaaaa",
    "b.b..b|b..b.b",
    "......|......",
    ".....bbb.....",
    ".....bbb.....",
    "....bbbbb....",
    "....bbbbb....",
    "...bbbbbbb...",
    "...bbbbbbb...",
    "...bbbbbbb...",
    "...bbbbbbb...",
    "....bbbbb....",
    "....bbbbb....",
    "....bb.bb....",
    "....bb.bb....",
    "....bb.bb....",
    "....bb.bb....",
    "....bb.bb....",
    "....b...b....",
]

SCOOTER = [  # parked, seen from behind-left, 18x22
    "..r..........r....",
    "..k..........k....",
    "...k........k.....",
    "...kkkkkkkkkk.....",
    ".......kk.........",
    ".......kk.........",
    "....sssssssss.....",
    "...sssssssssss....",
    "...skkkkkkkkks....",
    "..kkkkkkkkkkkkk...",
    "..kkkkkkkkkkkkk...",
    "..kkkkktkkkkkkk...",
    "...kkkkkkkkkkk....",
    "....kkkkkkkkk.....",
    ".....kkkkkkk......",
    "......kkkkk.......",
    "......kkkkk.......",
    "......kkkkk.......",
    "......kkkkk.......",
    ".......kkk........",
    ".......kkk........",
]


def details(sc):
    rng = np.random.default_rng(11)
    # ground: wet concrete with a central drain line and patches
    def ground(m):
        X, z = sc.u, sc.v
        k = np.full(X.shape, 2)
        patch = (np.sin(X * 3.1 + z * 0.9) * np.sin(z * 1.7) > 0.45)
        k = np.where(patch, 1, k)
        drain = np.abs(X - 0.15) < 0.05
        k = np.where(drain, 1, k)
        return lv(AMB, k)
    sc.z[sc.mat == M_GROUND] = np.inf
    sc.hplane(0, -2.1, 2.1, 0.3, Z_MOUTH, ground, M_GROUND)
    # step / curb strips at the wall feet
    sc.hplane(0.12, 1.55, 2.0, 0.3, Z_MOUTH, "a3", M_GROUND)
    sc.xplane(1.55, 0.3, Z_MOUTH, 0, 0.12, "a1", M_GROUND)
    sc.hplane(0.12, -2.0, -1.6, 0.3, Z_MOUTH, "a3", M_GROUND)
    sc.xplane(-1.6, 0.3, Z_MOUTH, 0, 0.12, "a1", M_GROUND)

    # right side --------------------------------------------------------
    shutter(sc, 2.0, 1.0, 3.9)
    balcony(sc, 2.0, 0.6, 3.7, 3.35)
    window(sc, 2.0, 1.4, 3.0, 6.9, 8.4)
    ac_unit(sc, 2.0, 2.0, 9.6)
    shutter(sc, 1.85, 4.5, 7.7)                           # pho shop, closed
    window(sc, 1.85, 4.8, 6.0, 4.0, 5.4)
    window(sc, 1.85, 6.4, 7.6, 4.0, 5.4)
    ac_unit(sc, 1.85, 5.6, 6.4)
    window(sc, 1.85, 5.0, 7.0, 7.6, 8.9)
    shutter(sc, 2.0, 8.4, 10.6)
    balcony(sc, 2.0, 8.2, 10.8, 3.3, 0.6)
    window(sc, 2.0, 8.7, 10.2, 6.6, 7.9, lit="c1")        # cool tv window
    shutter(sc, 1.9, 11.4, 13.6)
    window(sc, 1.9, 11.6, 13.2, 4.2, 5.4)
    # left side ---------------------------------------------------------
    sc.xplane(-1.98, 1.2, 3.2, 0, 2.6, "a1", M_DOOR)        # iron gate
    for zz in np.arange(1.25, 3.2, 0.16):
        sc.seg((-1.96, 0.05, zz), (-1.96, 2.5, zz), "a3", M_DOOR)
    balcony(sc, -2.0, 0.6, 3.4, 3.4)
    ac_unit(sc, -2.0, 1.6, 6.6)
    ac_unit(sc, -2.0, 2.6, 9.9)
    shutter(sc, -1.8, 3.9, 6.9)
    window(sc, -1.8, 4.2, 5.4, 4.0, 5.3, lit="a6")
    balcony(sc, -1.8, 3.8, 7.0, 6.4, 0.6)
    drip_src = ac_unit(sc, -1.8, 5.8, 4.3)
    sc.xplane(-1.98, 7.6, 9.0, 0, 2.5, "a1", M_DOOR)
    window(sc, -2.0, 7.8, 9.8, 3.7, 5.0)
    balcony(sc, -2.0, 7.4, 10.2, 6.5, 0.55)
    shutter(sc, -1.9, 10.8, 13.5)
    window(sc, -1.9, 11.0, 13.0, 3.9, 5.1, lit="a7")
    # potted plants along the left curb
    for zz in (2.2, 2.7, 3.15, 8.0, 8.5):
        sc.zplane(zz, -1.95, -1.6, 0.12, 0.42, "a2", M_PLANT)
        def leaf(m, zz=zz):
            return np.where(((sc.u * 13 + sc.v * 7).astype(int) % 3 == 0), lv(["g1", "g2"], 1),
                            lv(["g1", "g2"], 0))
        sc.zplane(zz - 0.01, -2.0, -1.5, 0.42, 0.85 + 0.15 * math.sin(zz * 5), leaf, M_PLANT)
    # utility pole + wires
    pole(sc, -1.55, 4.0, 7.4)
    wires(sc, rng)
    # cross-street lamp
    lx, lh, lz = LAMP
    sc.zplane(lz, lx - 0.06, lx + 0.06, 0, lh, "a3", M_LAMP)
    sc.zplane(lz - 0.01, lx - 0.06, lx + 0.7, lh, lh + 0.1, "a3", M_LAMP)
    sc.zplane(lz - 0.02, lx + 0.35, lx + 0.85, lh - 0.12, lh, "c3", M_LAMP)
    # sign: dark box + neon
    s = SIGN
    sc.zplane(s["z"], s["X0"], s["X1"], s["h0"], s["h1"], "a0", M_NEON)
    sc.zplane(s["z"] + 0.01, s["X1"], 1.85, 3.5, 3.62, "a1", M_NEON)   # bracket
    sc.zplane(s["z"] + 0.01, s["X1"], 1.85, 4.3, 4.4, "a1", M_NEON)
    sc.drip_src = drip_src
    # scooter under the sign, figure mid-alley
    zx = 4.3
    x0, y0 = P(1.0, 1.15, zx)
    sc.sprite(SCOOTER, int(x0), int(y0), zx, {"k": "a0", "s": "a1", "r": "a1", "t": "a2"},
              M_SCOOT)
    zf = 10.6
    x0, y0 = P(-0.55, 2.05, zf)
    sc.sprite(FIGURE, int(x0), int(y0), zf, {"a": "a1", "b": "a0", "|": "a1"}, M_FIG)


def neon_layer(sc):
    """Paint the sign's tubes + letters (on top, no z). Returns slot masks."""
    s = SIGN
    (xa, ya) = P(s["X0"], s["h1"], s["z"])
    (xb, yb) = P(s["X1"], s["h0"], s["z"])
    x0, y0, x1, y1 = int(math.ceil(xa)), int(math.ceil(ya)), int(xb), int(yb)
    c = sc.c
    border = np.zeros((H, W), bool)
    border[y0:y1, x0] = border[y0:y1, x1 - 1] = True
    border[y0, x0:x1] = border[y1 - 1, x0:x1] = True
    letters = np.zeros((H, W), bool)
    last = np.zeros((H, W), bool)
    bw = x1 - x0
    gx = x0 + (bw - 5) // 2
    gy = y0 + 4
    for li, ch in enumerate("PHO"):
        for j, row in enumerate(GLYPH[ch]):
            for i, v in enumerate(row):
                if v == "#":
                    (last if li == 2 else letters)[gy + j, gx + i] = True
        gy += 9
    # small bowl icon under the word
    by = gy + 1
    for i in range(-2, 3):
        letters[by + 2, gx + 2 + i] = True
    letters[by + 1, gx] = letters[by + 1, gx + 4] = True
    letters[by, gx - 1] = letters[by, gx + 5] = True
    for i in range(3):
        letters[by - 2 - (i % 2), gx + 1 + i] = True               # steam
    c.data[border] = c._c("n1")
    c.data[letters] = c._c("n2")
    c.data[last] = c._c("n2")
    # hot cores: centre of the letters
    core = letters & (np.roll(letters, 1, 0) | np.roll(letters, -1, 0)) & \
        (np.roll(letters, 1, 1) | np.roll(letters, -1, 1))
    c.data[core] = c._c("n3")
    sc.mat[border | letters | last] = M_NEON
    sc.z[border | letters | last] = s["z"] - 0.02
    return dict(box=(x0, y0, x1, y1), border=border, letters=letters, last=last)


# ---------------------------------------------------------------------------
# lighting (fields in world space -> palette LUT ramps)
# ---------------------------------------------------------------------------
def lit_map(n=4):
    cand = AMB + PLA + WARM + ["g1", "g2"]
    luts = [toward_lut(BASE, "w4", 0.22 * k, 0.045 * k, candidates=cand, monotone=True,
                       exclude=["n1", "n2", "n3", "c3", "c2"]) for k in range(1, n + 1)]
    return RampMap(luts, "neon")


def cool_map(n=3):
    cand = AMB + PLA + ["c1", "c2"]
    luts = [toward_lut(BASE, "c1", 0.25 * k, 0.05 * k, candidates=cand, monotone=True,
                       exclude=["n1", "n2", "n3", "c3"]) for k in range(1, n + 1)]
    return RampMap(luts, "cool")


def fog_map(n=4):
    cand = AMB + PLA + ["c1"]
    luts = [toward_lut(BASE, "a6", 0.2 * k, 0.0, candidates=cand, monotone=False,
                       exclude=["n1", "n2", "n3", "c3", "c2", "c1"]) for k in range(1, n + 1)]
    return RampMap(luts, "fog")


def dark_map(n=2):
    luts = [toward_lut(BASE, "a0", 0.3 * k, -0.04 * k, candidates=AMB + PLA + ["g1"],
                       monotone=True, exclude=["n1", "n2", "n3", "c3"]) for k in range(1, n + 1)]
    return RampMap(luts, "dark")


def point_field(sc, src, power, normal_bias=0.35, d0=1.0):
    X, h, z = sc.world()
    I = np.zeros((H, W))
    pts = src if isinstance(src[0], (tuple, list)) else [src]
    for (lx, lh, lz) in pts:
        dx, dh, dz = lx - X, lh - h, lz - z
        d = np.sqrt(dx * dx + dh * dh + dz * dz) + 1e-6
        ndot = np.zeros_like(d)
        for nid, (nx, nh, nz) in Scene.NRM.items():
            m = sc.n == nid
            if nid == 0:
                ndot[m] = 1
            else:
                ndot[m] = (nx * dx[m] + nh * dh[m] + nz * dz[m]) / d[m]
        lam = normal_bias + (1 - normal_bias) * np.clip(ndot, 0, 1)
        lam = np.where(ndot < -0.2, 0.0, lam)
        I += lam / (1 + (d / d0) ** 2)
    return power * I / len(pts)


def light(sc):
    X, h, z = sc.world()
    sky = sc.mat == M_SKY
    keep = ["n1", "n2", "n3", "c3"]
    # 1) ambient: walls darker with height, near pixels darker (vignette-ish)
    up = np.clip((h - 7.0) / 6.0, 0, 1) * (~sky)
    apply_field(sc.c, up, dark_map(2), soft=0.3, mask=~sky, protect=keep)
    # 2) depth fog toward the cross street
    d = np.clip((z - 3.0) / (Z_FAR - 3.0), 0, 1)
    fogf = (1 - np.exp(-2.2 * d)) / (1 - math.exp(-2.2))
    fogf = np.where(sky, 0.55, fogf * 0.95)
    apply_field(sc.c, fogf, fog_map(4), soft=0.3, protect=keep)
    # 3) cool lamp light at the mouth (ground sheen, wall ends, facade)
    lx, lh, lz = LAMP
    cool = point_field(sc, (lx + 0.6, lh - 0.1, lz - 0.02), 14.0, 0.5, 1.0)
    apply_field(sc.c, np.clip(cool, 0, 1), cool_map(3), soft=0.6, protect=keep)
    # 4) warm neon (line light along the sign)
    s = SIGN
    pts = [((s["X0"] + s["X1"]) / 2, hh, s["z"] - 0.1) for hh in np.linspace(s["h0"] + .2,
                                                                         s["h1"] - .2, 5)]
    warm = point_field(sc, pts, 2.2, 0.3, 0.55)
    warm = np.where(sc.mat == M_NEON, 0, warm)
    sc.warm = warm
    apply_field(sc.c, np.clip(warm, 0, 1), lit_map(4), soft=0.55, protect=keep)
    # 5) lamp halo in the air (fog glow around the lamp head)
    hx, hy = P(lx + 0.6, lh - 0.06, lz)
    yy, xx = sc.yc, sc.xc
    r = np.hypot(xx - hx, (yy - hy) * 1.15)
    halo = np.clip(1 - r / (26 * S), 0, 1) ** 1.6
    apply_field(sc.c, halo, cool_map(3), soft=0.8, mask=sc.z > 13.5, protect=keep)


def reflections(sc, neon):
    """Wet ground: lights stretch into long vertical streaks; mouth sheen."""
    ground = (sc.mat == M_GROUND)
    src = sc.c.copy()
    # neon: mirror about the sign's ground line, stretched, dashed
    x0, y0, x1, y1 = neon["box"]
    gy = int(P(1.5, 0, SIGN["z"])[1])
    to_r1 = toward_lut(BASE, "r1", 1.0, 0.0, candidates=["r1", "w3", "w2", "w4"],
                       monotone=False)
    darker = RampMap([to_r1, toward_lut(BASE, "w2", 1.0, 0, candidates=["w2", "w1"])], "refl")
    lights_only = Canvas(W, H, BASE)
    m = sc.mat == M_NEON
    lights_only.data[m & (src.data != BASE.index("a0"))] = src.data[m & (src.data !=
                                                                        BASE.index("a0"))]
    reflection(sc.c, (x0 - 1, gy, x1 - x0 + 2, H - gy), gy, ripple=(1, 7), darken_map=darker,
               mask=ground, source=lights_only, bright_only=0.5, stretch=1.0, dashes=(3, 1),
               fade=0.6, strength=1.0)
    # lamp + mouth glow: long streak down the alley centre
    gy2 = int(P(0, 0, Z_MOUTH)[1]) + 1
    lamp_only = Canvas(W, H, BASE)
    bright = np.isin(src.data, [BASE.index(c) for c in ("c3", "c2", "c1", "a8", "a7")]) & \
        (sc.z > 12)
    lamp_only.data[bright] = src.data[bright]
    to_cool = toward_lut(BASE, "a6", 0.5, -0.06, candidates=AMB + ["c1"], monotone=True)
    reflection(sc.c, (0, gy2, W, H - gy2), gy2, ripple=(1, 9), darken_map=to_cool,
               mask=ground, source=lamp_only, bright_only=0.4, stretch=3.0, dashes=(2, 1),
               fade=0.85, strength=0.8)


def thumb_stage():
    """Value study at 80x80: flat geometry only, 5 values."""
    sc = build(0.25, detail=False)
    light(sc)
    return sc


def full_scene():
    sc = build(1.0, detail=True)
    light(sc)
    neon = neon_layer(sc)
    reflections(sc, neon)
    return sc, neon


def main(stage="full"):
    WIP.mkdir(exist_ok=True)
    if stage == "thumb":
        sc = thumb_stage()
        save_png(sc.c, WIP / "01_value_thumb.png", scale=8)
        return
    if stage == "block":
        sc = build(1.0, detail=False)
        light(sc)
        save_png(sc.c, WIP / "02_blockin.png", scale=2)
        return
    sc, neon = full_scene()
    save_png(sc.c, WIP / "03_detail.png", scale=2)
    save_png(sc.c, OUT / "master_static.png", scale=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "full")
