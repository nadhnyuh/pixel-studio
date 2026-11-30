"""Summer field: a small red-roofed house among trees, tall cumulus clouds,
utility poles receding along a dirt path. 180x320, 8 s seamless loop @12 fps.

Run from the repo root:  python3 works/2026-11-29-summer-field/scene.py
Outputs: out/ (mp4, x1 png); final/final.png (1080x1920 still).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import numpy as np  # noqa: E402

from studio.animate import cycle, loop_seam_score, render_loop, saw, wave  # noqa: E402
from studio.canvas import Canvas  # noqa: E402
from studio.export import compose_vertical, save_mp4, save_png  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.parts.clouds import cloud_bank, cumulus  # noqa: E402
from studio.parts.house import house, smoke  # noqa: E402
from studio.parts.land import flowers, grass_texture, grass_tufts, hill, path  # noqa: E402
from studio.parts.mountains import haze_band, mountain_range  # noqa: E402
from studio.parts.sky import sky  # noqa: E402
from studio.parts.trees import pine_tree, round_tree, treeline  # noqa: E402

W, H, LOOP = 180, 320, 8
PAL = load_palette("house")
OUT = HERE / "out"
HORIZON = 206


def background():
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, HORIZON + 4), "day", seed=11)
    cloud_bank(c, 0, HORIZON - 12, W, 7, seed=3)
    return c


def land():
    """Static middle ground on a transparent canvas."""
    c = Canvas(W, H, PAL)
    mountain_range(c, HORIZON + 2, 26, seed=5, depth=0, peaks=3)
    haze_band(c, HORIZON - 6, 9, "sky_3", only=["sky_2", "sky_3"])
    far = hill(c, HORIZON + 4, 4, seed=21, depth="far", wavelength=90, nubs=False)
    treeline(c, far, seed=7, size=(2, 5))
    mid = hill(c, 226, 5, seed=8, depth="mid", wavelength=200, lit_band=3)
    grass_texture(c, (0, 222, W, 20), "mid", seed=4, density=0.03, only=["grass_2"])
    near = hill(c, 252, 7, seed=13, depth="near", wavelength=260,
                colors={"body": "grass_3", "lit": "grass_4", "rim": "grass_4"})
    grass_texture(c, (0, 245, W, 75), "near", seed=6, density=0.022,
                  only=["grass_3"], colors={"dark": "grass_2", "light": "grass_4"})
    flowers(c, (0, 250, W, 70), seed=9, clusters=16, only=["grass_3", "grass_2", "grass_4"])
    path(c, 112, 233, 46, H, top_w=4, bottom_w=40, seed=2)
    return c, mid, near


def pole(c, x, base, h, col="wood_1", dark="wood_0"):
    """Wooden utility pole: 1-2px post + crossbar; returns wire anchor points."""
    pw = 2 if h > 60 else 1
    c.rect(x, base - h, pw, h, col)
    if pw == 2:
        c.rect(x + 1, base - h, 1, h, dark)
    bar = max(3, h // 9)
    c.rect(x - bar, base - h + max(2, h // 14), 2 * bar + pw, 1, dark)
    return (x - bar, base - h + max(2, h // 14)), (x + bar + pw - 1, base - h + max(2, h // 14))


def wire(c, a, b, sag, col):
    pts = []
    for i in range(21):
        u = i / 20
        pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + sag * 4 * u * (1 - u)))
    c.polyline(pts, col)


def birds(c, t):
    for k, (y0, ph) in enumerate(((58, 0.0), (66, 0.12))):
        x = int(saw(t, LOOP, ph) * (W + 30)) - 15
        y = y0 + round(2 * wave(t, LOOP / 2, ph))
        up = cycle(t, 0.5, 2, k * 0.5)
        col = "night_3"
        c.px(x, y, col).px(x - 1, y - up, col).px(x + 1, y - up, col)
        c.px(x - 2, y - up, col).px(x + 2, y - up, col) if up else c.px(x - 2, y + 1, col).px(x + 2, y + 1, col)


BG = background()
LAND, MID, NEAR = land()
HOUSE_X, HOUSE_G = 96, 231


def scene(t):
    c = BG.copy()
    cumulus(c, 6, 178, 126, 104, seed=9, t=t, period=LOOP)    # tall tower, left
    cumulus(c, 118, 118, 58, 34, seed=4, t=t, period=LOOP / 2)  # small one, right
    birds(c, t)
    c.blit(LAND, 0, 0)
    sway = 1 if wave(t, 4) > 0.55 else 0
    pine_tree(c, 82, 229, 30, seed=3)
    round_tree(c, 146, 232, 34, seed=12, sway=sway)
    house(c, HOUSE_X, HOUSE_G, 36, seed=1, t=t, smoke_period=2)
    round_tree(c, 84, 236, 24, seed=5, sway=sway)
    # poles receding toward the house along the path (right side)
    a1 = pole(c, 150, 318, 150)
    a2 = pole(c, 128, 252, 34)
    a3 = pole(c, 119, 236, 14)
    for i in (0, 1):
        wire(c, a1[i], a2[i], 6, "night_3")
        wire(c, a2[i], a3[i], 1, "sky_1")
        wire(c, a1[i], (W + 20, a1[i][1] - 30), 4, "night_3")
    grass_tufts(c, NEAR, seed=17, t=t, period=2, spacing=(6, 13), height=(5, 9),
                colors={"dark": "grass_2", "mid": "grass_3", "light": "grass_4"})
    return c


def main():
    OUT.mkdir(exist_ok=True)
    frames = render_loop(scene, LOOP, 12)
    print("seam score:", round(loop_seam_score(frames), 3))
    save_png(frames[0], OUT / "still_180x320.png")
    tall = [compose_vertical(f) for f in frames]
    save_png(tall[0], HERE / "final" / "final.png")
    save_mp4(tall, HERE / "final" / "summer_field.mp4", fps=12)
    print("colours used:", len(np.unique(frames[0].data)))


if __name__ == "__main__":
    main()
