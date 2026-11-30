"""Stage 0: thumbnail value study for snow-lamp (flat value masses only).

320x320 master; grey values are OKLab-L targets. Saves values_1x.png,
values_x2.png and values_thumb.png (1/4 size squint test) next to this file.
Run: python3 works/2026-11-30-snow-lamp/wip/value_study.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
W = H = 320


def L2grey(L):
    # OKLab L of a neutral grey -> sRGB value
    lin = L ** 3
    s = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    return (np.clip(s, 0, 1) * 255).round().astype(np.uint8)


Lm = np.zeros((H, W))
yy, xx = np.mgrid[0:H, 0:W]
# sky: darker at top, glow near horizon (all < .25)
Lm[:] = 0.13 + 0.11 * (yy / 188.0) ** 1.6
# far treeline / roofs y 170-190
far = (yy > 176 + 5 * np.sin(xx / 9.0) + 3 * np.sin(xx / 3.7)) & (yy < 192)
Lm[far] = 0.20
# ground snow: far .33 -> near .20
g = yy >= 190
Lm[g] = 0.33 - 0.13 * np.clip((yy[g] - 190) / 130.0, 0, 1)
# mid trees (trunks + crowns as blobs)
for tx, top in ((96, 120), (140, 140), (250, 128), (290, 150)):
    crown = ((xx - tx) / 22.0) ** 2 + ((yy - (top + 25)) / 30.0) ** 2 < 1
    Lm[crown & (yy < 200)] = 0.16
    Lm[(abs(xx - tx) < 2) & (yy >= top + 20) & (yy < 204)] = 0.15
# pool on snow
pd = ((xx - 208) / 46.0) ** 2 + ((yy - 229) / 10.0) ** 2
Lm[pd < 1] = 0.45
Lm[pd < 0.55] = 0.58
Lm[pd < 0.2] = 0.72
# halo in air
hd = np.hypot(xx - 208, yy - 128)
Lm[(hd < 26) & (yy < 190)] = np.maximum(Lm[(hd < 26) & (yy < 190)], 0.27)
Lm[(hd < 16) & (yy < 190)] = 0.34
Lm[(hd < 8)] = 0.5
# lamp pole + head
Lm[(xx >= 207) & (xx <= 208) & (yy > 132) & (yy < 229)] = 0.12
Lm[(abs(xx - 208) <= 3) & (abs(yy - 128) <= 4)] = 0.88
# bench
Lm[(xx > 162) & (xx < 196) & (yy > 214) & (yy < 218)] = 0.14
Lm[(xx > 162) & (xx < 196) & (yy > 205) & (yy < 209)] = 0.14
Lm[(xx > 162) & (xx < 196) & (yy == 205)] = 0.6
# figure
Lm[(abs(xx - 178) <= 2) & (yy > 192) & (yy < 207)] = 0.13
Lm[(abs(xx - 178) <= 5) & (yy > 188) & (yy < 193)] = 0.13
# frame trees (near, darkest) + overhead branches
for tx, w in ((22, 9), (300, 8)):
    Lm[(abs(xx - tx) < w) & (yy < 300)] = 0.10
arch = (yy < 40 + 25 * np.cos((xx - 160) / 70.0) - 18) & ((yy < 16) | (np.sin(xx / 5.0 + yy / 7.0) > 0.6))
Lm[arch] = 0.11
# foreground snow mound, dark
fg = yy > 292 - 10 * np.sin(xx / 40.0)
Lm[fg] = 0.17

img = L2grey(Lm)
Image.fromarray(img).save(HERE / "values_1x.png")
Image.fromarray(img).resize((W * 2, H * 2), Image.NEAREST).save(HERE / "values_x2.png")
Image.fromarray(img).resize((W // 4, H // 4), Image.BOX).resize((W, H), Image.NEAREST).save(
    HERE / "values_thumb.png")
# crop guides
im = Image.fromarray(img).convert("RGB").resize((W * 2, H * 2), Image.NEAREST)
d = ImageDraw.Draw(im)
d.rectangle((0, 140, 639, 500), outline=(255, 80, 80))
d.rectangle((140, 0, 500, 639), outline=(80, 200, 255))
d.rectangle((220, 296, 420, 340), outline=(255, 255, 0))     # 16:9 text zone
im.save(HERE / "values_guides.png")
for name, m in (("master", Lm), ("16x9", Lm[70:250]), ("9x16", Lm[:, 70:250])):
    print(name, f"L<.25 {np.mean(m < .25):.1%}  L<.40 {np.mean(m < .4):.1%}  "
          f">.75 {np.mean(m > .75):.2%}  p99 {np.percentile(m, 99):.2f}")
