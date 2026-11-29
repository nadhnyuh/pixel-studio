"""Hello scene: a cozy evening hillside, 180x320, as PNG + 3 s loop MP4.

Run from the repo root:  python3 examples/hello.py
Outputs go to examples/out/ (git-ignored):
  hello_180x320.png   raw art, x1
  hello.png           1080x1920 TikTok frame with caption
  hello.mp4           3 s seamless loop (12 fps art, 24 fps video)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.animate import cycle, loop_seam_score, render_loop, wave  # noqa: E402
from studio.canvas import Canvas  # noqa: E402
from studio.export import compose_vertical, save_mp4, save_png  # noqa: E402
from studio.palette import load_palette  # noqa: E402

W, H = 180, 320
LOOP = 3          # seconds
OUT = Path(__file__).parent / "out"
CAPTION = "how it feels…\nĐường về nhà ướt mưa, ấm lòng ghê"
PAL = load_palette("house")


def hill(c, base_y, amp, freqs, color, seed, top=None):
    """Rolling hill: polygon under a sum of sines; optional 1px rim colour."""
    pts = []
    for x in range(0, W + 1):
        y = base_y + sum(a * math.sin(x * f + seed * (i + 1))
                         for i, (a, f) in enumerate(zip(amp, freqs)))
        pts.append((x, round(y)))
    c.polygon(pts + [(W, H), (0, H)], color)
    if top:
        c.polyline(pts, top)
    return pts


def tree(sway):
    """Small round tree on its own canvas, selectively outlined."""
    t = Canvas(40, 52, PAL)
    t.rect(18, 30, 4, 20, "wood_1").rect(21, 30, 1, 20, "wood_0")
    t.px(17, 49, "wood_1").px(22, 49, "wood_0")              # root flare
    for cx, cy, r in ((20, 20, 12), (11, 26, 7), (29, 26, 7), (20, 10, 8)):
        t.circle(cx + sway * (cy < 15), cy, r, "grass_2", fill=True)
    # shadow on the lower right, highlights on the upper left (light: top-left)
    for cx, cy, r in ((26, 28, 6), (22, 31, 5)):
        t.circle(cx, cy, r, "grass_1", fill=True)
    t.dither_gradient((0, 0, 40, 34), ["grass_3", "grass_2"], "v",
                      width=0.5, only=["grass_2"])
    for x, y in ((14, 8), (15, 7), (12, 14), (17, 5), (9, 22)):
        t.px(x + sway * (y < 15), y, "grass_4")
    t.outline("grass_0", selective=True)
    return t


def cloud(sc):
    """Puffy cloud on its own canvas: overlapping ellipses, flat base,
    sky-tinted underside."""
    cl = Canvas(60, 40, PAL)
    for dx, dy, rr in ((0, 0, 9), (-10, 4, 6), (11, 3, 7), (5, -5, 6)):
        rw, rh = int(rr * sc * 1.6), int(rr * sc)
        cl.ellipse(30 + int(dx * sc * 1.6) - rw, 20 + int(dy * sc) - rh,
                   2 * rw, 2 * rh, "cream", fill=True)
    base = 20 + int(6 * sc)
    cl.data[base:] = 255                                     # flat bottom
    cl.dither_gradient((0, base - int(8 * sc), 60, int(8 * sc)), ["cream", "sky_3"],
                       "v", width=0.5, only=["cream"])
    return cl


def scene(t):
    c = Canvas(W, H, PAL)
    # sky: four bands, thin Bayer seams between them (2 colours at a time)
    c.dither_gradient((0, 0, W, 230), ["sky_1", "sky_2", "sky_3", "haze"], "v", width=0.5)
    # sun with a soft dithered halo, gently pulsing
    r = 13 + (1 if wave(t, LOOP) > 0.6 else 0)
    c.dither_gradient((122 - 30, 168 - 30, 61, 61), ["haze", "sky_3"], "radial",
                      width=0.5, only=["sky_3"])
    c.circle(122, 168, r, "sun_1", fill=True)
    # clouds: still, flat-bottomed, shaded underneath (below the caption area)
    for cx, cy, sc in ((42, 92, 1.0), (142, 122, 0.7), (78, 146, 0.5)):
        c.blit(cloud(sc), cx - 30, cy - 20)
    # hills, far -> near: lighter/cooler far away, saturated up close
    hill(c, 196, (6, 3), (0.03, 0.08), "sky_1", 1, top="sky_2")
    hill(c, 222, (8, 3), (0.025, 0.07), "grass_2", 2, top="grass_3")
    near = hill(c, 262, (10, 4), (0.02, 0.06), "grass_3", 3, top="grass_4")
    c.noise_fill((0, 230, W, 90), ["grass_1"], seed=7, density=0.015, only=["grass_2"])
    c.noise_fill((0, 262, W, 58), ["grass_2"], seed=8, density=0.02, only=["grass_3"])
    # tree on the middle hill; crown sways one pixel
    sway = 1 if wave(t, 1.5) > 0.5 else 0
    c.blit(tree(sway), 30, 182)
    # foreground grass tufts swaying on a 1 s cycle (4 poses)
    pose = cycle(t, 1, 4)
    lean = (0, 1, 0, -1)[pose]
    for i, x in enumerate(range(6, W, 17)):
        y = near[x][1] + 6 + (i * 7) % 11
        l = lean if i % 2 else -lean
        c.line(x, y, x + l, y - 4, "grass_1").line(x + 2, y, x + 3 + l, y - 3, "grass_4")
        if i % 3 == 0:
            c.px(x + 1 + l, y - 5, "sun_1")                   # little flower
    # fireflies: slow figure-of-eight, period = loop
    for k, (fx, fy) in enumerate(((90, 250), (150, 236), (60, 280))):
        x = fx + round(6 * wave(t, LOOP, k / 3))
        y = fy + round(3 * wave(t, LOOP / 2, k / 3))
        c.px(x, y, "sun_1" if cycle(t, 0.5, 2, k / 2) else "sun_2")
    return c


def main():
    OUT.mkdir(exist_ok=True)
    frames = render_loop(scene, LOOP, 12)
    print("seam score:", round(loop_seam_score(frames), 3))
    save_png(frames[0], OUT / "hello_180x320.png")
    tall = [compose_vertical(f, CAPTION) for f in frames]
    save_png(tall[0], OUT / "hello.png")
    save_mp4(tall, OUT / "hello.mp4", fps=12)
    print("wrote", *sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
