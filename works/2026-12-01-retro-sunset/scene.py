"""Retro synthwave sunset. 320x320 master, loop 96f @12fps (grid scrolls)."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio.animate import loop_seam_score
from studio.canvas import Canvas
from studio.export import save_mp4, save_png, crop_master
from studio.fx import halo_bands, edge_rim
from studio.palette import palette_from_lch
from studio.parts import land, sky as SKY
from studio.parts.perspective import Perspective
from studio.review import review

W = H = 320
NF, FPS = 96, 12
HOR = 172
SUN = (160, 160, 60)
PAL = palette_from_lch("retro-sunset", [
    ("sky0", .17, .07, 300), ("sky1", .27, .12, 318), ("sky2", .39, .17, 335),
    ("sky3", .53, .20, 352), ("sky4", .67, .19, 8),
    ("sun0", .77, .17, 45), ("sun1", .88, .14, 88), ("sun2", .96, .05, 95),
    ("mtn1", .24, .09, 312), ("mtn0", .14, .06, 305), ("rim", .72, .18, 5),
    ("gnd0", .11, .05, 292), ("gnd1", .18, .08, 300),
    ("cy0", .55, .10, 215), ("cy1", .82, .13, 200), ("palm", .07, .03, 290)])
rg = np.random.default_rng(3)

def sky_bg():
    c = Canvas(W, H, PAL, fill="sky0")
    c.dither_gradient((0, 0, W, HOR), ["sky0", "sky1", "sky2", "sky3", "sky4"], "v", width=0.45)
    return c

BASE = sky_bg()

def sun(c):
    cx, cy, r = SUN
    halo_bands(c, cx, cy + 6, [(r + 40, "sky2"), (r + 22, "sky3"), (r + 9, "sky4")], warp=.6, seed=5)
    yy, xx = np.mgrid[0:HOR, 0:W]
    m = (xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2 <= r * r
    tt = (yy - (cy - r)) / (2.0 * r)
    for y in range(HOR):
        for x in np.nonzero(m[y])[0]:
            f = tt[y, x]
            c.px(int(x), y, "sun1" if f < .2 else "sun0" if f < .36 else "sky4" if f < .48 else "sky3" if f < .6 else "sky2")
    # stripes: gaps grow toward the bottom, restore the sky behind
    y, gap = cy - 22, 2
    while y < cy + r:
        for yy_ in range(y, min(y + gap, HOR)):
            for x in np.nonzero(m[yy_])[0]:
                c.px(int(x), yy_, int(BASE.data[yy_, x]))
        y += gap + 7
        gap += 1

def mountains(c):
    xs = np.arange(W)
    far = land.ridge_profile(0, W, [(0, 150), (60, 138), (110, 156), (160, 160), (215, 140), (270, 152), (320, 142)], rough=.55, seed=2)
    near = land.ridge_profile(0, W, [(0, 160), (50, 164), (100, 150), (150, 166), (200, 168), (250, 154), (320, 160)], rough=.4, seed=9)
    for x in range(W):
        c.rect(x, int(far[x]), 1, HOR - int(far[x]), "mtn1")
        c.rect(x, int(near[x]), 1, HOR - int(near[x]), "mtn0")
    edge_rim(c, xs, 0, 160, [])  # no-op guard
    for prof, ry in ((far, None), (near, None)):
        pass
    for x in range(W):
        y = int(far[x])
        d = abs(x - SUN[0])
        if d < 70: c.px(x, y, "rim" if d < 36 else "sky3")
        if int(near[x]) < y + 40 and abs(x - SUN[0]) < 50 and int(near[x]) < HOR - 2:
            c.px(x, int(near[x]), "sky3")

def ground(c, t):
    c.rect(0, HOR, W, H - HOR, "gnd0")
    c.dither_gradient((0, HOR, W, 70), ["gnd1", "gnd0"], "v", width=.5)
    p = Perspective((160, HOR), focal=110, cam_h=1.5)
    s = 2.2
    last = -9
    for k in range(1, 60):
        Z = (k - (t % 1.0)) * s
        if Z < 1.0: continue
        sy = int(p.project(0, 0, Z)[1])
        if sy < HOR + 12 or sy >= H or abs(sy - last) < 3: continue
        last = sy
        c.rect(0, sy, W, 1, "cy1" if sy > HOR + 45 else "cy0")
    for X in range(-60, 61, 3):
        (x0, y0), (x1, y1) = p.project(X, 0, 400), p.project(X, 0, 1.0)
        ya = HOR + 12
        xa = x0 + (x1 - x0) * (ya - y0) / (y1 - y0)
        c.line(int(xa), ya, int(x1), int(y1), "cy0")
    # horizon glow line
    c.rect(0, HOR, W, 1, "sky4")
    c.rect(150 - 40, HOR, 100, 1, "sun1")

def palm(c, x, base, h, lean, seed):
    g = np.random.default_rng(seed)
    before = c.data.copy()
    c.ellipse(x + 6, base + 1, 16, 2, "palm") if hasattr(c, "ellipse") else None
    pts = [(x + lean * (i / 20) ** 1.6 * h, base - h * i / 20) for i in range(21)]
    for i in range(20):
        wd = 2 if i < 6 else 1
        for d in range(wd + 1): c.line(int(pts[i][0]) + d, int(pts[i][1]), int(pts[i+1][0]) + d, int(pts[i+1][1]), "palm")
        if i % 3 == 1: c.px(int(pts[i][0]) - 1, int(pts[i][1]), "palm")
    tx, ty = pts[-1]
    for a in (-165, -140, -112, -80, -52, -25, -5):
        a += g.uniform(-6, 6); L = h * g.uniform(.3, .42)
        r = np.radians(a); prev = (tx, ty)
        for k in range(1, int(L) + 1):
            u = k / L
            px_ = tx + np.cos(r) * L * u
            py_ = ty + np.sin(r) * L * u * .55 + 0.9 * L * u * u
            c.px(int(px_), int(py_), "palm"); c.px(int(px_), int(py_) + 1, "palm")
            if k % 2 == 0 and k > 3:
                c.px(int(px_), int(py_) + 3, "palm"); c.px(int(px_) + 1, int(py_) - 1, "palm")
    c.circle(int(tx), int(ty) + 1, 2, "palm")
    pm = (c.data == PAL.index("palm")) & (before != PAL.index("palm"))
    for yy, xx in zip(*np.nonzero(pm)):
        nx = xx + (1 if xx < SUN[0] else -1)
        if 0 <= nx < W and not pm[yy, nx] and yy < HOR + 20 and abs(xx - SUN[0]) < 150: c.px(int(nx) - (1 if nx > xx else -1) * 0, int(yy), "rim") if False else c.px(int(xx), int(yy), "sky3") if yy % 1 == 0 and not pm[yy, nx] and c.data[yy, nx] != PAL.index("palm") and (yy < ty + 14) else None

def scene(t=0.0):
    c = BASE.copy()
    SKY.stars(c, (0, 0, W, 110), seed=4, density=1 / 90, t=t * 8, period=2.0,
              colors={"dim": "sky2", "bright": "sun1", "core": "sun2", "arm": "sky3"}, only=["sky0", "sky1"])
    sun(c); mountains(c); ground(c, t)
    palm(c, 44, 316, 150, -.12, 1); palm(c, 280, 320, 105, .14, 2)
    return c

if __name__ == "__main__":
    OUT = HERE / "wip"; FINAL = HERE / "final"
    frames = [scene(i / NF * 4) for i in range(NF)]   # 4 grid rows scroll per loop -> seamless (period 1)
    print("seam", loop_seam_score(frames))
    cr = [crop_master(f, "16x9") for f in frames]
    rep = review(cr, "cinematic", mood="day", layers=((0, 40, 320, 50), (0, 95, 320, 45), (0, 140, 320, 40)))
    print(rep.summary())
    save_png(frames[0], OUT / "m_x2.png", scale=2)
    if "--final" in sys.argv:
        save_png(frames[0], FINAL / "master.png", scale=1)
        save_png(crop_master(frames[0], "16x9"), FINAL / "16x9.png", scale=6)
        save_png(crop_master(frames[0], "9x16"), FINAL / "9x16.png", scale=6)
        save_mp4(cr, FINAL / "loop_16x9.mp4", fps=FPS, scale=4, repeat=1)
        (FINAL / "review.txt").write_text(rep.summary())
