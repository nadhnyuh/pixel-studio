""""How it feels" meme: payday arrives... and leaves. Mascot candidate Bao
watches its coins fly away on little wings, next to an empty wallet.
Art 90x160 (x12 = 1080x1920, so the 32px mascot reads big); caption is
English, pixel font at x6 (exactly half an art pixel, grid-aligned).

Run from the repo root:  python3 works/2026-11-30-payday-meme/scene.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from studio.canvas import Canvas  # noqa: E402
from studio.export import compose_vertical, save_png  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.parts.mascots import bao  # noqa: E402
from studio.parts.sky import sky  # noqa: E402

W, H = 90, 160
PAL = load_palette("house")
CAPTION = "how it feels when payday arrives… and leaves"
FLOOR = 128


def coin(c, x, y, r, wing_up):
    """Gold coin with little cream wings (flapping pose 0/1)."""
    c.circle(x, y, r, "orange", fill=True)
    c.circle(x - (1 if r > 2 else 0), y - (1 if r > 2 else 0), max(r - 1, 1), "sun_2", fill=True)
    if r >= 3:
        c.rect(x - 1, y - 1, 1, 3, "sun_1")                     # stamped line
    c.px(x - r + 1, y - r + 1, "sun_1")
    dy = -1 if wing_up else 1
    for s in (-1, 1):
        wx = x + s * (r + 1)
        c.px(wx, y, "cream").px(wx + s, y + dy, "cream").px(wx + 2 * s, y + dy, "cream")
        if r >= 3:
            c.px(wx + s, y + 2 * dy, "sky_3")


def wallet(c, x, y):
    """Open bifold wallet lying flat on the floor (empty), plus one escaping
    moth with a dotted flight trail."""
    c.polygon([(x + 2, y - 5), (x + 20, y - 5), (x + 22, y), (x, y)], "wood_1")
    c.polygon([(x + 4, y - 4), (x + 10, y - 4), (x + 10, y - 1), (x + 3, y - 1)], "wood_0")   # empty pockets
    c.polygon([(x + 12, y - 4), (x + 18, y - 4), (x + 19, y - 1), (x + 12, y - 1)], "wood_0")
    c.rect(x + 11, y - 5, 1, 5, "wood_2")                       # fold
    c.rect(x + 2, y - 5, 19, 1, "wood_2")
    c.rect(x - 1, y + 1, 24, 1, "skin_1")                       # contact shadow
    mx, my = x + 15, y - 14                                      # moth
    c.px(mx, my, "wood_1").px(mx - 1, my - 1, "cream").px(mx + 1, my - 1, "cream")
    c.px(mx - 2, my - 1, "haze").px(mx + 2, my - 1, "haze").px(mx - 1, my, "haze").px(mx + 1, my, "haze")
    c.px(mx - 1, my + 3, "skin_1").px(mx - 2, my + 6, "skin_1").px(mx - 2, my + 9, "skin_1")


def scene():
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, FLOOR), "day", seed=2,
        bands=[("sky_1", 0.55), ("sky_2", 0.45)], seam=0, streaks=0.12)
    c.rect(0, FLOOR, W, H - FLOOR, "haze")                      # floor
    c.rect(0, FLOOR, W, 1, "skin_2")
    for x in range(3, W, 11):                                   # floorboards
        c.rect(x, FLOOR + 6 + (x % 3), 6, 1, "skin_1")
    # coins: an arc up and to the right, shrinking with distance
    for i, (x, y, r) in enumerate(((52, 104, 4), (63, 90, 3), (72, 77, 3), (79, 66, 2), (84, 57, 1))):
        coin(c, x, y, r, i % 2 == 0)
    wallet(c, 52, FLOOR + 2)
    m = bao(PAL, 1, "teary", 1)
    c.rect(14, FLOOR + 1, 30, 1, "skin_1")                      # Bao's contact shadow
    c.blit(m, 12, FLOOR - 30)
    return c


def main():
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    art = scene()
    save_png(art, out / "art_90x160.png")
    save_png(art, out / "art_x6.png", scale=6)
    # caption centred in the calm sky above the action (inside TikTok's safe box)
    post = compose_vertical(art, CAPTION, text_scale=6, color="cream", outline="night_1",
                            valign="center", safe_box=(60, 108, 936, 660))
    (HERE / "final").mkdir(exist_ok=True)
    save_png(post, HERE / "final" / "final.png")
    save_png(compose_vertical(art), HERE / "out" / "no_text.png")


if __name__ == "__main__":
    main()
