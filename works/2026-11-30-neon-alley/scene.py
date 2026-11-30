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
            if np.ndim(idx):
                m = m & (idx != TRANSPARENT)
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
LEFT = [(0.6, 3.6, -2.00, 14.0, 0), (3.6, 7.2, -1.80, 10.4, 1),
        (7.2, 10.5, -2.00, 12.0, 1), (10.5, Z_MOUTH, -1.90, 9.0, 0)]
SIGN = dict(z=5.0, X0=1.15, X1=1.80, h0=2.65, h1=4.55)
LAMP = (-1.2, 6.3, 15.6)               # cross-street lamp head (X, h, z)


def wall_col(sc, plaster):
    """Base wall colour from world height (+ grime streaks, storey bands)."""
    ramp = PLA if plaster else AMB

    def f(m):
        h, z = sc.v, sc.u
        k = np.where(h < 3.1, 4, np.where(h < 6.3, 3, 2))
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
            col = "a7" if (i + int(hh)) % 3 else "a8"
            if hh > 5 and i in (1, 2, 3):
                col = "c2"                     # lit flats across the street
            sc.zplane(Z_FAR - 0.01, x0, x1, hh, hh + (2.0 if col == 'c2' else 1.5), col, M_WIN)
            sc.zplane(Z_FAR - 0.015, x0, x1, hh + 0.7, hh + 0.8, "a5", M_WIN)   # mullion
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
        r = ((sc.v % 0.12) < 0.035) & (sc.u < 7.5)
        near = sc.u < 4.0                       # foreground shutters stay a frame
        return np.where(r, lv(AMB, 3 - near), lv(AMB, 4 - near))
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
    # ground: wet concrete slabs (joints every 1.1 m), a drain line
    def ground(m):
        X, z = sc.u, sc.v
        k = np.where(z > 5, 3, 2)
        joint = ((z % 1.1) < 0.05) | (np.abs(X - 0.15) < 0.05)
        k = np.where(joint, 1, k)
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
    # potted plants along the left curb (pots + leaf clusters, world noise)
    for zz in (2.0, 2.45, 2.95, 8.0, 8.4):
        sc.zplane(zz, -1.95, -1.68, 0.12, 0.40, "a2", M_PLANT)
        sc.zplane(zz - 0.005, -1.95, -1.68, 0.36, 0.40, "a3", M_PLANT)

        def leaf(m, zz=zz):
            u, v = sc.u, sc.v
            cx, cy = -1.82, 0.62 + 0.08 * math.sin(zz * 5)
            r = np.hypot((u - cx) / 0.24, (v - cy) / 0.26)
            hsh = np.sin(np.floor(u * 34) * 12.99 + np.floor(v * 34) * 78.23 + zz) * 43758.5
            q = hsh - np.floor(hsh)
            k = np.where((q > 0.8) & (v > cy), 2, np.where((q > 0.35) & (r < 0.75), 1, 0))
            return np.where(r < 1.0 - 0.3 * (q < 0.25), lv(["a0", "g1", "g2"], k), 255)
        sc.zplane(zz - 0.01, -2.1, -1.5, 0.38, 0.95, leaf, M_PLANT)
    # utility pole + wires
    pole(sc, -1.55, 4.0, 7.4)
    wires(sc, rng)
    # cross-street lamp
    lx, lh, lz = LAMP
    sc.zplane(lz, lx - 0.06, lx + 0.06, 0, lh, "a3", M_LAMP)
    sc.zplane(lz - 0.01, lx - 0.06, lx + 0.7, lh, lh + 0.1, "a3", M_LAMP)
    sc.zplane(lz - 0.02, lx + 0.30, lx + 0.95, lh - 0.22, lh, "c2", M_LAMP)
    sc.zplane(lz - 0.03, lx + 0.38, lx + 0.85, lh - 0.16, lh - 0.04, "c3", M_LAMP)
    # sign: dark box + neon
    s = SIGN
    sc.zplane(s["z"], s["X0"], s["X1"], s["h0"], s["h1"], "a0", M_NEON)
    sc.zplane(s["z"] + 0.01, s["X1"], 1.85, 3.5, 3.62, "a1", M_NEON)   # bracket
    sc.zplane(s["z"] + 0.01, s["X1"], 1.85, 4.3, 4.4, "a1", M_NEON)
    sc.drip_src = drip_src
    # scooter under the sign (world primitives -> lit by the neon), figure
    scooter(sc, 0.12, 4.2)
    zf = 10.6
    x0, y0 = P(-0.55, 2.05, zf)
    sc.sprite(FIGURE, int(x0), int(y0), zf, {"a": "a1", "b": "a0", "|": "a1"}, M_FIG)


def scooter(sc, X0, z):
    """Scooter parked nose-to-wall (common in a hem): its side profile faces
    the camera on the plane z. u = metres from the rear, v = height."""
    def side(m):
        u, v = sc.u - X0, sc.v
        wr, wf = np.hypot(u - 0.28, v - 0.24), np.hypot(u - 1.52, v - 0.24)
        wheel = (wr < 0.24) | (wf < 0.24)
        hub = (wr < 0.08) | (wf < 0.08)
        top = 0.84 - 0.42 * ((u - 0.52) / 0.5) ** 2
        bot = 0.30 + 0.22 * np.clip((0.3 - u) / 0.3, 0, 1)
        body = (u > 0.02) & (u < 1.02) & (v > bot) & (v < top)
        board = (u > 0.55) & (u < 1.30) & (v > 0.22) & (v < 0.38)
        sh = 1.22 + (v - 0.3) * 0.25
        shield = (u > sh) & (u < sh + 0.2) & (v > 0.24) & (v < 1.0)
        fork = (u > 1.42) & (u < 1.50) & (v > 0.2) & (v < 0.9) & (np.abs(u - (1.43 + (0.9 - v) * 0.12)) < 0.05)
        seat = (u > 0.08) & (u < 0.92) & (v >= top - 0.01) & (v < top + 0.09)
        stem = (u > sh + 0.05) & (u < sh + 0.16) & (v >= 1.0) & (v < 1.16)
        k = np.full(u.shape, TRANSPARENT, np.int64)
        k[body | board | shield | stem | fork] = BASE.index("a1")
        k[body & (v > top - 0.06)] = BASE.index("a2")
        k[(u > 0.02) & (u < 0.12) & (v > 0.5) & (v < 0.62)] = BASE.index("a3")   # tail lamp (off)
        k[seat] = BASE.index("a0")
        k[wheel] = BASE.index("a0")
        k[hub] = BASE.index("a2")
        return k
    sc.zplane(z, X0, X0 + 1.9, 0, 1.25, side, M_SCOOT)
    hx = X0 + 1.22 + 0.7 * 0.25 + 0.1
    sc.seg((hx, 1.14, z - 0.32), (hx, 1.14, z + 0.02), "a0", M_SCOOT)          # handlebar
    sc.seg((hx - 0.02, 1.14, z - 0.05), (hx - 0.08, 1.30, z - 0.05), "a0", M_SCOOT)
    sc.seg((hx - 0.12, 1.31, z - 0.05), (hx - 0.05, 1.31, z - 0.05), "a2", M_SCOOT)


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
    inner = np.zeros((H, W), bool)             # 2-px tube: hot inner line
    inner[y0 + 1:y1 - 1, x0 + 1] = inner[y0 + 1:y1 - 1, x1 - 2] = True
    inner[y0 + 1, x0 + 1:x1 - 1] = inner[y1 - 2, x0 + 1:x1 - 1] = True
    letters = np.zeros((H, W), bool)
    last = np.zeros((H, W), bool)
    bw = x1 - x0
    gx = x0 + (bw - 5) // 2
    gy = y0 + max(4, ((y1 - y0) - 33) // 2)
    for li, ch in enumerate("PHO"):
        for j, row in enumerate(GLYPH[ch]):
            for i, v in enumerate(row):
                if v == "#":
                    (last if li == 2 else letters)[gy + j, gx + i] = True
        gy += 9
    # small bowl icon under the word: rim, body, foot + chopsticks (no "face")
    by = gy + 2
    for i in range(-1, 6):
        letters[by, gx + i] = True
    letters[by + 1, gx] = letters[by + 1, gx + 4] = True
    for i in range(1, 4):
        letters[by + 2, gx + i] = True
    for j in range(1, 4):
        letters[by - j, gx + 2 + j] = True
    c.data[border] = c._c("n1")
    c.data[inner] = c._c("n2")
    border |= inner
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
    apply_field(sc.c, up, dark_map(2), soft=0.12, mask=~sky, protect=keep)
    # 2) depth fog toward the cross street
    d = np.clip((z - 3.0) / (Z_FAR - 3.0), 0, 1)
    fogf = (1 - np.exp(-2.2 * d)) / (1 - math.exp(-2.2))
    fogf = np.where(sky, 0.55, fogf * 0.95)
    apply_field(sc.c, fogf, fog_map(4), soft=0.12, protect=keep)
    # 2b) frame edges darker: the near walls/ground frame the focal area
    near = np.clip((4.0 - z) / 3.0, 0, 1) * 0.5 + np.clip((h - 9.0) / 5.0, 0, 0.5)
    apply_field(sc.c, np.clip(near, 0, 1), dark_map(2), soft=0.12, mask=~sky, protect=keep)
    # 3) cool lamp light at the mouth (ground sheen, wall ends, facade)
    lx, lh, lz = LAMP
    cool = point_field(sc, (lx + 0.6, lh - 0.1, lz - 0.02), 7.0, 0.5, 1.0)
    apply_field(sc.c, np.clip(cool, 0, 1), cool_map(3), soft=0.3, protect=keep)
    # 4) warm neon (line light along the sign)
    s = SIGN
    pts = [((s["X0"] + s["X1"]) / 2, hh, s["z"] - 0.1) for hh in np.linspace(s["h0"] + .2,
                                                                         s["h1"] - .2, 5)]
    warm = point_field(sc, pts, 1.3, 0.3, 1.0)
    warm = np.where(sc.mat == M_NEON, 0, warm)
    sc.warm = warm
    apply_field(sc.c, np.clip(warm, 0, 1), lit_map(4), soft=0.35, protect=keep)
    # 5) lamp halo in the air (fog glow around the lamp head)
    hx, hy = P(lx + 0.6, lh - 0.06, lz)
    yy, xx = sc.yc, sc.xc
    r = np.hypot(xx - hx, (yy - hy) * 1.15)
    halo = np.clip(1 - r / (10 * S), 0, 1) ** 1.5
    apply_field(sc.c, halo, cool_map(3), soft=0.4, mask=sc.z > 13.5, protect=keep)
    from studio.fx import cone
    cone(sc.c, (hx, hy + 1), 92, 52, 62 * S, cool_map(2), falloff="smooth", soft=0.35,
         edge=0.5, strength=0.9, mask=sc.z > 13.5, protect=keep)
    post_light(sc)


def post_light(sc):
    """Silhouettes painted after the light pass (z-tested, slightly nearer
    than their first pass): the lamp post stays dark against its own glow and
    the far windows keep their frames."""
    lx, lh, lz = LAMP
    d = 0.06
    sc.zplane(lz - d, lx - 0.07, lx + 0.07, 0, lh + 0.05, "a4", M_LAMP)
    sc.zplane(lz - d, lx - 0.07, lx + 0.85, lh, lh + 0.1, "a4", M_LAMP)
    sc.zplane(lz - d, lx - 0.13, lx + 0.13, 0, 0.6, "a4", M_LAMP)
    sc.zplane(lz - d - 0.01, lx + 0.32, lx + 0.92, lh - 0.18, lh, "c2", M_LAMP)
    sc.zplane(lz - d - 0.02, lx + 0.40, lx + 0.84, lh - 0.14, lh - 0.07, "c3", M_LAMP)
    for x0, x1 in [(-6, -4.2), (-3.4, -2.2), (-1.0, 0.4), (1.2, 2.6), (3.4, 4.8)]:
        for hh in (6.8,):
            zz = Z_FAR - 0.1
            for (a0, a1, b0, b1) in ((x0 - .1, x0, hh, hh + 2.0), (x1, x1 + .1, hh, hh + 2.0),
                                     (x0 - .1, x1 + .1, hh - .12, hh), ((x0 + x1) / 2 - .04,
                                     (x0 + x1) / 2 + .04, hh, hh + 2.0)):
                sc.zplane(zz, a0, a1, b0, b1, "a6" if hh > 5 else "a5", M_WIN)


PUDDLES = [(-0.7, 3.1, 0.38, 0.6), (0.95, 2.5, 0.3, 0.6), (0.3, 6.2, 0.55, 1.3),
           (-0.95, 8.6, 0.45, 1.1), (1.15, 4.7, 0.3, 0.7), (-0.2, 11.2, 0.6, 1.4)]


def puddle_mask(sc):
    X, h, z = sc.world()
    m = np.zeros((H, W), bool)
    for px_, pz, rx, rz in PUDDLES:
        a = np.arctan2((z - pz) / rz, (X - px_) / rx)
        rr = 1 + 0.18 * np.sin(3 * a + pz) + 0.1 * np.sin(5 * a + px_ * 3)
        m |= ((X - px_) / rx) ** 2 + ((z - pz) / rz) ** 2 < rr * rr
    return m & (sc.mat == M_GROUND) & (np.abs(h) < 0.05)


def ids(*names):
    return [BASE.index(n) for n in names]


def reflections(sc, neon):
    """Wet ground: puddles mirror the far alley (about the horizon), the lamp
    makes a long dashed streak down the centre, the neon its own streaks."""
    ground = sc.mat == M_GROUND
    pud = puddle_mask(sc)
    sc.pud = pud
    src = sc.c.copy()
    # 1) puddles: far content only (near things would mirror at the wrong y)
    far = Canvas(W, H, BASE)
    fm = (sc.z > 12.0) & ~np.isin(sc.mat, [M_NEON, M_SKY])
    far.data[fm] = src.data[fm]
    one_dn = toward_lut(BASE, "a2", 0.45, -0.10, candidates=AMB + PLA, monotone=True)
    reflection(sc.c, (0, int(VY), W, H - int(VY)), int(VY), ripple=(1, 6), darken_map=one_dn,
               mask=pud, source=far, strength=1.0)
    # 2) lamp / mouth glow streak down the middle of the alley
    gy2 = int(P(0, 0, Z_MOUTH)[1]) + 1
    lamp_only = Canvas(W, H, BASE)
    bright = np.isin(src.data, ids("c3", "c2", "c1", "a8")) & (sc.z > 12)
    lamp_only.data[bright] = src.data[bright]
    to_cool = toward_lut(BASE, "a6", 0.5, -0.06, candidates=AMB + ["c1"], monotone=True)
    reflection(sc.c, (0, gy2, W, H - gy2), gy2, ripple=(1, 9), darken_map=to_cool,
               mask=ground & ~pud, source=lamp_only, bright_only=0.45, stretch=3.0,
               dashes=(2, 1), fade=0.85, strength=0.75)
    reflection(sc.c, (0, gy2, W, H - gy2), gy2, ripple=(1, 9), darken_map=to_cool,
               mask=pud, source=lamp_only, bright_only=0.45, stretch=2.0, fade=0.5)
    # 3) neon streaks
    neon_streaks(sc, neon)


def neon_streaks(sc, neon):
    """Long vertical dashed streaks below the sign (wet asphalt, cinematic §4):
    the two border tubes give long bright streaks, letter columns short faint
    ones; dashes are runs (2-5 on, 1-3 off) that lengthen away from the sign,
    and the true mirror image of the sign is a denser core."""
    rng = np.random.default_rng(5)
    x0, y0, x1, y1 = neon["box"]
    gy = int(P(1.5, 0, SIGN["z"])[1])
    tubes = neon["border"] | neon["letters"] | neon["last"]
    ground = sc.mat == M_GROUND
    ladder = ids("w2", "r1", "w3", "w4")
    mir0 = int(VY + (EYE + SIGN["h0"]) * F / SIGN["z"])      # true mirror of the sign
    mir1 = int(VY + (EYE + SIGN["h1"]) * F / SIGN["z"])
    cols = tubes[:, x0:x1].sum(0)
    nx = x1 - x0
    # ripple rows shared by all columns: short horizontal glints
    rip = rng.random(H) < 0.5
    for i, x in enumerate(range(x0, x1)):
        if cols[i] == 0:
            continue
        edge = i in (0, 1, nx - 2, nx - 1)
        if edge:                                   # long dashed streaks
            length = int(128 * S)
            k = 2 + int(rng.integers(0, 3))
            while k < length:
                u = k / length
                run = int(rng.integers(2, 6))
                y = gy + k
                core = mir0 <= y <= mir1
                v = (1 - u) ** 0.7 + (0.25 if core else 0)
                lvl = 3 if v > 0.8 else 2 if v > 0.5 else 1 if v > 0.25 else 0
                xo = x + (int(rng.choice([-1, 0, 0, 1])) if u > 0.15 else 0)
                out = -1 if i < 2 else 1                # widen outward near the sign
                for yy in range(y, min(y + run, H)):
                    if 0 <= xo < W and ground[yy, xo]:
                        sc.c.data[yy, xo] = ladder[min(3, lvl + (1 if sc.pud[yy, xo] else 0))]
                    if u < 0.3 and lvl > 0 and 0 <= xo + out < W and ground[yy, xo + out]:
                        sc.c.data[yy, xo + out] = ladder[lvl - 1]
                k += run + int(rng.integers(1, 3)) + int(u * 5 * rng.random())
        else:                                      # inner: ripple glints only
            wgt = cols[i] / cols.max()
            length = int((40 + 50 * wgt) * S)
            for k in range(3, length):
                y = gy + k
                if y >= H or not rip[y] or not ground[y, x]:
                    continue
                u = k / length
                core = mir0 <= y <= mir1
                if rng.random() < 0.25 + 0.5 * u - (0.2 if core else 0):
                    continue
                v = (1 - u) * (0.4 + 0.4 * wgt) + (0.2 if core else 0)
                sc.c.data[y, x] = ladder[2 if v > 0.6 else 1 if v > 0.3 else 0]


def rims(sc):
    """Rim light: warm on the scooter's top edges (neon above), cool on the
    umbrella (lamp behind the figure)."""
    from studio.fx import rim_light
    m = sc.mat == M_SCOOT
    warm_rim = toward_lut(BASE, "w4", 0.6, 0.10, candidates=WARM, monotone=True)
    rim_light(sc.c, m, "top", warm_rim)
    rim_light(sc.c, m & (sc.yc < P(0, 0.9, 4.2)[1]), "right", toward_lut(
        BASE, "w3", 0.5, 0.06, candidates=WARM, monotone=True))
    f = sc.mat == M_FIG
    rim_light(sc.c, f, "top", "a5")
    rim_light(sc.c, f & (sc.yc < P(0, 1.85, 10.6)[1]), "left", "a4")


# ---------------------------------------------------------------------------
# colour cycling: rain (2 layers), splashes, AC drip, TV flicker, sign letter
# ---------------------------------------------------------------------------
NO_RAIN = ("n1", "n2", "n3", "c3")
NEAR_N, FAR_N = 8, 6


def lighter(i, d):
    """Base colour about d lighter than i, hue kept (no neon / lamp core)."""
    L = BASE.lab[:, 0]
    cand = np.array([j for j in range(len(BASE)) if BASE.names[j] not in NO_RAIN + ("r1",)
                     and L[j] > L[i] + 0.025])
    if cand.size == 0:
        return i
    t = BASE.lab[i] + np.array([d, 0, 0])
    return int(cand[np.argmin(((BASE.lab[cand] - t) ** 2).sum(-1))])


def rain_paths(rng, n, lmin, lmax, slope, ymin=-30):
    out = []
    for _ in range(n):
        x = rng.uniform(-40, W)
        y = rng.uniform(ymin, H)
        ln = rng.uniform(lmin, lmax)
        out.append((line_points(int(x), int(y), int(x + slope * ln), int(y + ln)),
                    int(rng.integers(0, 64))))
    return out


def animate(sc, neon):
    rng = np.random.default_rng(23)
    data = sc.c.data
    noz = np.isin(data, ids(*NO_RAIN)) | (sc.mat == M_NEON)
    near = rain_paths(rng, int(54 * S * S + 1), 22 * S, 64 * S, 0.16)
    far = [(pts, o) for pts, o in rain_paths(rng, 130, 8 * S, 26 * S, 0.12)]
    # splashes in puddles: (x, y, phase)
    pys, pxs = np.nonzero(sc.pud)
    pick = rng.choice(len(pys), size=min(18, len(pys)), replace=False) if len(pys) else []
    splashes = [(int(pxs[i]), int(pys[i]), int(rng.integers(0, 8))) for i in pick]
    drip = sc.drip_src
    dx, dy0 = P(*drip[:2], drip[2])
    dy1 = P(drip[0], 0, drip[2])[1]
    drip_pts = [(int(dx), y) for y in range(int(dy0) + 1, int(dy1))]
    # which background colours need ranges
    from collections import Counter
    cn, cf = Counter(), Counter()
    for pts, _ in near:
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H and not noz[y, x]:
                cn[int(data[y, x])] += 1
    for x, y, _ in splashes:
        for ddx in (-2, -1, 0, 1, 2):
            if 0 <= x + ddx < W:
                cn[int(data[y, x + ddx])] += 1
    for pts, _ in far:
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H and not noz[y, x] and sc.z[y, x] > 6:
                cf[int(data[y, x])] += 1
    for x, y in drip_pts:
        if 0 <= y < H:
            cf[int(data[y, x])] += 1
    budget = 255 - len(BASE) - 12
    near_cols = [c for c, _ in cn.most_common(17)]
    far_cols = [c for c, _ in cf.most_common((budget - NEAR_N * len(near_cols)) // FAR_N)]
    ranges = {}
    for c in near_cols:
        a, b = lighter(c, 0.07), lighter(c, 0.14)
        ranges[f"n{c}"] = [BASE.colors[c]] * 5 + [BASE.colors[k] for k in (a, b, a)]
    for c in far_cols:
        ranges[f"f{c}"] = [BASE.colors[c]] * 5 + [BASE.colors[lighter(c, 0.05)]]
    # sign: the last letter drops out twice per loop
    ranges["sigA"] = [BASE.colors[BASE.index("n2")], BASE.colors[BASE.index("w1")]]
    ranges["sigB"] = [BASE.colors[BASE.index("n3")], BASE.colors[BASE.index("w1")]]
    # tv window flicker
    tvm = (sc.mat == M_WIN) & (sc.xc > VX) & (sc.z > 8.5) & (sc.z < 10.4)
    tv_cols = sorted(set(int(v) for v in data[tvm]))[:2]
    for c in tv_cols:
        ranges[f"tv{c}"] = [BASE.colors[k] for k in (c, lighter(c, 0.06), c, lighter(c, -0.0)
                                                    if False else c)]
        ranges[f"tv{c}"][2] = BASE.colors[BASE.shade(c, -0.07)]
    pal, slots = add_cycle_slots(BASE, ranges)
    c = Canvas(W, H, pal)
    c.data = data.copy()
    rng_nearpath = {k: v for k, v in slots.items()}

    def put(x, y, key, phase, n):
        if key in slots and 0 <= x < W and 0 <= y < H:
            lo, _ = slots[key]
            c.data[y, x] = lo + phase % n
    # far first, near over it
    for pts, off in far:
        for s_, (x, y) in enumerate(pts):
            if 0 <= x < W and 0 <= y < H and not noz[y, x] and sc.z[y, x] > 6:
                put(x, y, f"f{int(data[y, x])}", s_ + off, FAR_N)
    for x, y in drip_pts:
        if 0 <= y < H:
            put(x, y, f"f{int(data[y, x])}", y * 2, FAR_N)
    for pts, off in near:
        for s_, (x, y) in enumerate(pts):
            if 0 <= x < W and 0 <= y < H and not noz[y, x]:
                put(x, y, f"n{int(data[y, x])}", s_ // 2 + off, NEAR_N)
    for x, y, ph in splashes:
        for ddx, dp in ((0, 0), (-1, 1), (1, 1), (-2, 2), (2, 2)):
            put(x + ddx, y, f"n{int(data[y, min(max(x + ddx, 0), W - 1)])}", ph + dp, NEAR_N)
    # sign letter + tv
    last = neon["last"]
    for key, nm in (("sigA", "n2"), ("sigB", "n3")):
        m = last & (data == BASE.index(nm))
        c.data[m] = slots[key][0]
    for cc in tv_cols:
        c.data[tvm & (data == cc)] = slots[f"tv{cc}"][0]
    specs = []
    for key, (lo, hi) in slots.items():
        if key.startswith("n") and key[1:].isdigit():
            specs.append(CycleSpec.slots((lo, hi), NEAR_N, name=key))
        elif key.startswith("f"):
            specs.append(CycleSpec.slots((lo, hi), FAR_N, name=key))
    pat = [0] * 96
    for f in (37, 38, 70, 71, 73):
        pat[f] = 1
    specs.append(CycleSpec.slots(slots["sigA"], 96, pattern=tuple(pat), name="sigA"))
    specs.append(CycleSpec.slots(slots["sigB"], 96, pattern=tuple(pat), name="sigB"))
    tvpat = (0, 0, 0, 1, 0, 0, 2, 2, 0, 0, 0, 0, 3, 0, 1, 1)
    for cc in tv_cols:
        specs.append(CycleSpec.slots(slots[f"tv{cc}"], 48, pattern=tvpat, name=f"tv{cc}"))
    check_loop(specs, N_FRAMES)
    return c, specs


def thumb_stage():
    """Value study at 80x80: flat geometry only, 5 values."""
    sc = build(0.25, detail=False)
    light(sc)
    return sc


def full_scene():
    sc = build(1.0, detail=True)
    light(sc)
    rims(sc)
    neon = neon_layer(sc)
    reflections(sc, neon)
    return sc, neon


def frames_of(c, specs):
    return [apply_cycles(c, specs, f) for f in range(N_FRAMES)]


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
    c, specs = animate(sc, neon)
    frames = frames_of(c, specs)
    OUT.mkdir(exist_ok=True)
    save_png(frames[0], OUT / "frame0_x2.png", scale=2)
    if stage == "detail":
        save_png(frames[0], WIP / "03_detail.png", scale=2)
        return frames
    FINAL.mkdir(exist_ok=True)
    save_png(frames[0], FINAL / "master.png")
    f169 = [crop_master(f, "16x9") for f in frames]
    f916 = [crop_master(f, "9x16") for f in frames]
    save_png(f169[0], FINAL / "16x9.png")
    save_png(f916[0], FINAL / "9x16.png")
    save_mp4(f169, FINAL / "loop_16x9.mp4", scale=6)
    return frames


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "full")
