"""Image -> pixel art demo on a procedurally generated "photo".

We have no photos in the repo, so this builds a 720x1280 photo-like test
image (smooth gradient sky, soft-edged sun, hills and trees, a house with a
thin dark power line, film grain), converts it with ``studio.convert`` at
64x64 (centre crop) and 120x213 (9:16), and writes review sheets that put
our conversion next to the naive resize+quantise baseline.

Run from the repo root:  python3 examples/convert_demo.py
Outputs (git-ignored) in examples/out/:
  convert_photo.png              the synthetic source image
  convert_120x213_sheet.png      review sheet: ours | naive, thumbnail, palette
  convert_64x64_sheet.png        same at 64x64
  convert_sprite_sheet.png       a sprite (transparent background) with outline
  convert_120x213.png / ..._x6   the raw 1x result and a 6x upscale
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.convert import convert, naive_convert  # noqa: E402
from studio.export import save_png  # noqa: E402
from studio.review import review, review_sheet  # noqa: E402

OUT = Path(__file__).parent / "out"


def _soft(mask_img: Image.Image, blur: float) -> np.ndarray:
    return np.asarray(mask_img.filter(ImageFilter.GaussianBlur(blur)), dtype=np.float64)[..., None] / 255


def _paint(base, shape_fn, color, blur, size):
    m = Image.new("L", size, 0)
    shape_fn(ImageDraw.Draw(m))
    a = _soft(m, blur)
    return base * (1 - a) + np.array(color, float) * a, a


def synthetic_photo(w: int = 720, h: int = 1280, seed: int = 0) -> Image.Image:
    """A soft, noisy, photo-like countryside picture (deterministic)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    # sky: deep blue at the top -> pale warm haze at the horizon
    top, hor = np.array([52, 98, 178.0]), np.array([236, 214, 180.0])
    t = np.clip(yy / 0.62, 0, 1)[..., None] ** 1.3
    img = top * (1 - t) + hor * t
    # sun glow
    d = np.hypot((xx - 0.72) * w, (yy - 0.30) * h)
    img += np.array([255, 200, 120.0]) * np.exp(-(d / 260) ** 2)[..., None] * 0.35
    img, _ = _paint(img, lambda g: g.ellipse((w * .72 - 55, h * .30 - 55, w * .72 + 55, h * .30 + 55),
                                             fill=255), (255, 246, 214), 6, (w, h))
    # soft clouds
    for cx, cy, s in ((0.25, 0.16, 1.0), (0.55, 0.10, 0.7), (0.15, 0.36, 0.6)):
        def cloud(g, cx=cx, cy=cy, s=s):
            for ox, oy, r in ((-90, 10, 60), (-20, -20, 80), (60, 5, 65), (120, 20, 45)):
                r *= s
                x0, y0 = cx * w + ox * s, cy * h + oy * s
                g.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=255)
            g.rectangle((cx * w - 150 * s, cy * h + 10 * s, cx * w + 165 * s, cy * h + 60 * s), fill=0)
        img, _ = _paint(img, cloud, (250, 248, 244), 14, (w, h))
    # far hills (hazy) then near hills (saturated)
    xs = np.arange(w + 1)
    far = h * 0.58 + 40 * np.sin(xs / 120 + 1) + 25 * np.sin(xs / 47)
    img, _ = _paint(img, lambda g: g.polygon([(0, h)] + list(zip(xs, far)) + [(w, h)], fill=255),
                    (128, 150, 160), 5, (w, h))
    near = h * 0.68 + 55 * np.sin(xs / 160 + 2.5) + 18 * np.sin(xs / 37 + 1)
    img, hill = _paint(img, lambda g: g.polygon([(0, h)] + list(zip(xs, near)) + [(w, h)], fill=255),
                       (82, 140, 64), 4, (w, h))
    # field shading toward the bottom
    img = img * (1 - 0.35 * np.clip((yy - 0.75) / 0.25, 0, 1)[..., None] * hill)
    # house: walls, dark roof, window
    hx, hy = int(w * 0.30), int(h * 0.62)
    img, _ = _paint(img, lambda g: g.rectangle((hx, hy, hx + 150, hy + 110), fill=255), (226, 210, 186), 2, (w, h))
    img, _ = _paint(img, lambda g: g.polygon([(hx - 20, hy + 5), (hx + 75, hy - 70), (hx + 170, hy + 5)],
                                             fill=255), (150, 52, 46), 2, (w, h))
    img, _ = _paint(img, lambda g: g.rectangle((hx + 95, hy + 35, hx + 125, hy + 70), fill=255), (60, 50, 60), 1.5, (w, h))
    img, _ = _paint(img, lambda g: g.rectangle((hx + 25, hy + 50, hx + 60, hy + 110), fill=255), (96, 62, 44), 1.5, (w, h))
    # trees: dark trunks + blobby crowns
    for tx, ty, s in ((0.80, 0.63, 1.0), (0.10, 0.66, 0.8), (0.92, 0.70, 0.7)):
        def trunk(g, tx=tx, ty=ty, s=s):
            g.rectangle((tx * w - 8 * s, ty * h, tx * w + 8 * s, ty * h + 140 * s), fill=255)
        img, _ = _paint(img, trunk, (70, 46, 36), 1.5, (w, h))

        def crown(g, tx=tx, ty=ty, s=s):
            for ox, oy, r in ((0, -40, 70), (-50, 0, 55), (50, 5, 55), (0, 20, 60)):
                r *= s
                g.ellipse((tx * w + ox * s - r, ty * h + oy * s - r, tx * w + ox * s + r, ty * h + oy * s + r), fill=255)
        img, _ = _paint(img, crown, (40, 92, 52), 3, (w, h))
        # lit side of the crown
        def lit(g, tx=tx, ty=ty, s=s):
            r = 45 * s
            g.ellipse((tx * w - 30 * s - r, ty * h - 60 * s - r, tx * w - 30 * s + r, ty * h - 60 * s + r), fill=255)
        img2, a = _paint(img, lit, (96, 150, 70), 10, (w, h))
        img = img * 0.4 + img2 * 0.6
    # thin dark power line + pole (1-3 px at full res: must survive downscale)
    img, _ = _paint(img, lambda g: g.line([(0, h * 0.45), (w * 0.5, h * 0.50), (w, h * 0.44)],
                                          fill=255, width=3), (40, 36, 44), 0.6, (w, h))
    img, _ = _paint(img, lambda g: g.rectangle((w * 0.5 - 4, h * 0.50, w * 0.5 + 4, h * 0.80), fill=255),
                    (54, 40, 36), 0.8, (w, h))
    # flowers in the foreground
    for _ in range(40):
        fx, fy = rng.uniform(0, w), rng.uniform(h * 0.82, h)
        r = rng.uniform(5, 10)
        col = (240, 220, 90) if rng.random() < 0.6 else (236, 120, 110)
        img, _ = _paint(img, lambda g, fx=fx, fy=fy, r=r: g.ellipse((fx - r, fy - r, fx + r, fy + r), fill=255),
                        col, 2, (w, h))
    # film grain + slight vignette
    img += rng.normal(0, 9, img.shape)
    img *= (1 - 0.18 * (((xx - 0.5) * 2) ** 2 + ((yy - 0.5) * 2) ** 2) / 2)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def synthetic_sprite(size: int = 256, seed: int = 1) -> Image.Image:
    """A soft-shaded apple-ish object on a transparent background."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size] / size
    m = Image.new("L", (size, size), 0)
    g = ImageDraw.Draw(m)
    g.ellipse((size * .18, size * .25, size * .82, size * .88), fill=255)
    g.ellipse((size * .44, size * .08, size * .56, size * .32), fill=255)   # stem
    alpha = np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), float)
    light = np.clip(1.15 - 1.6 * np.hypot(xx - 0.38, yy - 0.42), 0.15, 1.0)[..., None]
    body = np.array([200, 44, 52.0]) * light + np.array([255, 230, 200.0]) * np.clip(light - 0.85, 0, 1) * 3
    stem = (yy < 0.3) & (abs(xx - 0.5) < 0.07)
    body[stem] = (90, 60, 40)
    body += rng.normal(0, 7, body.shape)
    rgba = np.dstack([np.clip(body, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    photo = synthetic_photo()
    photo.save(OUT / "convert_photo.png")
    for (w, h), kind in (((120, 213), "post"), ((64, 64), "scene")):
        ours = convert(photo, w, h, k=16, seed=0)
        naive = naive_convert(photo, w, h, k=16)
        rep = review(ours, kind=kind)
        nrep = review(naive, kind=kind)
        tag = f"{w}x{h}"
        save_png(ours, OUT / f"convert_{tag}.png")
        save_png(ours, OUT / f"convert_{tag}_x6.png", scale=6)
        review_sheet(ours, OUT / f"convert_{tag}_sheet.png", report=rep, compare=naive,
                     compare_label="naive resize+quantize", source=photo)
        print(f"--- {tag} ours ---\n{rep.summary()}\n--- {tag} naive ---\n{nrep.summary()}\n")
    sprite_src = synthetic_sprite()
    sprite = convert(sprite_src, 32, 32, k=7, outline=True)   # +1 outline colour
    rep = review(sprite, kind="sprite")
    review_sheet(sprite, OUT / "convert_sprite_sheet.png", report=rep,
                 compare=naive_convert(sprite_src, 32, 32, k=8), compare_label="naive", source=sprite_src)
    print(f"--- sprite 32x32 ---\n{rep.summary()}")


if __name__ == "__main__":
    main()
