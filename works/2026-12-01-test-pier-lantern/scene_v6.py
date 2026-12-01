"""v6 = v5 + blue-coat figure w/ round head and scarf patch, 3-patch moon, filled lower-left (boat, rocks, reflections), 24 fps frames. v5 = v4 with the figure replaced by parts.figure (seated angler). v4 (from v3; figure moved into the lamp cone, curved reeds, softer halo, narrower reflection): pier lantern + seated figure + solid moon + moon clouds; local helpers (halo_off, streak2, cloud, person) proposed for toolsmith. 320x320 master, 96f @12fps, 8 s loop."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio.animate import loop_seam_score, wave
from studio.canvas import Canvas
from studio.export import save_mp4, save_png, crop_master
from studio.fx import (fog_layer, fog_ramp, vignette, dark_ramp, halo_bands, edge_rim, light_streak, reflection)
from studio.palette import load_palette
from studio.parts import figure as FG, pier as P, reeds as R, weather as WX, props as PR, sky as SK
from studio.review import review

W = H = 320; NF, FPS, LOOP = 192, 24, 8.0
HOR, LX, GLASS_Y = 165, 204, 118
PAL = load_palette("mood-night-blue-snow")
FOG, DARK = fog_ramp(PAL, "fog_1", 3), dark_ramp(PAL, 3)
MAT = {"top": "mat_3", "plank": "mat_1", "joint": "mat_0", "post": "mat_0", "rim": "mat_2"}
BOAT = {"hull": "mat_1", "inner": "mat_0", "rim": "mat_3", "mast": "mat_0", "sail": "amb_9", "sail_shade": "amb_7"}
LAMP = {"post": "mat_0", "rim": "mat_2", "lamp": "acc_1", "glass": "key_3"}

def ridge(off, base, a):
    x = np.arange(W)
    return base - a[0] * np.sin(x / 41 + off) - a[1] * np.sin(x / 17 + 3 * off) - a[2] * np.sin(x / 7.3 + off) - 3 * (np.sin(x * 1.7 + off) > .6)

def land(c):
    far, near = ridge(1, HOR - 26, (11, 7, 4)), ridge(4, HOR - 9, (7, 4, 2))
    for x in range(W):
        c.rect(x, int(far[x]), 1, HOR - int(far[x]), "amb_3")
        c.rect(x, int(near[x]), 1, HOR - int(near[x]), "amb_2")
        if np.sin(x * .21 + 1.3) + .8 * np.sin(x * .53) > .3: c.px(x, int(far[x]), "amb_6")   # crest rim in uneven runs, moon-lit
    c.dither_gradient((0, HOR - 40, W, 40), ["amb_3", "amb_2"], "v", width=.8, only=["amb_3"])
    c.dither_gradient((0, HOR - 18, W, 18), ["amb_2", "amb_1"], "v", width=.8, only=["amb_2"])
    for x in range(0, W, 5):                                  # sparse tree clumps on the near hill, uneven
        h = 2 + (x * 7) % 4; c.rect(x + (x * 3) % 3, int(near[x]) - h, 2 + x % 2, h, "amb_1")
    c.rect(0, HOR, W, H - HOR, "amb_1")
    c.dither_gradient((0, HOR, W, H - HOR), ["amb_1", "amb_1", "amb_0"], "v", width=0.6)

def deck(c):
    P.pier(c, 150, 319, 168, post_gap=18, depth=26, deck=5, seed=4, colors=MAT)
    PR.lamp_post(c, LX, 168, h=50, colors=LAMP)
    # lantern body: cap, glass box, two dark frame bars, so the glow is cut by a real object
    c.rect(LX - 5, GLASS_Y - 8, 12, 2, "mat_0"); c.rect(LX - 3, GLASS_Y - 10, 8, 2, "mat_0")
    c.rect(LX - 4, GLASS_Y - 6, 10, 12, "acc_1"); c.rect(LX - 2, GLASS_Y - 4, 6, 8, "acc_2")
    c.rect(LX - 4, GLASS_Y - 6, 1, 12, "mat_0"); c.rect(LX + 5, GLASS_Y - 6, 1, 12, "mat_0"); c.rect(LX, GLASS_Y - 6, 1, 12, "mat_0")
    c.rect(LX - 4, GLASS_Y + 6, 10, 2, "mat_0")
    c.rect(228, 157, 14, 11, "mat_1"); c.rect(228, 157, 14, 2, "mat_3"); c.rect(234, 157, 1, 11, "mat_0")
    c.rect(256, 163, 10, 5, "mat_1"); c.rect(256, 163, 10, 1, "mat_3")
    c.rect(290, 150, 2, 18, "mat_0"); c.rect(290, 150, 1, 18, "mat_2")
    PR.contact_shadow(c, 228, 168, 14, "mat_0"); PR.contact_shadow(c, 256, 168, 10, "mat_0")
    for (x0, x1, y, light) in ((150, 319, 168, LX), (228, 241, 157, LX), (256, 265, 163, LX)):
        edge_rim(c, range(x0, x1 + 1), y, light, [(14, "key_1"), (34, "acc_0"), (70, "key_0")] if y == 168 else [(40, "acc_0"), (90, "key_1")])

def disc(c, cx, cy, r, col, only=None):
    yy, xx = np.mgrid[0:H, 0:W]; m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    if only is not None:
        ids = [c._c(o) for o in only]; m &= np.isin(c.data, ids)
    c.data[m] = c._c(col); return m

def moon(c, cx, cy, r):
    """3+ tone moon: lit disc, shaded limb on the side away from the lamp, craters, thin cold rim."""
    disc(c, cx, cy, r, "amb_7"); disc(c, cx - 2, cy - 1, r - 2, "amb_8")
    disc(c, cx - 3, cy - 2, r - 5, "amb_9")
    for (dx, dy, rr, col) in ((-6, 2, 4, "amb_7"), (-3, -6, 2, "amb_7"), (-8, -3, 1, "amb_7"), (-2, 6, 1, "amb_8")):   # 2-3 uneven dark maria, leaning left
        disc(c, cx + dx, cy + dy, rr, col, only=["amb_8", "amb_9"])
    yy, xx = np.mgrid[0:H, 0:W]; m = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & (xx - cx > r * .55 + (yy - cy) ** 2 * .02)
    c.data[m] = c._c("amb_6")
    m2 = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & (xx - cx > r * .55 + (yy - cy) ** 2 * .02 + 2.2); c.data[m2] = c._c("amb_5")   # terminator, far side from the lamp
    # limb shade (lamp side, away from moon light)

def moon_halo(c, cx, cy):
    """Soft glow: two dithered 50% rings that only lighten, lopsided toward the horizon."""
    yy, xx = np.mgrid[0:H, 0:W]; th = np.arctan2(yy - cy, xx - cx)
    rr = np.hypot((xx - cx) / 1.15, (yy - cy)) * (1 + .07 * np.sin(3 * th + 1) + .05 * np.sin(7 * th))
    chk = ((xx + yy) % 2 == 0); lab = c.palette.lab[:, 0]
    for rad, col, sol in ((30, "amb_3", False), (19, "amb_5", True)):
        i = c._c(col); m = (rr < rad) & (lab[np.minimum(c.data, len(lab) - 1)] < lab[i]) & (c.data != 255)
        if not sol: m &= chk & (yy % 2 == 0)
        c.data[m] = i

def cloud(c, cx, cy, w, h, seed, toward=(1, -1)):
    """Block cloud, 4 tones: shadow base, body, lit top toward the moon, 1px cold rim on lit edge."""
    g = np.random.default_rng(seed); puffs = []
    for k in range(5 + w // 14):
        px_ = cx + (k - 2.5) * w / 6 + int(g.integers(-3, 4)); r = int(h * (.25 + .6 * g.random() ** 1.5)) + 2
        puffs.append((px_, cy - int(r * .4 * g.random()), r))
    tx, ty = toward
    for (px_, py_, r) in puffs: disc(c, px_, py_ + 2, r, "amb_2")
    xs = [p[0] for p in puffs]; c.rect(int(min(xs)), int(cy - h * .2), int(max(xs) - min(xs)), int(h * .75), "amb_4")   # joined belly: not a pearl chain
    for (px_, py_, r) in puffs: disc(c, px_, py_, r, "amb_4")
    for (px_, py_, r) in puffs: disc(c, px_ + tx, py_ + ty * 2, max(2, r - 2), "amb_5")
    for (px_, py_, r) in puffs: disc(c, px_ + tx * 2, py_ + ty * 3, max(1, r - 4), "amb_6")
    for (px_, py_, r) in puffs[::2]:
        for a in np.linspace(-1.2, -.2, 7):                             # rim only on the moon side (upper right)
            c.px(int(px_ + (r - 1) * np.cos(a)), int(py_ + (r - 1) * np.sin(a)), "amb_8")
    for x in range(int(cx - w / 2 - 6), int(cx + w / 2 + 6)):          # flat base: cut under the belly (volume, not a blob)
        c.px(x, int(cy + h * .55), "amb_2") if (x + seed) % 3 else None

def halo_off(c, cx, cy, bands, scale=1.0, seed=0):
    """Non-concentric glow: each band (rx, ry, dx, dy, colour, dither) has its own centre offset; dither 50% Bayer2 for the outer."""
    yy, xx = np.mgrid[0:H, 0:W]; lab = c.palette.lab[:, 0]; chk = ((xx + 2 * (yy % 2)) % 4 < 2) ^ (yy % 2 == 1)
    for k, (rx, ry, dx, dy, col, dith) in enumerate(sorted(bands, key=lambda b: -b[0])):
        ddx, ddy = xx - (cx + dx) + .5, yy - (cy + dy) + .5; th = np.arctan2(ddy, ddx); p = seed * 1.7 + k * 2.1
        wob = 1 + .09 * np.sin(3 * th + p) + .06 * np.sin(5 * th + 2 + p) + .04 * np.sin(9 * th + p)
        rr = np.sqrt((ddx / rx) ** 2 + (ddy / ry) ** 2) / (wob * scale)
        i = c._c(col); m = (rr < 1) & (lab[np.minimum(c.data, len(lab) - 1)] < lab[i]) & (c.data != 255)
        if dith: m &= (((xx // 1 + yy) % 2) == 0) | (rr < .55)
        c.data[m] = i

def streak2(c, x, y0, t, length=56, period=4.0):
    """Long broken lamp reflection: wide bright root, narrowing; random whole-row gaps, ripple shifts, colour cools with depth."""
    g = np.random.default_rng(11)
    gap = g.random(length) < np.linspace(0, .5, length) ** 1.2        # more gaps further down
    sh = g.integers(-2, 3, length)
    cols = ["acc_1", "acc_1", "acc_0", "acc_0", "key_2", "key_1", "key_0", "amb_6", "amb_5", "amb_4"]
    for k in range(length):
        if k > 3 and gap[k]: continue
        w = max(2 if k < 40 else 1, int(round(6 - k / 11))); jit = int(round(1.5 * np.sin(2 * np.pi * (k / 9 + t / period)))) + (sh[k] if k > 8 else 0)
        col = cols[min(len(cols) - 1, k // 8)]
        for dx in range(-(w // 2), w - w // 2):
            if k > 12 and g.random() < .18: continue
            c.px(x + jit + dx, y0 + k, col)

PX, PBASE = 190, 167
FIGC = {"coat": ("amb_5", "amb_8", "amb_10"), "pants": ("mat_1", "mat_2", "mat_3"), "skin": ("mat_3", "key_1", "key_3"),
        "hair": "mat_1", "hat": ("mat_2", "mat_4", "key_3"), "scarf": "acc_0", "boot": "mat_0", "rim": "acc_1",
        "shadow": "mat_0", "shadow_core": "mat_0", "rod": "key_1", "line": "key_0"}

def person(c, t, out=None):
    snap = c.data.copy()
    FG.person(c, PX, PBASE, h=34, pose="fish", facing=-1, light_dir="right", colors=FIGC, hat="beanie", seat_h=3,
              shadow=True, line_to=192, out=out)
    # round the head: give the 4 box corners back to the background, 1px neck notch behind the scarf
    yt = 145
    for (xx, yy) in ((187, yt), (190, yt), (187, yt + 4), (190, yt + 4), (187, yt + 1)):
        c.data[yy, xx] = snap[yy, xx]
    c.rect(188, yt - 1, 2, 1, "mat_3"); c.px(189, yt - 1, "key_3")          # beanie crown bulge (lighter than coat)
    # scarf patch on the chest, lamp side: 3x4 warm block + hanging end
    c.rect(188, yt + 5, 4, 3, "acc_0"); c.rect(190, yt + 8, 2, 3, "acc_0"); c.px(188, yt + 5, "acc_1")
    # lantern-side coat edge: 1px warm rim kept, plus mid-coat fold
    c.rect(189, yt + 12, 3, 1, "amb_3")

_d = {}; person(Canvas(W, H, PAL), 0, _d); FIG_RECT = tuple(_d["rect"])
BODY_RECT = (183, 144, 14, 24)   # body only (no rod/line), master coords

def ripples(c, t):
    """Sparse 1px water glints: cold, denser near the horizon and under the moon; each dash blinks on its own phase (loops)."""
    g = np.random.default_rng(21)
    for i in range(1000):
        y = int(HOR + 6 + 70 * g.random() ** 1.7); x = int(g.integers(0, W)); ln = int(g.integers(2, 6)); ph = g.random()
        near_moon = abs(x - MX) < 14 + (y - HOR) // 3
        if (int(t * 12 + ph * 4) % 4) == 0: continue
        if y > HOR + 52 and not near_moon: continue
        col = "amb_8" if near_moon and y < HOR + 40 else ("amb_6" if y < HOR + 30 else "amb_4")
        for dx in range(ln):
            if c.get(x + dx, y) in (c._c("amb_0"), c._c("amb_1"), c._c("amb_2"), c._c("amb_3")): c.px(x + dx, y, col)
    for k in range(34):                                     # moon glimmer column, broken
        if g.random() < .35 + k / 80: continue
        w = max(1, 6 - k // 7); sh = int(round(1.2 * np.sin(2 * np.pi * (k / 8 + t / 4.0))))
        for dx in range(-(w // 2), w - w // 2): c.px(MX + sh + dx, HOR + 8 + k, "amb_8" if k < 14 else "amb_6")

def lowerleft(c, t):
    """Fills x0-150, y185-250: sailboat's broken reflection, a second small boat with its reflection, wet rocks with cold rims, moon-glints."""
    g = np.random.default_rng(33)
    for k in range(26):                                    # sailboat reflection: broken, drifting 1px
        if g.random() < .3: continue
        sh = int(round(1.5 * np.sin(2 * np.pi * (k / 7 + t / 4.0)))); w = 14 - k // 3
        for dx in range(-w // 2, w // 2):
            if g.random() < .25: continue
            c.px(96 + sh + dx, 184 + k, "amb_7" if (dx < 0 and k < 12) else "amb_5")
    P.rowboat(c, 118, 226, w=26, facing=1, t=t, period=4.0, bob=1, colors=BOAT)
    for k in range(10):                                    # its reflection
        if g.random() < .3: continue
        sh = int(round(1.2 * np.sin(2 * np.pi * (k / 5 + t / 4.0))))
        for dx in range(-9 + k // 3, 10 - k // 3):
            if g.random() < .35: continue
            c.px(118 + sh + dx, 232 + k, "mat_2" if k % 3 else "amb_4")
    for (rx, ry, rw) in ((132, 242, 12), (150, 246, 8), (146, 232, 5)):   # rocks in the water with a cold top rim + wet glint
        for r in range(rw // 2 + 1):
            c.rect(rx - rw // 2 + r, ry - r // 2 - 3, rw - 2 * r, 1 + (r == 0) * 3, "mat_0")
        c.polyline([(rx - rw // 2, ry - 3), (rx - 1, ry - 5), (rx + rw // 2 - 2, ry - 3)], "amb_6")
        c.px(rx + 1, ry + 1, "amb_5"); c.px(rx - 2, ry + 2, "amb_4")
    for k in range(40):                                    # left-side moon glints on the near water
        x = int(g.integers(10, 150)); y = int(g.integers(200, 250))
        if int(t * 8 + g.random() * 4) % 4 == 0: continue
        for dx in range(int(g.integers(2, 6))): c.px(x + dx, y, "amb_6" if y < 225 else "amb_5")

def reeds_set(c, t):
    """Curved stalks: quadratic bend, 2px root -> 1px tip, per-stalk lean 10-25 deg (alternating sides), heights differ >30%."""
    g = np.random.default_rng(14)
    for (cx, n, lean, base, hh) in ((6, 5, -22, 238, 34), (18, 4, 12, 234, 20), (31, 5, 24, 236, 30), (45, 4, -14, 233, 16)):
        for k in range(n):
            x0 = cx + int(g.integers(-5, 6)); ht = int(hh * (.6 + .6 * g.random())); ang = np.radians(lean + g.integers(-6, 7))
            sw = 1.2 * np.sin(2 * np.pi * (t / 4.0 + x0 / 40.))
            for j in range(ht):
                u = j / ht; dx = np.tan(ang) * ht * u * u * .5 + sw * u * u
                col = "amb_5" if (k % 2 == 0) else "amb_3"
                c.px(int(round(x0 + dx)), base - j, col)
                if j < ht * .35: c.px(int(round(x0 + dx)) + 1, base - j, col)          # thicker root
            if k % 2 == 0: c.rect(int(round(x0 + dx)), base - ht - 2, 1, 3, "mat_3")

def foreground(c, t):
    c.polygon([(0, 236), (20, 226), (52, 232), (96, 252), (110, 280), (110, 320), (0, 320)], "mat_0")
    c.polyline([(2, 236), (20, 227), (52, 233)], "amb_5")
    c.noise_fill((0, 228, 112, 92), ["mat_1"], seed=3, density=.07, only=["mat_0"])
    c.noise_fill((0, 250, 112, 70), ["amb_0"], seed=4, density=.05, only=["mat_0"])
    c.polyline([(52, 233), (96, 252), (110, 280)], "amb_3")
    c.rect(58, 196, 7, 42, "mat_0"); c.rect(57, 194, 9, 3, "mat_1"); c.rect(57, 194, 9, 1, "mat_3")
    reeds_set(c, t)

MX, MY = 262, 92

def scene(t):
    c = Canvas(W, H, PAL, fill="amb_0")
    c.dither_gradient((0, 0, W, HOR), ["amb_0", "amb_0", "amb_1", "amb_2", "amb_3", "amb_4", "amb_5"], "v", width=0.55)
    SK.stars(c, (0, 0, W, 100), seed=3, density=.005, t=t, period=2.0, colors={"dim": "amb_5", "mid": "amb_6", "bright": "amb_8", "core": "amb_8", "arm": "amb_6"})
    moon_halo(c, MX, MY)
    cloud(c, 288, 112, 60, 12, 3, toward=(-1, -1)); cloud(c, 246, 104, 36, 8, 7, toward=(1, -1)); cloud(c, 40, 96, 56, 10, 5, toward=(1, -1)); cloud(c, 120, 82, 30, 6, 9, toward=(1, -1))
    moon(c, MX, MY, 12)
    land(c)
    P.sailboat(c, 96, 178, w=34, mast_h=34, facing=1, t=t, period=4.0, bob=1, colors=BOAT)
    P.rowboat(c, 138, 182, w=18, facing=-1, t=t, period=4.0, bob=1, colors=BOAT)
    # water: sky glow at horizon -> dark foreground
    c.dither_gradient((0, HOR, W, 90), ["amb_2", "amb_1", "amb_1", "amb_0"], "v", width=0.6, only=["amb_1", "amb_0"])
    deck(c)
    cone = np.zeros((H, W), bool)
    for k in range(70):
        hw = 14 + k // 2 + int(2 * np.sin(k * 1.7)); cone[HOR + 8 + k, LX - hw:LX + hw] = True
    ripples(c, t)
    lowerleft(c, t)
    foreground(c, t)
    streak2(c, LX, 174, t)
    person(c, t)
    fl = 1 + .015 * wave(t, 4.0, .3)
    halo_off(c, LX, GLASS_Y + 3, [(12, 9, 3, 3, "amb_6", True), (10, 8, -2, 1, "acc_0", True), (11, 10, 1, -1, "acc_0", False), (10, 8, 0, 1, "acc_1", False)], scale=fl, seed=2)
    c.rect(LX - 4, GLASS_Y - 6, 10, 12, "acc_1"); c.rect(LX - 2, GLASS_Y - 4, 6, 8, "acc_2")
    for x in (LX - 4, LX, LX + 5): c.rect(x, GLASS_Y - 6, 1, 12, "mat_0")
    WX.moths(c, (LX, GLASS_Y), radius=16, n=9, seed=2, t=t, period=4.0, colors={"near": "acc_2", "far": "acc_0", "wing": "acc_1"})
    WX.fireflies(c, (20, 190, 280, 60), n=34, seed=8, t=t, period=4.0, colors={"on": "acc_1", "dim": "acc_0"})
    fog_layer(c, (HOR + 20, HOR + 70), FOG, density=.3, profile='top', wisps=.8, wisp_scale=40, offset=-t / LOOP * 1920, seed=9, dither='bayer2', soft=.3, mask=~cone)
    fog_layer(c, (HOR - 14, HOR + 6), FOG, density=.35, profile="bottom", wisps=.9, wisp_scale=30, offset=t / LOOP * 640, seed=2)
    vignette(c, DARK, strength=.5, inner=.7)
    return c

if __name__ == "__main__":
    final = "--final" in sys.argv
    frames = [scene(i * LOOP / NF) for i in range(NF)]
    print("seam", loop_seam_score(frames))
    out = HERE / "wip"; out.mkdir(exist_ok=True)
    save_png(frames[0], out / "v6_f0_x3.png", scale=3)
    cr = [crop_master(f, "16x9") for f in frames]
    rep = review(cr, "cinematic", mood="night", figures=[(BODY_RECT[0], BODY_RECT[1] - 70, BODY_RECT[2], BODY_RECT[3])], layers=((0, 40, 320, 50), (0, 95, 320, 45), (0, 140, 320, 40)))
    print(rep.summary())
    if final:
        F = HERE / "final"; F.mkdir(exist_ok=True)
        save_png(frames[0], F / "master.png", scale=1)
        save_png(crop_master(frames[0], "16x9"), F / "16x9.png", scale=6)
        save_png(crop_master(frames[0], "9x16"), F / "9x16.png", scale=6)
        save_mp4(cr, F / "loop_16x9.mp4", fps=FPS, scale=6, repeat=1, video_fps=24)
        (F / "review.txt").write_text(rep.summary())
