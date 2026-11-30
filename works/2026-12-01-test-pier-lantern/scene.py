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
        c.rect(x, int(far[x]), 1, HOR - int(far[x]), "amb_2")
        c.rect(x, int(near[x]), 1, HOR - int(near[x]), "amb_1")
        if x % 2 == 0: c.px(x, int(far[x]), "amb_3")   # faint top edge

def pier(c):
    # planks seen from the side: deck line, posts into the water, perfectly upright
    c.rect(150, 168, 170, 5, "mat_1"); c.rect(150, 168, 170, 1, "mat_2")
    for x in range(156, 320, 14):
        c.rect(x, 173, 4, 26, "mat_0"); c.rect(x, 173, 1, 26, "mat_1")
    for x in range(150, 320, 7): c.px(x, 170, "mat_0")
    # lamp post (upright) + lantern
    c.rect(203, 124, 4, 44, "mat_0"); c.rect(203, 124, 1, 44, "mat_1")
    c.rect(198, 110, 14, 3, "mat_0"); c.rect(200, 113, 10, 11, "acc_1"); c.rect(202, 115, 6, 7, "acc_2")
    c.rect(200, 113, 1, 11, "acc_0"); c.rect(209, 113, 1, 11, "acc_0")
    # crate + rope coil on deck for texture, with shadow
    c.rect(228, 157, 14, 11, "mat_1"); c.rect(228, 157, 14, 2, "mat_2"); c.rect(228, 161, 14, 1, "mat_0"); c.rect(234, 157, 1, 11, "mat_0")
    c.rect(256, 163, 10, 5, "mat_1"); c.rect(256, 163, 10, 1, "mat_2")

def boat(c, t):
    bob = int(round(1.2 * wave(t, 4.0)))
    y = 176 + bob
    c.polygon([(70, y), (118, y), (110, y + 9), (80, y + 9)], "mat_0")
    c.rect(70, y, 48, 1, "mat_2"); c.rect(76, y + 4, 30, 1, "mat_1")
    c.rect(94, y - 24, 2, 24, "mat_0")                 # mast, upright
    c.px(95, y - 24, "mat_2")

def scene(t):
    c = Canvas(W, H, PAL, fill="amb_0")
    c.dither_gradient((0, 0, W, HOR), ["amb_0", "amb_1", "amb_2", "amb_3"], "v", width=0.6)
    for x, y, ph, k in STARS:
        tw = (int(t * 1.5) + ph) % 3
        c.px(x, y, "amb_8" if (k == 0 and tw) else "amb_6" if k < 2 else "amb_5")
    hills(c)
    c.rect(0, HOR, W, H - HOR, "amb_1")
    c.dither_gradient((0, HOR, W, H - HOR), ["amb_2", "amb_1", "amb_0"], "v", width=0.6)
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
    boat(c, t); pier(c)
    # foreground: mooring post + rope on a rock, lower-left, upright, grounded
    c.polygon([(0, 262), (22, 252), (58, 256), (84, 268), (84, 320), (0, 320)], "mat_0")
    for x in range(2, 80, 3): c.px(x, 258 + (x * 7) % 9, "mat_1")
    c.rect(36, 214, 7, 42, "mat_0"); c.rect(36, 214, 1, 42, "mat_2"); c.rect(35, 212, 9, 3, "mat_1"); c.rect(35, 212, 9, 1, "mat_3")
    for i, x in enumerate(range(12, 30, 3)):          # reeds (clumped, bend with wind)
        sw = int(round(1.0 * wave(t, 4.0, i / 6.0)))
        c.rect(x, 232 + (i % 3) * 4, 1, 28 - (i % 3) * 4, "mat_0"); c.px(x + sw, 230 + (i % 3) * 4, "mat_1")
    # lamp light (flicker tiny)
    fl = 1.0 + 0.04 * wave(t, 2.0, 0.3)
    light_pool(c, LAMP[0], LAMP[1], 30 * fl, KEY, steps=4, soft=0.8, falloff="quad", strength=1.0, protect=("acc_1", "acc_2", "acc_0"))
    light_pool(c, LAMP[0], 169, 30, KEY, steps=3, squash=0.2, soft=0.8, strength=1.0, falloff="quad", protect=("acc_1", "acc_2", "acc_0"))
    # moths circling the lantern (lit, warm, small) - only near the light
    for k in range(9):
        a = 6.2832 * (t / 8.0 * (1 + k % 3) + k / 9.0)
        r = 12 + 9 * (k % 4)
        mx, my = LAMP[0] + r * np.cos(a), LAMP[1] + 0.6 * r * np.sin(a) - 4
        c.px(int(mx), int(my), "acc_1" if k % 2 else "acc_2")
    # reflection of lantern + pier
    lamp_only = Canvas(W, H, PAL, fill="amb_1")
    m = np.isin(c.data, [PAL.index(n) for n in ("acc_0", "acc_1", "acc_2", "key_3", "key_2")]) | (c.palette.lab[:, 0][c.data] > 0.5)
    lamp_only.data[m] = c.data[m]
    reflection(c, (0, HOR + 6, W, H - HOR - 6), HOR + 6, ripple=(2, 9), t=t, period=4.0, darken_map=DARK,
               source=lamp_only, bright_only=0.45, stretch=1.25, dashes=(3, 1), fade=0.55, strength=0.9, seed=3)
    # soft sheen of the far shore / boat on the water (dim)
    reflection(c, (0, HOR + 6, W, 40), HOR + 6, ripple=(1, 7), t=t, period=4.0, darken_map=DARK, strength=0.35, fade=0.8, seed=5)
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
    rep = review(cr, "cinematic", mood="night")
    print(rep.summary())
    if final:
        FINAL.mkdir(exist_ok=True)
        save_png(frames[0], FINAL / "master.png", scale=1)
        save_png(crop_master(frames[0], "16x9"), FINAL / "16x9.png", scale=6)
        save_png(crop_master(frames[0], "9x16"), FINAL / "9x16.png", scale=6)
        save_mp4(cr, FINAL / "loop_16x9.mp4", fps=FPS, scale=6, repeat=1)
        (FINAL / "review.txt").write_text(rep.summary())
