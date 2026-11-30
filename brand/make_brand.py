"""Render the three mascot candidates: per-mascot sprite sheets (1x, x8),
idle GIFs, and one side-by-side overview. Run from the repo root:

    python3 brand/make_brand.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.canvas import Canvas  # noqa: E402
from studio.export import save_gif, save_png  # noqa: E402
from studio.font import draw_text, measure  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.parts.chibi import sheet  # noqa: E402
from studio.parts.mascots import NAMES, frames  # noqa: E402

HERE = Path(__file__).parent
PAL = load_palette("house")
TITLE = {"bao": "BAO", "nha": "NHA", "dom": "DOM"}
BG = {"bao": "sky_2", "nha": "sky_3", "dom": "night_2"}


def main():
    cards = []
    for n in NAMES:
        f = frames(PAL, n)
        d = HERE / n
        d.mkdir(exist_ok=True)
        sh = sheet([f["idle"], f["emotion"]], PAL, pad=0)           # 5 x 32 = 160x32
        save_png(sh, d / f"{n}_sheet_32px.png")
        big = sheet([f["idle"], f["emotion"]], PAL, pad=2, bg=BG[n])
        save_png(big, d / f"{n}_sheet_x8.png", scale=8)
        save_gif([Canvas(36, 36, PAL, fill=BG[n]).blit(fr, 2, 2) for fr in f["idle"]],
                 d / f"{n}_idle_x8.gif", fps=4, scale=8)
        # overview card: idle frame 0 + emotion, with name
        card = Canvas(76, 52, PAL, fill=BG[n])
        card.blit(f["idle"][0], 4, 4).blit(f["emotion"], 40, 4)
        draw_text(card, TITLE[n], 38, 38, "cream", outline="ink", align="center")
        cards.append(card)
    ov = Canvas(76 * 3 + 8, 56, PAL, fill="ink")
    for i, c in enumerate(cards):
        ov.blit(c, 2 + i * 78, 2)
    save_png(ov, HERE / "candidates_x6.png", scale=6)
    print("wrote", sorted(str(p.relative_to(HERE)) for p in HERE.rglob("*.png")))


if __name__ == "__main__":
    main()
