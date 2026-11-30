import numpy as np
import pytest

from studio.canvas import TRANSPARENT, Canvas
from studio.palette import srgb_to_oklab
from studio.parts import figure
from studio.review import PASS, WARN, review

GY = 60


def snow(pal, w=120, h=72):
    c = Canvas(w, h, pal, fill="sky_3")
    c.rect(0, GY, w, h - GY, "sky_2")
    return c


def draw(pal, **kw):
    c, out = snow(pal), {}
    kw.setdefault("shadow", False)
    kw.setdefault("line_to", GY)
    figure.person(c, 60, GY, out=out, **kw)
    return c, out["rect"]


def body_mask(c):
    return (c.data != c.palette.index("sky_3")) & (c.data != c.palette.index("sky_2"))


def components8(m):
    seen, n = np.zeros_like(m), 0
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]:
            continue
        n += 1
        st = [(y, x)]
        seen[y, x] = True
        while st:
            a, b = st.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = a + dy, b + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        st.append((yy, xx))
    return n


@pytest.mark.parametrize("pose", figure.POSES)
@pytest.mark.parametrize("h", [20, 28, 40])
def test_size_ground_and_connected(pal, pose, h):
    kw = dict(h=h, pose=pose, tool=None, light_dir=1)
    if pose in ("sit", "fish"):
        kw["seat_h"] = h // 4
    c, (x, y, w, hh) = draw(pal, **kw)
    m = body_mask(c)
    ys, xs = np.nonzero(m)
    assert ys.max() == GY                                   # soles touch the ground row, nothing below
    assert (x, y, w, hh) == (xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
    if pose in ("stand", "walk"):
        assert hh == h                                       # incl. hat
    else:
        assert 0.55 * h <= hh <= h
    assert components8(m) == 1                              # one liquid silhouette
    assert w <= (0.6 * h + 4 if pose != "fish" else 1.7 * h)   # the rod is long


def test_head_is_about_a_seventh(pal):
    c, (x, y, w, h) = draw(pal, h=42, pose="stand", hat="beanie")
    m = body_mask(c)
    widths = m.sum(1)
    top = [r for r in range(y, y + h) if widths[r] < widths[y + 12]]
    head_rows = 0
    for r in range(y, y + h):
        if widths[r] >= 0.85 * widths[y + 12]:
            break
        head_rows += 1
    assert 4 <= head_rows <= 9 and head_rows <= h / 4.5       # narrower than the shoulders
    assert top


@pytest.mark.parametrize("pose", ["stand", "walk", "sit"])
def test_rim_on_light_side(pal, pose):
    rim = pal.index("sun_2")
    for s in (1, -1):
        kw = dict(pose=pose, light_dir=s, h=32, tool=None)
        if pose == "sit":
            kw["seat_h"] = 8
        c, (x, y, w, h) = draw(pal, **kw)
        ys, xs = np.nonzero(c.data == rim)
        assert xs.size >= 8
        assert np.sign(xs.mean() - 60) == s            # figure centre column is x=60
        # rim sits on silhouette edges only
        m = body_mask(c)
        assert all(not m[yy, xx + s] for yy, xx in zip(ys, xs) if yy < GY - 1 and 0 <= xx + s < c.w)


def test_values_not_flat(pal):
    c, r = draw(pal, h=28, pose="stand")
    m = body_mask(c)
    L = pal.lab[:, 0][c.data[m]]
    assert len(np.unique(np.round(L, 2))) >= 3
    cnt = np.bincount(c.data[m], minlength=256)
    assert (cnt >= 0.04 * m.sum()).sum() >= 3               # three tones with real area


def test_shadow_falls_away_from_light_and_touches_feet(pal):
    for s in (1, -1):
        c = snow(pal)
        figure.person(c, 60, GY, h=30, light_dir=s)
        sh = (c.data != snow(pal).data) & ~body_mask(c) | (c.data != snow(pal).data)
        ys, xs = np.nonzero((c.data != snow(pal).data)[GY:, :])
        assert ys.size
        assert np.sign(xs.mean() - 60) == -s
        assert c.get(60, GY + 1) == pal.index("night_1")    # contact line under the boots
        assert sh.any()


def test_tools_and_bad_args(pal):
    for kw in (dict(tool="umbrella", pose="stand"), dict(pose="fish", facing=-1)):
        c, (x, y, w, h) = draw(pal, h=30, **kw)
        assert components8(body_mask(c)) == 1
    c, _ = draw(pal, h=30, pose="fish")
    assert (c.data == pal.index("wood_2")).sum() >= 15       # rod drawn
    with pytest.raises(ValueError):
        figure.person(snow(pal), 60, GY, pose="dance")
    with pytest.raises(ValueError):
        figure.person(snow(pal), 60, GY, h=5)


def test_deterministic_and_facing_mirrors_arms(pal):
    a, _ = draw(pal, h=28, pose="walk", facing=1, seed=3)
    b, _ = draw(pal, h=28, pose="walk", facing=1, seed=3)
    assert np.array_equal(a.data, b.data)
    d, _ = draw(pal, h=28, pose="walk", facing=-1)
    assert not np.array_equal(a.data, d.data)


# ---- review: figure_readable -------------------------------------------------

def test_review_figure_readable_pass_on_person(pal):
    c, rect = draw(pal, h=30, pose="stand")
    r = review(c, "cinematic", figures=[rect])
    assert r.status("figure_readable") == PASS, r.summary()
    ms = body_mask(c)
    assert review(c, "cinematic", figures=[ms]).status("figure_readable") == PASS


def test_review_figure_readable_warns_low_contrast(pal):
    c = Canvas(60, 60, pal, fill="night_2")
    c.rect(24, 30, 8, 20, "night_1")                       # near-black on dark ground, ~box
    r = review(c, "cinematic", figures=[(22, 28, 12, 24)])
    assert r.status("figure_readable") == WARN
    assert "contrast" in r["figure_readable"].note or "silhouette" in r["figure_readable"].note


def test_review_figure_readable_warns_boxy_flat(pal):
    c = Canvas(60, 60, pal, fill="sky_3")
    c.rect(20, 20, 12, 30, "ink")                          # high contrast but a plain slab
    r = review(c, "cinematic", figures=[(18, 18, 16, 34)])
    assert r.status("figure_readable") == WARN
    note = r["figure_readable"].note
    assert "boxy" in note and "flat" in note


def test_review_figure_skipped_without_figures(pal):
    c, _ = draw(pal, h=30)
    assert review(c, "cinematic").status("figure_readable") == "skip"


def test_review_figure_on_real_fixture_snow_lamp():
    from tests.test_review import _load_master
    c = _load_master("2026-11-30-snow-lamp")
    r = review(c, "cinematic", figures=[(128, 184, 22, 26)])      # umbrella figure of v-old scene
    assert r.status("figure_readable") in (WARN, PASS)
    assert "figure_readable" in r.summary()
