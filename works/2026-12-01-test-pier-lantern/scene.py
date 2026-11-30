"""TEST scene: pier lantern at night. 320x320 master, loop 96f @12fps."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from studio.animate import loop_seam_score, wave
from studio.canvas import Canvas
from studio.export import save_mp4, save_png, crop_master
from studio.fx import light_pool, light_ramp, fog_layer, fog_ramp, reflection, vignette, dark_ramp
from studio.palette import load_palette
from studio.parts import pier as P, reeds as R, weather as WX
from studio.review import review

W = H = 320
NF, FPS = 96, 12
HOR = 165                      # waterline / horizon
LAMP = (205, 120)              # lantern glass centre
PAL = load_palette("mood-night-blue-snow")
OUT = HERE / "wip"; FINAL = HERE / "final"
KEY = light_ramp(PAL, 4, key="acc_1", amount=1.0, lift=0.14)
FOG = fog_ramp(PAL, "fog_1", 3)
DARK = dark_ramp(PAL, 3)
rng = np.random.default_rng(7)
STARS = [(int(rng.integers(0, 320)), int(rng.integers(0, 110)), int(rng.integers(0, 96)), int(rng.integers(0, 3))) for _ in range(46)]

def hills(c):
    xs = np.arange(W)
    far = HOR - 22 - 10 * np.sin(xs / 41.0 + 1) - 6 * np.sin(xs / 17.0 + 3) - 4 * np.sin(xs / 7.3)
    near = HOR - 9 - 6 * np.sin(xs / 29.0 + 4) - 3 * np.sin(xs / 11.0)
    for x in range(W):
        c.rect(x, int(far[x]), 1, HOR - int(far[x]), "amb_3")
        c.rect(x, int(near[x]), 1, HOR - int(near[x]), "amb_2")
        if x % 2 == 0: c.px(x, int(far[x]), "amb_4")   # faint top edge

PIERC = {"top": "mat_3", "plank": "mat_1", "joint": "mat_0", "post": "mat_0", "rim": "mat_2"}
BOATC = {"hull": "mat_1", "inner": "mat_0", "rim": "mat_3", "mast": "mat_0", "sail": "amb_7", "sail_shade": "amb_5"}

def pier(c):
    P.pier(c, 150, 319, 168, post_gap=14, depth=28, deck=5, seed=4, colors=PIERC)
    c.rect(203, 124, 4, 44, "mat_0"); c.rect(203, 124, 1, 44, "mat_2")      # lamp post, upright
    c.rect(198, 110, 14, 3, "mat_0"); c.rect(200, 113, 10, 11, "acc_1"); c.rect(202, 115, 6, 7, "acc_2")
    c.rect(200, 113, 1, 11, "acc_0"); c.rect(209, 113, 1, 11, "acc_0")
    c.rect(228, 157, 14, 11, "mat_1"); c.rect(228, 157, 14, 2, "mat_3"); c.rect(228, 161, 14, 1, "mat_0"); c.rect(234, 157, 1, 11, "mat_0")
    c.rect(256, 163, 10, 5, "mat_1"); c.rect(256, 163, 10, 1, "mat_3")
    c.rect(290, 150, 2, 18, "mat_0"); c.rect(290, 150, 1, 18, "mat_2")          # second post + rope
    c.line(205, 160, 290, 156, "mat_2") if False else None

def boat(c, t):
    P.sailboat(c, 96, 178, w=34, mast_h=34, facing=1, t=t, period=4.0, bob=1, colors=BOATC)
    P.rowboat(c, 138, 182, w=18, facing=-1, t=t, period=4.0, bob=1, colors=BOATC)

def sail_rim(c):
    # 1px warm rim on the lamp side of the sail (lamp is to the right) so it is lit, not a second light
    sail = [PAL.index("amb_7"), PAL.index("amb_5")]
    d = c.data
    for y in range(120, 180):
        xs = np.nonzero(np.isin(d[y, 60:130], sail))[0]
        if len(xs): c.px(60 + int(xs.max()), y, "acc_0")
        if len(xs) > 2: c.px(60 + int(xs.min()), y, "fog_0")

def halo(c, fl):
    """Solid 5-band glow, radius warped +-2px by angle noise (no checker): cream core, key-yellow, dim warm, cool sky-blue rim."""
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - LAMP[0] + 0.5, yy - LAMP[1] + 0.5
    r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    warp = 1 + .07 * np.sin(3 * th + 1.0) + .05 * np.sin(5 * th + 2.0) + .03 * np.sin(9 * th)
    rr = r / (warp * fl)
    bands = [(6, "key_3"), (10, "key_2"), (14, "key_1"), (18, "amb_6"), (22, "amb_5")]
    Lab = PAL.lab[:, 0]
    for rad, name in reversed(bands):
        m = (rr < rad) & (Lab[c.data] < Lab[PAL.index(name)])
        c.data[m] = PAL.index(name)

def rims(c):
    """1px warm rim on the lamp-facing top edges of deck, crate, rail (lamp at x~205, light falls off with distance)."""
    for x in range(160, 320):
        d = abs(x - 205)
        col = "acc_0" if d < 26 else "key_1" if d < 60 else None
        if col: c.px(x, 168, col)
    for x0, x1, y, col in ((228, 241, 157, "acc_0"), (256, 265, 163, "key_2")):
        for x in range(x0, x1 + 1): c.px(x, y, col)
    c.rect(228, 158, 1, 9, "key_1")                    # lamp-side edge of crate
    c.rect(290, 150, 1, 18, "key_0")

def streak(c, t):
    """One continuous warm column from the post foot, brightest at the source, narrowing and cooling, <=58px."""
    cols = ["acc_1", "acc_1", "acc_0", "acc_0", "key_0", "amb_6", "amb_5", "amb_4"]
    for k in range(0, 58):
        y = 174 + k
        sh = int(round(1.6 * np.sin(2 * np.pi * (k / 11.0 + t / 4.0))))
        wd = max(1, int(round(9 - k / 7.5)))
        col = cols[min(len(cols) - 1, k // 8)]
        for dx in range(-(wd // 2), wd - wd // 2):
            if k > 14 and ((dx * 7 + k * 3 + (k // 3)) % 5 == 0): continue     # ripple gaps, no regular stripes
            c.px(205 + sh + dx, y, col)

def scene(t):
    c = Canvas(W, H, PAL, fill="amb_0")
    c.dither_gradient((0, 0, W, HOR), ["amb_0", "amb_0", "amb_1", "amb_2", "amb_3"], "v", width=0.6)
    for x, y, ph, k in STARS:
        tw = (int(t * 1.5) + ph) % 3
        c.px(x, y, "amb_8" if (k == 0 and tw) else "amb_6" if k < 2 else "amb_5")
    hills(c)
    c.rect(0, HOR, W, H - HOR, "amb_1")
    c.dither_gradient((0, HOR, W, H - HOR), ["amb_1", "amb_1", "amb_0"], "v", width=0.6)
    # distant harbour lights across the water (dim, cool, not competing)
    for x in (24, 41, 262, 289):
        c.px(x, HOR - 12, "amb_6"); 
    # thin cloud band, hand-stepped, drifting 1 loop per 8 s
    cl = int(t / 8.0 * 320)
    c.dither_gradient((0, 60, W, 22), ["amb_1", "amb_3"], "v", width=0.3, only=["amb_1", "amb_2"]) if False else None
    for i in range(7):
        x0 = (i * 53 + cl) % 320; y0 = 40 + (i * 17) % 40
        for dx in range(26 + i * 3):
            yy = y0 + int(2 * np.sin(dx / 6.0 + i))
            for q in (0, 1):
                c.px((x0 + dx) % 320, yy + q, "amb_3" if q == 0 else "amb_2")
    boat(c, t); pier(c); rims(c)
    cone = np.zeros((80, W), bool)
    for k in range(80):
        hw = 20 + int(k * 0.5) + int(3 * np.sin(k * 1.7) + 2 * np.sin(k * 0.6)); cone[k, 205 - hw:205 + hw] = True
    ysy, xsx = np.mgrid[0:80, 0:W]
    cone &= ~((xsx + ysy * 3) % 11 == 0)                          # break the shimmer up
    full = np.zeros((H, W), bool); full[HOR + 6:HOR + 86] = cone
    reflection(c, (0, HOR + 6, W, 80), HOR + 6, ripple=(7, 5), t=t, period=4.0, darken_map=DARK, strength=0.85, fade=0.6, seed=5, dither=None, mask=full)
    sail_rim(c)
    # foreground: mooring post + rope on a rock, lower-left, upright, grounded
    c.polygon([(0, 236), (20, 226), (52, 232), (96, 252), (110, 280), (110, 320), (0, 320)], "mat_0")
    for x in range(2, 80, 3): c.px(x, 258 + (x * 7) % 9, "mat_1")
    c.rect(58, 196, 7, 42, "mat_0"); c.rect(58, 196, 1, 42, "mat_2"); c.rect(57, 194, 9, 3, "mat_1"); c.rect(57, 194, 9, 1, "mat_3")
    R.reeds(c, 4, 40, 236, seed=3, density=.5, h=(14, 30), lean=3, t=t, period=4.0, heads=.4, colors={"stalk": "mat_1", "stalk_far": "mat_0", "head": "mat_2", "tip": "mat_3"})
    # lamp light (flicker tiny)
    fl = 1.0 + 0.04 * wave(t, 2.0, 0.3)
    halo(c, fl)
    light_pool(c, LAMP[0], 169, 22, KEY, steps=3, squash=0.25, soft=0.3, strength=1.0, falloff="quad", protect=("acc_1", "acc_2", "acc_0"))
    streak(c, t)
    WX.moths(c, LAMP, radius=20, n=10, seed=2, t=t, period=4.0, colors={"near": "acc_2", "far": "acc_0", "wing": "acc_1"})
    WX.fireflies(c, (20, 190, 130, 60), n=14, seed=5, t=t, period=4.0, colors={"on": "acc_1", "dim": "acc_0"})
    WX.fireflies(c, (20, 190, 280, 60), n=34, seed=8, t=t, period=4.0, colors={"on": "acc_1", "dim": "acc_0"})
    WX.fireflies(c, (170, 60, 140, 60), n=8, seed=6, t=t, period=4.0, colors={"on": "acc_1", "dim": "acc_0"})
    fog_layer(c, (HOR + 20, HOR + 70), FOG, density=0.4, profile='top', wisps=0.8, wisp_scale=40, offset=-t / 8.0 * 960, seed=9, dither='bayer2', soft=0.3)
    fog_layer(c, (HOR - 14, HOR + 6), FOG, density=0.55, profile="bottom", wisps=0.6, offset=t / 8.0 * 320, seed=2)
    vignette(c, DARK, strength=0.5, inner=0.7)
    return c

def render():
    return [scene(i * 4.0 / NF * 1.0) for i in range(NF)]

if __name__ == "__main__":
    final = "--final" in sys.argv
    frames = [scene(i * (8.0 / NF)) for i in range(NF)]   # 8 s loop
    print("seam", loop_seam_score(frames))
    OUT.mkdir(exist_ok=True)
    save_png(frames[0], OUT / "f0_x3.png", scale=3)
    cr = [crop_master(f, "16x9") for f in frames]
    fxm = np.zeros((H, W), bool); fxm[HOR - 14:] = True      # water + fog band are FX-dithered
    fxm = crop_master(Canvas(W, H, PAL, fill="amb_0"), "16x9").data * 0 + fxm[70:250]
    rep = review(cr, "cinematic", mood="night", layers=((0, 40, 320, 50), (0, 95, 320, 45), (0, 140, 320, 40)))
    print(rep.summary())
    if final:
        FINAL.mkdir(exist_ok=True)
        save_png(frames[0], FINAL / "master.png", scale=1)
        save_png(crop_master(frames[0], "16x9"), FINAL / "16x9.png", scale=6)
        save_png(crop_master(frames[0], "9x16"), FINAL / "9x16.png", scale=6)
        save_mp4(cr, FINAL / "loop_16x9.mp4", fps=FPS, scale=6, repeat=1)
        (FINAL / "review.txt").write_text(rep.summary())
