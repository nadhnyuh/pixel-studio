import json
import subprocess

import numpy as np
from PIL import Image

from studio import font
from studio.animate import render_loop, saw
from studio.canvas import TRANSPARENT, Canvas
from studio.export import (OUT_H, OUT_W, SAFE_BOX, compose_vertical, save_gif,
                           save_mp4, save_png)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height,pix_fmt,codec_name,color_space,"
                          "color_primaries,color_transfer,r_frame_rate,nb_frames:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def frames(pal, n=24):
    def f(t):
        c = Canvas(30, 20, pal, fill="sky_2")
        c.rect(int(saw(t, n / 12) * 30), 8, 4, 4, "red")
        return c
    return render_loop(f, n / 12, 12)


def test_png(pal, tmp_path):
    c = Canvas(10, 6, pal).px(1, 1, "red")
    p = save_png(c, tmp_path / "a.png", scale=3)
    im = Image.open(p)
    assert im.size == (30, 18) and im.mode == "RGBA"
    assert im.getpixel((4, 4))[:3] == tuple(pal.rgb[pal["red"]])
    assert im.getpixel((0, 0))[3] == 0


def test_gif(pal, tmp_path):
    p = save_gif(frames(pal), tmp_path / "a.gif", fps=12, scale=2)
    im = Image.open(p)
    assert im.n_frames == 24 and im.size == (60, 40)
    total = 0
    for i in range(im.n_frames):
        im.seek(i)
        total += im.info["duration"]
    assert total == 2000


def test_mp4_duration_size_tags(pal, tmp_path):
    p = save_mp4(frames(pal, 36), tmp_path / "a.mp4", fps=12, scale=6)
    info = probe(p)
    s = info["streams"][0]
    assert (s["width"], s["height"]) == (180, 120)
    assert s["codec_name"] == "h264" and s["pix_fmt"] == "yuv420p"
    assert s["color_space"] == "bt709" and s["color_primaries"] == "bt709"
    assert s["color_transfer"] == "bt709" and s["r_frame_rate"] == "24/1"
    assert abs(float(info["format"]["duration"]) - 3.0) < 0.05
    assert int(s["nb_frames"]) == 72


def test_mp4_odd_size_padded(pal, tmp_path):
    fr = [Canvas(7, 5, pal, fill=1) for _ in range(12)]
    s = probe(save_mp4(fr, tmp_path / "o.mp4", fps=12, scale=1))["streams"][0]
    assert (s["width"], s["height"]) == (8, 6)


def test_compose_vertical_size_and_safe_zone(pal):
    art = Canvas(180, 320, pal, fill="sky_2")
    base = compose_vertical(art)
    assert (base.w, base.h) == (OUT_W, OUT_H) == (1080, 1920)
    assert (base.data == pal["sky_2"]).all()          # 180x320 fills exactly at x6
    x0, y0, x1, y1 = SAFE_BOX
    assert x1 <= 1080 * 0.88 and y1 <= 1920 * 0.80
    cap = "how it feels when the rain stops and the whole street smells like Tết…"
    for valign in ("top", "center", "bottom"):
        out = compose_vertical(art, cap, valign=valign, shadow="rose")
        ys, xs = np.nonzero(out.data != base.data)
        assert len(xs) > 0
        assert xs.min() >= x0 and xs.max() < x1 and ys.min() >= y0 and ys.max() < y1, valign
        # text pixels align to the 6px art grid
        assert (xs.min() % 6) == 0 and (ys.min() % 6) == 0


def test_compose_letterbox_and_shrink(pal):
    art = Canvas(64, 64, pal, fill="red")
    out = compose_vertical(art, "x " * 400)            # very long caption must shrink
    assert (out.w, out.h) == (1080, 1920)
    assert out.get(0, 0) == pal.darkest() and out.get(540, 960) == pal["red"]
    assert TRANSPARENT not in np.unique(out.data)
