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


# ---------------------------------------------------------------- 16:9 master
from studio.export import (LAND_H, LAND_W, SAFE_BOX_LANDSCAPE, bright_focus,  # noqa: E402
                           compose_landscape, derive_vertical)


def master(pal):
    c = Canvas(320, 180, pal, fill="night_1")
    c.rect(0, 120, 320, 60, "ink")
    c.rect(212, 50, 3, 3, "cream")                       # the accent light
    return c


def _ink_box(out, base):
    ys, xs = np.nonzero(out.data != base.data)
    return xs.min(), ys.min(), xs.max(), ys.max()


def test_compose_landscape_exact_x6_and_caption_safe(pal):
    art = master(pal)
    out = compose_landscape(art)
    assert (out.w, out.h) == (LAND_W, LAND_H) == (1920, 1080)
    assert (out.data == art.upscale(6).data).all()
    cap = compose_landscape(art, "the night we met")
    x0, y0, x1, y1 = _ink_box(cap, out)
    bx0, by0, bx1, by1 = SAFE_BOX_LANDSCAPE
    assert bx0 <= x0 and x1 < bx1 and by0 <= y0 and y1 < by1
    assert y0 > 1080 * 0.6                               # lower third by default
    assert x0 % 6 == 0 and y0 % 6 == 0                   # on the art pixel grid


def test_bright_focus_finds_accent(pal):
    assert bright_focus(master(pal)) == (213, 51)


def test_derive_vertical_modes(pal):
    art = master(pal)
    for mode in ("reframe", "letterbox", "extend"):
        v = derive_vertical(art, mode)
        assert (v.w, v.h) == (OUT_W, OUT_H)
    r = derive_vertical(art, "reframe")                  # 90x160 x12, full bleed, around the lamp
    crop = art.crop(213 - 45, 51 - 80 if 51 - 80 > 0 else 0, 90, 160)
    assert (r.data == crop.upscale(12).data).all()
    r2 = derive_vertical(art, "reframe", focal_x=0, fill=False)
    assert (r2.data[60:1860] == art.crop(0, 0, 108, 180).upscale(10).data).all()
    assert (r2.data[:60] == pal.darkest()).all()
    lb, rect = derive_vertical(art, "letterbox", return_rect=True)
    assert rect == (60, 690, 960, 540)
    assert (lb.data[690:1230, 60:1020] == art.upscale(3).data).all()
    ex = derive_vertical(art, "extend")
    assert (ex.data[690:1230, 60:1020] == art.upscale(3).data).all()
    black = (lb.data == pal.darkest()).mean()
    assert (ex.data == pal.darkest()).mean() < black     # bars filled with the dimmed scene
    L = pal.lab[:, 0]
    assert L[ex.data[:690]].mean() <= L[r.data[:690]].mean()


def test_derive_vertical_caption_in_safe_box(pal):
    art = master(pal)
    for mode in ("reframe", "letterbox", "extend"):
        base = derive_vertical(art, mode)
        cap = derive_vertical(art, mode, caption="i still remember")
        x0, y0, x1, y1 = _ink_box(cap, base)
        bx0, by0, bx1, by1 = SAFE_BOX
        assert bx0 <= x0 and x1 < bx1 and by0 <= y0 and y1 < by1, mode
        if mode != "reframe":
            assert y1 < 690                              # above the art band


def test_crop_master_and_square_derivations(pal):
    from studio.export import crop_master
    m = Canvas(320, 320, pal, fill="night_1")
    m.rect(70, 70, 180, 180, "night_2")                  # the shared central square
    m.px(160, 160, "cream")
    h = crop_master(m, "16x9")
    v = crop_master(m, "9x16")
    assert (h.w, h.h) == (320, 180) and (v.w, v.h) == (180, 320)
    assert (h.data == m.data[70:250]).all() and (v.data == m.data[:, 70:250]).all()
    assert (crop_master(m, "16x9", focal=(0, 0)).data == m.data[:180]).all()
    assert (crop_master(m, "9x16", focal=400).data == m.data[:, 140:]).all()
    L = compose_landscape(m)
    assert (L.w, L.h) == (1920, 1080) and (L.data == h.upscale(6).data).all()
    V = derive_vertical(m)
    assert (V.w, V.h) == (1080, 1920) and (V.data == v.upscale(6).data).all()
    Vc = derive_vertical(m, caption="stay")
    ys, xs = np.nonzero(Vc.data != V.data)
    x0, y0, x1, y1 = SAFE_BOX
    assert xs.min() >= x0 and xs.max() < x1 and ys.min() >= y0 and ys.max() < y1
    import pytest
    with pytest.raises(ValueError):
        crop_master(m, "4x3")
