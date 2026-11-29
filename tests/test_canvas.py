import numpy as np
import pytest

from studio.canvas import TRANSPARENT, Canvas, MATRICES


def l_corners(mask):
    """Number of L-shaped (doubled) corner pixels in a 1px path mask."""
    m = np.pad(mask, 1)
    n = 0
    for y, x in np.argwhere(mask):
        y += 1
        x += 1
        for dx in (-1, 1):
            for dy in (-1, 1):
                if m[y, x + dx] and m[y + dy, x] and not m[y + dy, x + dx]:
                    n += 1
    return n


def test_basic_pixels(pal):
    c = Canvas(8, 6, pal)
    assert c.data.dtype == np.uint8 and (c.data == TRANSPARENT).all()
    c.px(1, 2, "ink").px(100, 100, 0)            # out of bounds is clipped
    assert c.get(1, 2) == pal["ink"] and c.get(-1, 0) == TRANSPARENT
    c.rect(0, 0, 8, 6, "cream", fill=False)
    assert c.data[0].tolist() == [pal["cream"]] * 8
    assert c.get(3, 3) == TRANSPARENT


@pytest.mark.parametrize("end", [(19, 7), (7, 19), (19, 19), (0, 13), (19, 0), (13, 2), (3, 17)])
def test_line_no_doubled_pixels(pal, end):
    c = Canvas(20, 20, pal)
    c.line(0, 0, *end, 0) if end[0] else c.line(19, 0, *end, 0)
    m = c.data != TRANSPARENT
    assert l_corners(m) == 0
    # exactly one pixel per step of the major axis
    dx, dy = abs(end[0] - (0 if end[0] else 19)), end[1]
    assert m.sum() == max(dx, dy) + 1


def test_line_steady_segments(pal):
    c = Canvas(20, 10, pal).line(0, 0, 17, 5, 0)   # 1:3 slope -> runs of 3
    runs = [int(r.sum()) for r in (c.data != TRANSPARENT)[:6]]
    assert runs == [3, 3, 3, 3, 3, 3]


def test_polyline_pixel_perfect(pal):
    c = Canvas(20, 20, pal)
    c.polyline([(2, 2), (10, 2), (10, 10), (2, 18)], 0)
    assert l_corners(c.data != TRANSPARENT) == 0


@pytest.mark.parametrize("w,h", [(1, 1), (2, 3), (5, 5), (6, 6), (7, 4), (12, 9), (16, 16), (3, 20), (21, 8)])
@pytest.mark.parametrize("fill", [False, True])
def test_ellipse_symmetric(pal, w, h, fill):
    c = Canvas(30, 30, pal).ellipse(3, 4, w, h, 0, fill=fill)
    m = c.data != TRANSPARENT
    sub = m[4:4 + h, 3:3 + w]
    assert m.sum() == sub.sum(), "ellipse leaves its bounding box"
    assert np.array_equal(sub, sub[:, ::-1]) and np.array_equal(sub, sub[::-1])
    assert sub.any(0).all() and sub.any(1).all(), "ellipse must touch every row/col"
    if not fill and w > 2 and h > 2:
        assert l_corners(m) == 0


def test_circle(pal):
    c = Canvas(11, 11, pal).circle(5, 5, 5, 0, fill=True)
    m = c.data != TRANSPARENT
    assert np.array_equal(m, m.T) and m[5].all() and not m[0, 0]


def test_polygon_and_flood_fill(pal):
    c = Canvas(10, 10, pal).polygon([(0, 0), (10, 0), (10, 10), (0, 10)], 1)
    assert (c.data == 1).all()
    c = Canvas(10, 10, pal).polygon([(0, 0), (10, 0), (0, 10)], 1)
    assert c.get(1, 1) == 1 and c.get(9, 9) == TRANSPARENT
    c = Canvas(10, 10, pal).rect(0, 0, 10, 10, 2, fill=False)
    c.flood_fill(5, 5, 3)
    assert (c.data[1:9, 1:9] == 3).all() and c.get(0, 0) == 2


def test_dither_gradient(pal):
    c = Canvas(16, 32, pal).dither_gradient((0, 0, 16, 32), [1, 2], "v")
    assert set(np.unique(c.data)) == {1, 2}
    top, bot = (c.data[:4] == 1).mean(), (c.data[-4:] == 1).mean()
    assert top == 1.0 and bot == 0.0
    mid = (c.data[12:20] == 2).mean()
    assert 0.3 < mid < 0.7
    # pattern anchored to canvas coords -> deterministic and tileable
    c2 = Canvas(16, 32, pal).dither_gradient((0, 0, 16, 32), [1, 2], "v")
    assert np.array_equal(c.data, c2.data)
    assert MATRICES["bayer4"].shape == (4, 4)
    r = Canvas(21, 21, pal).dither_gradient((0, 0, 21, 21), [1, 2, 3], "radial")
    assert r.get(10, 10) == 1 and r.get(0, 0) == TRANSPARENT


def test_noise_fill_seeded(pal):
    a = Canvas(20, 20, pal, fill=0).noise_fill((0, 0, 20, 20), [1, 2], seed=3, density=0.5)
    b = Canvas(20, 20, pal, fill=0).noise_fill((0, 0, 20, 20), [1, 2], seed=3, density=0.5)
    assert np.array_equal(a.data, b.data)
    assert 0.3 < (a.data != 0).mean() < 0.7
    o = Canvas(4, 1, pal, fill=0).px(0, 0, 5).noise_fill((0, 0, 4, 1), [1], only=[5])
    assert o.data.tolist() == [[1, 0, 0, 0]]


def test_outline(pal):
    c = Canvas(9, 9, pal).rect(3, 3, 3, 3, "grass_2")
    o = c.copy().outline("ink")
    ring = (o.data == pal["ink"])
    assert ring.sum() == 12 and not ring[2, 2]            # 4-way: no corners
    assert ring[2, 3] and ring[6, 5] and o.get(4, 4) == pal["grass_2"]
    d = c.copy().outline("ink", diagonal=True)
    assert (d.data == pal["ink"]).sum() == 16
    s = c.copy().outline("ink", selective=True)
    lit = s.get(3, 2)       # top side faces the top-left light
    assert lit != pal["ink"] and pal.lightness(lit) < pal.lightness("grass_2")
    assert s.get(4, 6) == pal["ink"]                       # shadow side


def test_blit_flip_copy_and_output(pal):
    spr = Canvas(3, 2, pal).px(0, 0, 1).px(2, 1, 2)
    c = Canvas(5, 5, pal, fill=0).blit(spr, 1, 1, flip_x=True)
    assert c.get(3, 1) == 1 and c.get(1, 2) == 2 and c.get(2, 1) == 0
    c.blit(spr, -2, -1)                                    # clipped
    assert c.get(0, 0) == 2
    cp = c.copy()
    cp.px(0, 0, 3)
    assert c.get(0, 0) == 2
    rgba = c.to_rgba()
    assert rgba.shape == (5, 5, 4) and rgba[4, 4, 3] == 255
    img = Canvas(3, 2, pal).px(0, 0, 1).to_image(4)
    assert img.size == (12, 8) and img.getpixel((3, 3))[:3] == tuple(pal.rgb[1])
    assert img.getpixel((4, 0))[3] == 0


def test_blit_remaps_other_palette(pal):
    from studio.palette import load_palette
    other = load_palette("paleto-deep-sea")
    spr = Canvas(1, 1, other).px(0, 0, other.colors.index("#ffffff"))
    c = Canvas(1, 1, pal).blit(spr, 0, 0)
    assert c.get(0, 0) == pal.lightest()
