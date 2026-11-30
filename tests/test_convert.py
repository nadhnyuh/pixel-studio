import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

from studio.canvas import TRANSPARENT, Canvas
from studio.convert import (checker_mask, cleanup, components, convert, elbow_mask,
                            fit_palette, k_centroid, kmeans_oklab, naive_convert,
                            orphan_mask, _lightness_lut)
from studio.palette import Palette


def photo(w=192, h=192, seed=0, noise=10.0):
    """Small photo-like image: vertical sky gradient, soft green hill, a
    red blob and grain."""
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h)[:, None, None]
    img = np.array([60, 100, 180.0]) * (1 - yy) + np.array([230, 215, 190.0]) * yy
    img = np.broadcast_to(img, (h, w, 3)).copy()
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((-w * 0.3, h * 0.55, w * 1.3, h * 1.6), fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), float)[..., None] / 255
    img = img * (1 - a) + np.array([70, 140, 60.0]) * a
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((w * 0.4, h * 0.6, w * 0.6, h * 0.8), fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(2)), float)[..., None] / 255
    img = img * (1 - a) + np.array([200, 50, 50.0]) * a
    img += rng.normal(0, noise, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def L_of(c):
    return c.palette.lab[c.data[c.data != TRANSPARENT], 0]


# --------------------------------------------------------------------------
# basic API
# --------------------------------------------------------------------------
def test_size_colours_and_determinism():
    im = photo()
    c = convert(im, 32, 24, k=8)
    assert isinstance(c, Canvas) and (c.w, c.h) == (32, 24)
    assert len(c.palette) <= 8 and len(np.unique(c.data)) <= 8
    again = convert(im, 32, 24, k=8)
    assert np.array_equal(c.data, again.data) and c.palette.colors == again.palette.colors


def test_height_none_keeps_aspect_and_inputs(tmp_path):
    im = photo(200, 100)
    assert (convert(im, 40).w, convert(im, 40).h) == (40, 20)
    p = tmp_path / "src.png"
    im.save(p)
    a = convert(p, 20, 10, k=6)
    b = convert(np.asarray(im), 20, 10, k=6)
    assert np.array_equal(a.data, b.data)


def test_bad_arguments():
    im = photo(64, 64)
    with pytest.raises(TypeError):
        convert(im, 16, palette=["#000000"])
    with pytest.raises(ValueError):
        convert(im, 16, smooth="gaussian")
    with pytest.raises(ValueError):
        convert(im, 16, downscale="bicubic")


def test_fixed_palette_and_limit(pal):
    im = photo()
    c = convert(im, 32, 32, palette=pal)
    assert c.palette is pal
    used = np.unique(c.data)
    assert used.max() < len(pal)
    lim = convert(im, 32, 32, palette=pal, limit=5)
    assert len(np.unique(lim.data)) <= 5


# --------------------------------------------------------------------------
# pixel-art properties
# --------------------------------------------------------------------------
def test_no_mud_on_hard_edges():
    # black/white split not aligned to the 8px blocks: averaging would make grey
    a = np.zeros((128, 128, 3), np.uint8)
    a[:, 61:] = 255
    c = convert(a, 16, 16, k=4)
    L = L_of(c)
    assert np.all((L < 0.15) | (L > 0.85))
    naive = naive_convert(a, 16, 16, k=4)
    Ln = L_of(naive)
    assert np.any((Ln > 0.2) & (Ln < 0.8))       # the baseline does make grey


def test_thin_dark_line_survives_downscale():
    im = Image.new("RGB", (256, 256), (225, 215, 190))
    ImageDraw.Draw(im).line([(0, 100), (255, 140)], fill=(30, 25, 35), width=2)
    c = convert(im, 32, 32, k=4)
    dark = c.palette.lab[c.data, 0] < 0.4
    cols_with_line = dark.any(axis=0).sum()
    assert cols_with_line >= 30                    # continuous across the width
    assert dark.sum(axis=0).max() <= 2             # and stays thin
    off = convert(im, 32, 32, k=4, expand=False)
    assert (off.palette.lab[off.data, 0] < 0.4).any(axis=0).sum() < cols_with_line


def test_cleaner_than_naive_on_noisy_photo():
    im = photo(noise=18)
    ours = convert(im, 48, 48, k=12)
    naive = naive_convert(im, 48, 48, k=12)
    o, n = orphan_mask(ours.data).sum(), orphan_mask(naive.data).sum()
    assert o < n
    assert o / ours.data.size < 0.005


def test_small_accent_gets_its_own_colour():
    a = np.zeros((160, 160, 3), np.uint8)
    a[:] = (70, 140, 60)
    a[:80] = (90, 160, 80)
    for x in range(10, 150, 30):                  # a few red flowers, ~1.5% area
        a[120:128, x:x + 8] = (220, 40, 50)
    c = convert(a, 40, 40, k=4)
    lab = c.palette.lab
    assert np.any(lab[:, 1] > 0.12)               # a red (a* high) colour exists
    reds = np.isin(c.data, np.flatnonzero(lab[:, 1] > 0.12))
    assert reds.sum() >= 4


def test_transparency_and_sprite_outline():
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((24, 24, 104, 104), fill=(200, 60, 60, 255))
    c = convert(im, 32, 32, k=4)
    assert c.data[0, 0] == TRANSPARENT and c.data[16, 16] != TRANSPARENT
    o = convert(im, 32, 32, k=4, outline=True)
    ring = (o.data != TRANSPARENT) & (c.data == TRANSPARENT)
    assert ring.sum() > 20
    assert np.all(o.data[ring] == o.palette.darkest())


def test_opaque_outline_option():
    a = np.full((128, 128, 3), 230, np.uint8)
    a[40:90, 40:90] = (40, 120, 40)
    c = convert(a, 32, 32, k=4, outline=True)
    plain = convert(a, 32, 32, k=4)
    Lc, Lp = c.palette.lab[c.data, 0], plain.palette.lab[plain.data, 0]
    changed = np.abs(Lc - Lp) > 1e-6
    assert changed.sum() > 10
    assert np.all(Lc[changed] < Lp[changed])       # contours are darker
    assert Lc.min() < Lp.min()                     # an outline colour was added


def test_dither_only_in_smooth_gradients():
    g = np.linspace(40, 220, 256)[:, None, None] * np.ones((256, 64, 3))
    g[..., 2] = 230
    src = g.astype(np.uint8)
    d = convert(src, 16, 64, k=6, dither=True)
    nd = convert(src, 16, 64, k=6, dither=False)
    assert checker_mask(d.data).sum() > 0
    assert checker_mask(nd.data).sum() == 0
    assert set(np.unique(d.data)) <= set(range(len(d.palette)))


def test_fit_palette_for_video_is_shared_and_stable():
    frames = [photo(seed=i) for i in range(6)]
    pal = fit_palette(frames, k=8, width=32)
    assert isinstance(pal, Palette) and len(pal) <= 8
    outs = [convert(f, 32, 32, palette=pal) for f in frames]
    assert all(o.palette is pal for o in outs)
    # same content + different grain -> nearly the same pixels (no flicker)
    diff = np.mean([(outs[0].data != o.data).mean() for o in outs[1:]])
    assert diff < 0.1
    assert fit_palette(frames, k=8, width=32).colors == pal.colors


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def test_kmeans_deterministic_and_k_centroid_dominant():
    rng = np.random.default_rng(3)
    pts = np.concatenate([rng.normal(0.2, 0.01, (200, 3)), rng.normal(0.8, 0.01, (200, 3))])
    a, b = kmeans_oklab(pts, 2, seed=1), kmeans_oklab(pts, 2, seed=1)
    assert np.allclose(a, b) and len(a) == 2
    blk = np.zeros((1, 9, 3))
    blk[0, :6] = (0.9, 0, 0)
    blk[0, 6:] = (0.1, 0, 0)
    assert np.allclose(k_centroid(blk, 2), (0.9, 0, 0))


def test_components_are_8_connected():
    d = np.zeros((5, 5), np.uint8)
    np.fill_diagonal(d, 1)
    _, sz = components(d)
    assert sz[0, 0] == 5 and sz[0, 1] == 20
    _, sz4 = components(d, diagonal=False)
    assert sz4[0, 0] == 1
    assert not orphan_mask(d).any()


def test_cleanup_orphans_and_elbows():
    pal = Palette("t", ["#101018", "#4e8a45", "#5a9650", "#fff6e4"])
    d = np.full((9, 9), 1, np.uint8)
    d[2, 2] = 2            # low-contrast orphan -> removed
    d[6, 6] = 3            # bright highlight -> kept
    out = cleanup(d, pal)
    assert out[2, 2] == 1 and out[6, 6] == 3
    # 1-px dark line with an L-corner
    e = np.full((8, 8), 1, np.uint8)
    for x, y in [(1, 1), (2, 1), (3, 1), (3, 2), (4, 3), (5, 4)]:
        e[y, x] = 0
    Lut = _lightness_lut(pal)
    assert elbow_mask(e, Lut)[1, 3]
    fixed = cleanup(e, pal)
    assert not elbow_mask(fixed, Lut).any()
    assert (fixed == 0).sum() == 5                 # only the corner went
