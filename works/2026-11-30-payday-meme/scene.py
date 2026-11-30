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
from studio.parts.props import (contact_shadow, floor_boards, wallet,  # noqa: E402
                                winged_coin)
from studio.parts.sky import sky  # noqa: E402

W, H = 90, 160
PAL = load_palette("house")
CAPTION = "how it feels when payday arrives… and leaves"
FLOOR = 128


def scene():
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, FLOOR), "day", seed=2,
        bands=[("sky_1", 0.55), ("sky_2", 0.45)], seam=0, streaks=0.12)
    c.rect(0, FLOOR, W, H - FLOOR, "haze")                      # floor
    c.rect(0, FLOOR, W, 1, "skin_2")
    floor_boards(c, FLOOR, rows=1)
    # coins: an arc up and to the right, shrinking with distance
    for i, (x, y, r) in enumerate(((52, 104, 4), (63, 90, 3), (72, 77, 3), (79, 66, 2), (84, 57, 1))):
        winged_coin(c, x, y, r, i % 2 == 0)
    wallet(c, 52, FLOOR + 2)
    # escaping moth with a dotted trail
    mx, my = 67, FLOOR - 12
    c.px(mx, my, "wood_1").px(mx - 1, my - 1, "cream").px(mx + 1, my - 1, "cream")
    c.px(mx - 2, my - 1, "haze").px(mx + 2, my - 1, "haze").px(mx - 1, my, "haze").px(mx + 1, my, "haze")
    for dx, dy in ((-1, 3), (-2, 6), (-2, 9)):
        c.px(mx + dx, my + dy, "skin_1")
    m = bao(PAL, 1, "teary", 1)
    contact_shadow(c, 14, FLOOR + 1, 30)                        # Bao's contact shadow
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
