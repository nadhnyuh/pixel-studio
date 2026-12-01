"""v2: pier lantern, assembled from studio parts. 320x320 master, 96f @12fps, 8 s loop."""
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
from studio.parts import pier as P, reeds as R, weather as WX, props as PR, sky as SK
from studio.review import review

W = H = 320; NF, FPS, LOOP = 96, 12, 8.0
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
        c.rect(x, int(far[x]), 1, HOR - int(far[x]), "amb_4")
        c.rect(x, int(near[x]), 1, HOR - int(near[x]), "amb_2")
        c.px(x, int(far[x]), "amb_6" if x % 3 else "amb_5")          # pale crest on the far hills
    c.dither_gradient((0, HOR - 40, W, 40), ["amb_4", "amb_3"], "v", width=.8, only=["amb_4"])   # far hill body fades down, breaks the flat band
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

def foreground(c, t):
    c.polygon([(0, 236), (20, 226), (52, 232), (96, 252), (110, 280), (110, 320), (0, 320)], "mat_0")
    c.polyline([(2, 236), (20, 227), (52, 233)], "amb_5")                       # cold sky rim on the rock top
    c.rect(58, 196, 7, 42, "mat_0"); c.rect(57, 194, 9, 3, "mat_1"); c.rect(57, 194, 9, 1, "mat_3")
    R.reeds(c, 4, 44, 236, seed=3, density=.4, h=(14, 30), lean=3, t=t, period=4.0, heads=.4,
            colors={"stalk": "mat_1", "stalk_far": "mat_0", "head": "mat_2", "tip": "mat_3"})

def scene(t):
    c = Canvas(W, H, PAL, fill="amb_0")
    c.dither_gradient((0, 0, W, HOR), ["amb_0", "amb_0", "amb_1", "amb_2", "amb_3"], "v", width=0.6)
    SK.stars(c, (0, 0, W, 100), seed=3, density=.003, t=None, colors={"dim": "amb_5", "mid": "amb_6", "bright": "amb_8", "core": "amb_8", "arm": "amb_6"})
    land(c)
    P.sailboat(c, 96, 178, w=34, mast_h=34, facing=1, t=t, period=4.0, bob=1, colors=BOAT)
    P.rowboat(c, 138, 182, w=18, facing=-1, t=t, period=4.0, bob=1, colors=BOAT)
    deck(c)
    cone = np.zeros((H, W), bool)
    for k in range(70):
        hw = 14 + k // 2 + int(2 * np.sin(k * 1.7)); cone[HOR + 8 + k, LX - hw:LX + hw] = True
    reflection(c, (0, HOR + 8, W, 70), HOR + 8, ripple=(6, 5), t=t, period=4.0, darken_map=DARK, strength=.8, fade=.6, seed=5, dither=None, mask=cone)
    foreground(c, t)
    light_streak(c, LX, 174, ["acc_1", "acc_1", "acc_0", "acc_0", "key_0", "amb_6", "amb_5", "amb_4"], t=t, period=4.0)
    fl = 1 + .015 * wave(t, 4.0, .3)
    halo_bands(c, LX, GLASS_Y + 3, [(17, "amb_6"), (10, "acc_0"), (7, "acc_1")], scale=fl, seed=2)
    deck_lantern = (LX - 4, GLASS_Y - 6, 10, 12)
    c.rect(deck_lantern[0], deck_lantern[1], 10, 12, "acc_1"); c.rect(LX - 2, GLASS_Y - 4, 6, 8, "acc_2")
    for x in (LX - 4, LX, LX + 5): c.rect(x, GLASS_Y - 6, 1, 12, "mat_0")
    WX.moths(c, (LX, GLASS_Y), radius=16, n=5, seed=2, t=t, period=4.0, colors={"near": "acc_2", "far": "acc_0", "wing": "acc_1"})
    WX.fireflies(c, (20, 190, 280, 60), n=6, seed=8, t=t, period=4.0, colors={"on": "acc_1", "dim": "acc_0"})
    fog_layer(c, (HOR + 20, HOR + 70), FOG, density=.4, profile='top', wisps=.8, wisp_scale=40, offset=-t / LOOP * 960, seed=9, dither='bayer2', soft=.3, mask=~cone)
    fog_layer(c, (HOR - 14, HOR + 6), FOG, density=.45, profile="bottom", wisps=.9, wisp_scale=30, offset=t / LOOP * 320, seed=2)
    vignette(c, DARK, strength=.5, inner=.7)
    return c

if __name__ == "__main__":
    final = "--final" in sys.argv
    frames = [scene(i * LOOP / NF) for i in range(NF)]
    print("seam", loop_seam_score(frames))
    out = HERE / "wip"; out.mkdir(exist_ok=True)
    save_png(frames[0], out / "v2_f0_x3.png", scale=3)
    cr = [crop_master(f, "16x9") for f in frames]
    rep = review(cr, "cinematic", mood="night", layers=((0, 40, 320, 50), (0, 95, 320, 45), (0, 140, 320, 40)))
    print(rep.summary())
    if final:
        F = HERE / "final"; F.mkdir(exist_ok=True)
        save_png(frames[0], F / "master.png", scale=1)
        save_png(crop_master(frames[0], "16x9"), F / "16x9.png", scale=6)
        save_png(crop_master(frames[0], "9x16"), F / "9x16.png", scale=6)
        save_mp4(cr, F / "loop_16x9.mp4", fps=FPS, scale=6, repeat=1)
        (F / "review.txt").write_text(rep.summary())
