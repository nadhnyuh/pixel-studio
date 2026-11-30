"""Rainy night desk: a warm desk lamp, books and a steaming mug in front of a
rain-streaked window. Lofi-background loop, no text. 180x320, 8 s @12 fps.

Run from the repo root:  python3 works/2026-11-29-rainy-desk/scene.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import numpy as np  # noqa: E402

from studio.animate import cycle, loop_seam_score, render_loop, saw  # noqa: E402
from studio.canvas import Canvas  # noqa: E402
from studio.export import compose_vertical, save_mp4, save_png  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.parts.light import glow, light_cone  # noqa: E402
from studio.parts.sky import sky, stars  # noqa: E402
from studio.parts.trees import treeline  # noqa: E402
from studio.parts.weather import rain  # noqa: E402

W, H, LOOP = 180, 320, 8
PAL = load_palette("house")
OUT = HERE / "out"
WIN = (40, 46, 100, 112)           # window glass x, y, w, h
DESK_Y = 226                        # desk top surface row
LAMP = (44, 168)                    # bulb position


def outside():
    """Night town behind the glass (static)."""
    x, y, w, h = WIN
    c = Canvas(W, H, PAL)
    sky(c, (x, y, w, h), "night", seed=4, seam=4)
    stars(c, (x, y, w, h // 2), seed=8, density=1 / 140)
    # distant rooftops with a few warm windows
    g = np.random.default_rng(3)
    xx = x
    while xx < x + w:
        bw, bh = int(g.integers(9, 18)), int(g.integers(14, 34))
        top = y + h - bh
        c.rect(xx, top, bw, bh, "night_1")
        c.rect(xx, top, bw, 1, "night_2")                       # rim of moonlight
        for _ in range(int(g.integers(0, 3))):
            wx, wy = xx + int(g.integers(2, max(3, bw - 3))), top + int(g.integers(3, bh - 3))
            c.rect(wx, wy, 2, 2, "sun_2" if g.random() < 0.6 else "orange")
        xx += bw + int(g.integers(0, 3))
    prof = np.full(w, y + h - 6)
    treeline(c, prof, seed=5, x0=x, colors={"body": "ink", "light": "night_1"}, size=(3, 5), pines=0.3)
    return c


def room():
    """Static room with a transparent hole where the window glass is."""
    c = Canvas(W, H, PAL)
    c.rect(0, 0, W, DESK_Y, "night_2")                          # back wall
    for yy in range(0, DESK_Y, 9):                              # faint wallpaper stripes
        c.rect(0, yy, W, 1, "night_1") if False else None
    for xx in range(4, W, 12):
        c.rect(xx, 0, 1, DESK_Y, "night_1")
    x, y, w, h = WIN
    # window frame + sill
    c.rect(x - 5, y - 5, w + 10, h + 10, "wood_0")
    c.rect(x - 4, y - 4, w + 8, h + 8, "wood_1")
    c.rect(x - 4, y - 4, w + 8, 1, "wood_2")
    c.rect(x, y, w, h, 255)                                     # glass hole
    c.rect(x + w // 2 - 1, y, 3, h, "wood_1")                   # mullions
    c.rect(x + w // 2 + 1, y, 1, h, "wood_0")
    c.rect(x, y + h // 2 - 1, w, 3, "wood_1")
    c.rect(x, y + h // 2 + 1, w, 1, "wood_0")
    c.rect(x - 8, y + h + 4, w + 16, 4, "wood_2")               # sill
    c.rect(x - 8, y + h + 7, w + 16, 1, "wood_0")
    c.rect(x - 8, y + h + 4, w + 16, 1, "wood_3")
    # curtains, gathered at the sides (3 tones, vertical folds)
    for side in (0, 1):
        cx0 = x - 22 if side == 0 else x + w + 6
        for i in range(16):
            tone = ("red", "rose", "red", "orange")[i % 4] if i % 4 != 3 else "rose"
            top = y - 12
            bot = y + h + 2 + (i % 5)
            c.rect(cx0 + i, top, 1, bot - top, tone)
        c.rect(cx0 - 2, y - 14, 20, 2, "wood_0")                # rod
        c.rect(cx0 + 4, y + h // 2 + 6, 8, 2, "sun_2")          # tie-back
    c.rect(x - 30, y - 15, w + 60, 1, "wood_1")
    # plant on the sill
    px_, py_ = x + 12, y + h + 4
    c.rect(px_, py_ - 6, 8, 6, "orange").rect(px_ + 6, py_ - 6, 2, 6, "red")
    c.rect(px_ - 1, py_ - 7, 10, 1, "red")
    for dx, dy, ln in ((1, -8, 5), (4, -9, 7), (7, -8, 5), (2, -7, 3), (6, -7, 4)):
        c.line(px_ + dx, py_ + dy, px_ + dx + (dx - 4) // 2, py_ + dy - ln, "grass_2")
        c.px(px_ + dx + (dx - 4) // 2, py_ + dy - ln, "grass_3")
    # candle jar on the sill (right)
    c.rect(x + w - 18, y + h - 2, 6, 6, "sky_1").rect(x + w - 17, y + h, 4, 3, "cream")
    # desk
    c.rect(0, DESK_Y, W, 4, "wood_2")
    c.rect(0, DESK_Y, W, 1, "wood_3")
    c.rect(0, DESK_Y + 4, W, H - DESK_Y - 4, "wood_1")
    c.rect(0, DESK_Y + 4, W, 2, "wood_0")
    for xx in (30, 150):                                        # drawers
        c.rect(xx - 18, DESK_Y + 14, 36, 22, "wood_0", fill=False)
        c.rect(xx - 4, DESK_Y + 24, 8, 2, "wood_3")
    c.rect(0, H - 30, W, 30, "wood_0")
    # books, right side: spines 6-10px tall, one leaning [recipe §7]
    bx = 128
    for wdt, hh, col in ((5, 24, "red"), (4, 20, "sky_1"), (6, 27, "grass_1"), (4, 22, "sun_2")):
        c.rect(bx, DESK_Y - hh, wdt, hh, col)
        c.rect(bx, DESK_Y - hh, 1, hh, PAL.shade(PAL.index(col), 0.12))
        c.rect(bx, DESK_Y - hh + 4, wdt, 1, "cream")
        bx += wdt
    c.polygon([(bx, DESK_Y), (bx + 4, DESK_Y), (bx + 14, DESK_Y - 22), (bx + 10, DESK_Y - 23)], "rose")
    c.rect(150, DESK_Y - 4, 24, 4, "sky_2").rect(150, DESK_Y - 4, 24, 1, "sky_3")   # flat book
    # open notebook + pencil
    c.polygon([(70, DESK_Y + 1), (118, DESK_Y + 1), (114, DESK_Y - 4), (74, DESK_Y - 4)], "cream")
    c.line(94, DESK_Y - 4, 94, DESK_Y, "haze")
    for yy in (DESK_Y - 3, DESK_Y - 1):
        c.line(78, yy, 90, yy, "haze").line(98, yy, 110, yy, "haze")
    c.line(100, DESK_Y - 7, 112, DESK_Y - 3, "sun_2").px(112, DESK_Y - 3, "wood_0")
    # mug (right of the notebook)
    mx = 116
    c.rect(mx, DESK_Y - 11, 9, 11, "cream").rect(mx + 7, DESK_Y - 11, 2, 11, "haze")
    c.rect(mx + 9, DESK_Y - 8, 2, 1, "cream").rect(mx + 10, DESK_Y - 8, 1, 5, "cream").rect(mx + 9, DESK_Y - 4, 2, 1, "cream")
    c.rect(mx + 1, DESK_Y - 11, 7, 1, "wood_1")                 # tea
    c.rect(mx + 2, DESK_Y - 6, 3, 2, "red")                      # heart print
    # desk lamp (left): base, two-part arm, cone shade
    lx, ly = LAMP
    c.rect(20, DESK_Y - 3, 18, 3, "wood_0").rect(21, DESK_Y - 4, 16, 1, "wood_1")
    c.line(28, DESK_Y - 4, 22, DESK_Y - 30, "wood_0").line(29, DESK_Y - 4, 23, DESK_Y - 30, "wood_1")
    c.line(22, DESK_Y - 30, lx - 4, ly - 4, "wood_0").line(23, DESK_Y - 30, lx - 3, ly - 4, "wood_1")
    c.polygon([(lx - 6, ly - 8), (lx + 2, ly - 10), (lx + 9, ly + 1), (lx - 7, ly + 2)], "orange")
    c.polygon([(lx - 6, ly - 8), (lx + 2, ly - 10), (lx + 3, ly - 8), (lx - 4, ly - 6)], "sun_2")
    c.line(lx - 7, ly + 2, lx + 9, ly + 1, "sun_1")              # bright lower rim
    return c


def light(c):
    """Warm lamp light (static) + cool grade away from it."""
    lx, ly = LAMP
    keep = ["sun_1", "cream"]
    light_cone(c, (lx + 1, ly - 2), (lx - 22, DESK_Y + 3), (lx + 52, DESK_Y + 3),
               "sun_2", 0.4, 0.08, protect=keep)
    glow(c, lx + 1, ly + 3, 70, core=0, color="sun_2",
         rings=((0.3, 0.42, 0.08), (0.6, 0.25, 0.04), (1.0, 0.12, 0.0)), protect=keep)
    glow(c, lx + 14, DESK_Y, 34, core=0, color="sun_1", squash=0.22,
         rings=((0.5, 0.45, 0.10), (1.0, 0.25, 0.04)), protect=keep)    # pool on the desk
    c.px(lx, ly + 2, "cream").px(lx + 1, ly + 2, "cream")       # bulb
    return c


OUTSIDE = outside()
ROOM = light(room())
x0, y0, ww, hh = WIN


def scene(t):
    c = OUTSIDE.copy()
    rain(c, WIN, t, seed=3, period=1.0, drops=34, slope=4,
         colors={"near": "night_3", "far": "night_2"})
    # drops sliding down the glass: 1px head + 2px tail, one pass per loop
    g = np.random.default_rng(12)
    for i in range(9):
        gx = x0 + int(g.integers(2, ww - 2))
        u = saw(t, LOOP / (1 + i % 2), g.random())
        gy = y0 + int(u * (hh + 6)) - 3
        c.px(gx, gy, "sky_3").px(gx, gy - 1, "sky_1").px(gx, gy - 2, "night_3")
    c.blit(ROOM, 0, 0)
    # candle flame flicker (4 poses) + tiny glow
    fx, fy = x0 + ww - 15, y0 + hh - 4
    pose = cycle(t, 1, 4)
    glow(c, fx, fy - 1, 9 + (0, 1, 0, -1)[pose], core=0, color="sun_1",
         rings=((0.5, 0.35, 0.06), (1.0, 0.18, 0.02)), dither_edge=False)
    c.px(fx, fy - 1, "sun_1").px(fx, fy - 2 - (pose == 1), "sun_2")
    # mug steam: two wisps rising and fading, period 2 s
    for k in range(2):
        u = saw(t, 2, k / 2)
        sx = 120 + k * 2 + int(round(1.2 * np.sin(u * 6.283)))
        sy = DESK_Y - 13 - int(u * 14)
        col = "cream" if u < 0.45 else ("haze" if u < 0.75 else None)
        if col:
            c.px(sx, sy, col).px(sx, sy - 1, col)
    return c


def main():
    OUT.mkdir(exist_ok=True)
    frames = render_loop(scene, LOOP, 12)
    print("seam score:", round(loop_seam_score(frames), 3))
    save_png(frames[0], OUT / "still_180x320.png")
    tall = [compose_vertical(f) for f in frames]
    save_png(tall[0], HERE / "final" / "final.png")
    save_mp4(tall, OUT / "rainy_desk.mp4", fps=12)
    print("colours used:", len(np.unique(frames[0].data)))


if __name__ == "__main__":
    main()
