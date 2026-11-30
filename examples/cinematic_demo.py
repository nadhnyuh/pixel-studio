"""Cinematic demo: a rainy canal at night, 320x180, proving studio.fx.

One mood palette (mood-dusk-teal), one accent light (a sodium lamp), fog
between depth planes, a lamp pool + halo, rim light, a wet reflection, a
vignette, and three kinds of colour cycling (rain, water shimmer, lamp
flicker). Pixels never move except the reflection wobble.

Run from the repo root:  python3 examples/cinematic_demo.py
Outputs (git-ignored) in examples/out/:
  cinematic_320x180.png   frame 0 at 1x          cinematic_1920x1080.png  x6
  cinematic_9x16.png      derived 1080x1920       cinematic_review.txt
  cinematic_16x9.mp4      10 s seamless loop (120 frames @ 12 fps)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio import fx  # noqa: E402
from studio.canvas import Canvas, line_points  # noqa: E402
from studio.export import compose_landscape, derive_vertical, save_mp4, save_png  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.review import review  # noqa: E402

W, H = 320, 180
SECONDS, FPS = 10, 12               # 120 frames: rain range n=5 needs L % 5 == 0
N = SECONDS * FPS
OUT = Path(__file__).parent / "out"
BASE = load_palette("mood-dusk-teal")
LAMP = (213, 47)                    # lamp head, on the right third line [cinematic §11]
QUAY = 124                          # water line = mirror axis
SEED = 7


def skyline(c, rng):
    """Far buildings (lighter = farther), then a nearer, darker row."""
    for layer, (col, y_lo, y_hi, wmin, wmax) in enumerate(
            (("amb_5", 58, 84, 10, 22), ("amb_3", 74, 100, 14, 30))):
        x = -rng.integers(0, 10)
        while x < W:
            bw = int(rng.integers(wmin, wmax))
            top = int(rng.integers(y_lo, y_hi))
            c.rect(x, top, bw, QUAY - top, col)
            if layer == 1 and rng.random() < 0.5:       # roof step
                c.rect(x + 2, top - 3, bw // 2, 3, col)
            x += bw + int(rng.integers(0, 3))
    # a few dim (non-accent) windows on the near row, cool and warm-grey
    for _ in range(26):
        x, y = int(rng.integers(0, W)), int(rng.integers(82, 112))
        if c.get(x, y) == c.palette["amb_3"] and c.get(x + 1, y) == c.palette["amb_3"]:
            c.rect(x, y, 2, 1, "amb_6" if rng.random() < 0.7 else "key_0")


def base_scene():
    rng = np.random.default_rng(SEED)
    c = Canvas(W, H, BASE, fill="amb_2")
    # sky: flat bands with 1px stripe transitions (no wide checker) [ref-study §3]
    c.rect(0, 0, W, 22, "amb_1")
    for y in (22, 25):
        c.rect(0, y, W, 1, "amb_1")
    c.rect(0, 40, W, 30, "amb_3")
    for y in (37, 39):
        c.rect(0, y, W, 1, "amb_3")
    skyline(c, rng)
    # fog band in front of the far row (depth separation) [cinematic §2]
    fx.fog_layer(c, (88, 118), fx.fog_ramp(BASE, "fog_1", 3, 0.55), 0.8,
                 profile="bottom", wisps=0.5, seed=SEED)
    # quay: wall + top edge, railing posts
    c.rect(0, 116, W, QUAY - 116, "amb_1")
    c.rect(0, 116, W, 1, "amb_4")
    for x in range(4, W, 22):
        c.rect(x, 110, 1, 6, "amb_0")
    c.rect(0, 110, W, 1, "amb_0")
    # water: dark, darker toward the viewer
    c.rect(0, QUAY, W, H - QUAY, "amb_2")
    c.rect(0, 150, W, H - 150, "amb_1")
    # figure with umbrella on the quay, left of the lamp, back to us
    fxp, fyp = 188, 101
    c.rect(fxp, fyp + 4, 4, 11, "amb_0")              # body
    c.rect(fxp + 1, fyp + 1, 2, 3, "amb_0")           # head
    c.ellipse(fxp - 4, fyp - 3, 13, 5, "amb_0", fill=True)   # umbrella dome
    c.rect(fxp - 4, fyp - 1, 13, 1, "amb_0")
    fig = np.zeros((H, W), bool)
    fig[fyp - 3:fyp + 15, fxp - 4:fxp + 9] = c.data[fyp - 3:fyp + 15, fxp - 4:fxp + 9] == BASE["amb_0"]
    # lamp post
    lx, ly = LAMP
    c.rect(lx, ly + 2, 2, 116 - ly - 2, "amb_0")
    c.rect(lx - 2, ly - 1, 6, 3, "amb_0")              # head housing
    return c, fig


def lit_scene():
    c, fig = base_scene()
    lx, ly = LAMP
    key = fx.light_ramp(BASE, 3, key="key", amount=0.85, lift=0.07)
    air = fx.shift_ramp(BASE, 1)                       # +1 step, same hue
    # halo in rainy air (8-12x the bulb in fog/rain) [cinematic §2]: the
    # outer ring is only 1 step above the air, the warm hue stays close in
    fx.light_pool(c, lx + 1, ly + 3, 24, air, "linear", 1, soft=0.35, protect=["amb_0"])
    fx.light_pool(c, lx + 1, ly + 3, 11, key, "quad", 3, soft=0.35, protect=["amb_0"])
    # pool on the quay top and wall only (flat ellipse, rx ~ H, ry = rx/5)
    quay = np.zeros((H, W), bool)
    quay[110:QUAY] = True
    fx.light_pool(c, lx + 1, 117, 46, key, "smooth", 3, squash=0.2, soft=0.4, mask=quay)
    # bulb: AA'd core (light sources are the only soft things) [cinematic §1]
    c.rect(lx - 1, ly + 2, 4, 1, "acc_0")
    c.rect(lx, ly + 2, 2, 1, "acc_2")
    c.px(lx - 1, ly + 3, "acc_0").px(lx + 2, ly + 3, "acc_0")
    c.rect(lx, ly + 3, 2, 1, "acc_1")
    # rim light on the figure and the post, on the side facing the lamp
    fx.rim_light(c, fig, "right", "key_2")
    post = np.zeros((H, W), bool)
    post[ly + 4:ly + 30, lx:lx + 2] = True
    fx.rim_light(c, post, "left", "key_1")
    return c


def scene_with_slots():
    """Lit scene + cycling slots: rain per background colour, water, flicker."""
    c = lit_scene()
    rng = np.random.default_rng(SEED + 1)
    # rain ranges: one per background colour under the rain [Ferrari, cinematic §8]
    up1, up2 = fx.ramp_lut(BASE, 1), fx.ramp_lut(BASE, 2)
    sky = c.data[:QUAY]
    bgs = [int(i) for i in np.unique(sky) if np.count_nonzero(sky == i) > 40]
    ranges = {f"rain{i}": [i, i, int(up1[i]), int(up2[i]), i] for i in bgs}
    ranges["water"] = ["amb_2", "amb_3", "amb_4", "amb_3", "amb_2", "amb_2"]
    ranges["flick"] = ["acc_2", "acc_1", "acc_0"]
    pal, slots = fx.add_cycle_slots(BASE, ranges)
    out = Canvas(W, H, pal)
    out.data = c.data.copy()
    # rain: diagonal 1:3 streak paths, seeded segments; each pixel takes the
    # phase slot of the range matching the colour underneath it
    for _ in range(50):
        x0 = int(rng.integers(-40, W))
        y0 = int(rng.integers(-20, QUAY - 20))
        length = int(rng.integers(25, 70))
        pts = line_points(x0, y0, x0 + length // 3, y0 + length)
        off = int(rng.integers(0, 5))
        for s, (x, y) in enumerate(pts):
            if 0 <= x < W and 0 <= y < QUAY - 1:
                k = int(c.data[y, x])
                if f"rain{k}" in slots:
                    lo, _ = slots[f"rain{k}"]
                    out.data[y, x] = lo + (s + off) % 5
    # water shimmer: sparse horizontal dashes on the dark water
    wm = np.zeros((H, W), bool)
    for _ in range(140):
        x, y = int(rng.integers(0, W)), int(rng.integers(QUAY + 2, H))
        wm[y, x:x + int(rng.integers(2, 6))] = True
    fx.paint_phase(out, slots["water"], axis="water", jitter=3, seed=SEED, mask=wm,
                   where=["amb_2"])
    # lamp flicker: the bulb core pixels
    lx, ly = LAMP
    lo, _ = slots["flick"]
    out.data[ly + 2, lx:lx + 2] = lo
    out.data[ly + 3, lx:lx + 2] = lo + 1
    specs = [fx.CycleSpec.slots(slots[k], 5, name=k) for k in ranges if k.startswith("rain")]
    specs += [fx.CycleSpec.slots(slots["water"], 24, name="water"),
              fx.CycleSpec.slots(slots["flick"], 40, pattern=(0,) * 9 + (1, 0, 0, 0, 0, 2, 1, 0) + (0,) * 3,
                                 name="flick")]
    return out, specs


def make_frames():
    still, specs = scene_with_slots()
    lx, ly = LAMP
    dark = fx.dark_ramp(BASE, 2)
    streak = fx.dark_ramp(BASE, 1, toward="amb_2", amount=0.3, drop=0.05)
    puddle_dark = fx.RampMap([fx.compose(fx.ramp_lut(BASE, -1), fx.ramp_lut(BASE, -1))])

    def frame(t):
        c = still.copy()
        # mirror of the quay / skyline in the canal: darker, wobbling
        fx.reflection(c, (0, QUAY, W, H - QUAY), QUAY, (1, 7), puddle_dark, t=t, period=2.0,
                      strength=0.9, fade=0.9, seed=SEED)
        # the lamp's reflection: vertical dashed streak, lights only [cinematic §4]
        fx.reflection(c, (lx - 16, QUAY, 36, H - QUAY), QUAY, (1, 5), streak, t=t, period=2.0,
                      bright_only=0.5, stretch=3, dashes=(2, 1), fade=0.5, seed=SEED + 2)
        fx.vignette(c, dark, 1.0, inner=0.5, center=(lx - 30, 90), soft=0.7)
        return c

    from studio.animate import render_loop
    base_frames = render_loop(frame, SECONDS, FPS)
    return [fx.apply_cycles(f, specs, i) for i, f in enumerate(base_frames)], specs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frames, specs = make_frames()
    fx.check_loop(specs, len(frames))
    f0 = frames[0]
    save_png(f0, OUT / "cinematic_320x180.png")
    save_png(compose_landscape(f0), OUT / "cinematic_1920x1080.png")
    save_png(derive_vertical(f0, "extend"), OUT / "cinematic_9x16.png")
    # rain, shimmer and dither are intended texture: keep them out of the
    # orphan/flicker checks (review mask = pixels that ever change)
    st = np.stack([f.data for f in frames])
    fxmask = (st != st[0]).any(0)
    rep = review(frames, "cinematic", focal=(186, 40, 56, 84), mask=fxmask)
    (OUT / "cinematic_review.txt").write_text(rep.summary() + "\n")
    print(rep.summary())
    if "--no-video" not in sys.argv:
        save_mp4([compose_landscape(f) for f in frames], OUT / "cinematic_16x9.mp4", fps=FPS)
        print("wrote", OUT / "cinematic_16x9.mp4")


if __name__ == "__main__":
    main()
