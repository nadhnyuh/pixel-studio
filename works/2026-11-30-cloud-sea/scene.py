"""Cloud sea at golden hour: jagged peaks piercing a sea of clouds, a low sun
half-hidden behind the far cloud horizon, a dark pine ridge with a tiny
traveller. Square 320x320 world; 16:9 = rows 70-249, 9:16 = cols 70-249.

Run from the repo root:  python3 works/2026-11-30-cloud-sea/scene.py [stage]
stages: value | still | all (default all)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from studio.canvas import TRANSPARENT, Canvas  # noqa: E402
from studio.palette import Palette, _gamut_fit, oklab_to_srgb, rgb_to_hex  # noqa: E402

N = 320                     # square master
CROP = 70                   # 16:9 rows / 9:16 cols start
WIP = HERE / "wip"
OUT = HERE / "out"
FINAL = HERE / "final"


# ---------------------------------------------------------------------------
# value thumbnail (stage 1): 80x80, 6 greys, big masses only
# ---------------------------------------------------------------------------
def value_study():
    g = Image.new("L", (80, 80))
    px = np.zeros((80, 80), np.uint8)
    yy, xx = np.mgrid[0:80, 0:80]
    # sky: dark top -> bright glow at horizon around the sun
    sx, sy = 52, 36
    px[:] = np.clip(70 + (yy * 2.2) + 60 * np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / 300), 0, 235)
    # far peaks (hazy, mid-light)
    far = 37 - np.maximum(0, 14 - np.abs(xx - 24) * 0.9) - np.maximum(0, 7 - np.abs(xx - 68) * 0.8)
    px[(yy > far) & (yy < 38)] = 165
    # cloud sea, darker toward viewer
    for y0, v in ((37, 175), (41, 150), (46, 130), (53, 112), (62, 98)):
        px[yy >= y0] = v
    px[(np.hypot(xx - sx, yy - sy) < 3)] = 255
    # mid ridges (violet) piercing
    mid = 44 - np.maximum(0, 9 - np.abs(xx - 8) * 0.6) - np.maximum(0, 7 - np.abs(xx - 74) * 0.7)
    px[(yy > mid) & (yy < 47) & ((xx < 22) | (xx > 64))] = 110
    # near ridge, near-black, diagonal from left + right wing
    near_l = 50 + xx * 0.32
    near_r = 52 + (80 - xx) * 0.45
    px[(yy > near_l) & (xx < 60)] = 35
    px[(yy > near_r) & (xx > 58)] = 55
    g = Image.fromarray(px)
    WIP.mkdir(exist_ok=True)
    big = g.resize((320, 320), Image.NEAREST)
    # mark crops
    from PIL import ImageDraw
    big = big.convert("RGB")
    d = ImageDraw.Draw(big)
    d.rectangle((0, 70, 319, 249), outline=(255, 60, 60))
    d.rectangle((70, 0, 249, 319), outline=(60, 160, 255))
    d.rectangle((70, 70, 249, 249), outline=(255, 255, 0))
    big.resize((640, 640), Image.NEAREST).save(WIP / "01_value_thumb.png")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("value", "all"):
        value_study()
