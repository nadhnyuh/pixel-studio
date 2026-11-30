"""pier / boat / reeds / moths / fireflies, irregular light pools, light-only
reflections, review auto-exempting FX specks."""
import numpy as np

from studio.canvas import TRANSPARENT, Canvas
from studio.fx import light_pool, light_ramp, reflection
from studio.palette import load_palette
from studio.parts.pier import pier, post_xs, rowboat, sailboat
from studio.parts.reeds import reeds
from studio.parts.weather import fireflies, moths
from studio.review import fx_speck_mask, review

PAL = load_palette("house")


def cv(fill="night_1"):
    return Canvas(96, 54, PAL, fill=fill)


def test_pier_posts_vertical_and_deterministic():
    a, b = cv(), cv()
    pier(a, 10, 80, 30, post_gap=12, seed=2)
    pier(b, 10, 80, 30, post_gap=12, seed=2)
    assert (a.data == b.data).all()
    for x in post_xs(10, 80, 12):
        assert (a.data[33:43, x] == PAL["wood_3"]).all()
        assert (a.data[33:43, x + 1] == PAL["wood_0"]).all()     # exactly vertical
    assert (a.data[43:, 40] == PAL["night_1"]).all()


def test_boats_loop_and_stay_on_palette():
    for fn in (rowboat, sailboat):
        f0, f1 = cv(), cv()
        fn(f0, 48, 40, t=0.0, period=2.0)
        fn(f1, 48, 40, t=2.0, period=2.0)
        assert (f0.data == f1.data).all()                        # loops after one period
        assert (f0.data != PAL["night_1"]).sum() > 30
    c = cv()
    sailboat(c, 48, 40)
    assert (c.data[:, 48] != PAL["night_1"]).sum() >= 22          # vertical mast


def test_reeds_sway_and_loop():
    def f(t):
        c = cv("sky_1"); reeds(c, 5, 60, 50, seed=1, t=t, period=2.0); return c.data
    assert (f(0.0) == f(2.0)).all()
    assert not (f(0.0) == f(0.5)).all()
    assert (f(0.0) != PAL["sky_1"]).sum() > 100


def test_moths_orbit_loop_and_stay_near_light():
    c0, c1, c2 = cv(), cv(), cv()
    moths(c0, (48, 20), 12, n=6, seed=3, t=0.0, period=2.0)
    moths(c1, (48, 20), 12, n=6, seed=3, t=2.0, period=2.0)
    moths(c2, (48, 20), 12, n=6, seed=3, t=0.7, period=2.0)
    assert (c0.data == c1.data).all() and not (c0.data == c2.data).all()
    ys, xs = np.nonzero(c0.data != PAL["night_1"])
    assert abs(xs - 48).max() <= 14 and abs(ys - 20).max() <= 10


def test_fireflies_inside_rect():
    c = cv()
    fireflies(c, (10, 10, 40, 30), n=8, seed=1, t=0.3, period=2.0)
    ys, xs = np.nonzero(c.data != PAL["night_1"])
    assert len(xs) and xs.min() >= 10 and xs.max() < 50 and ys.min() >= 10 and ys.max() < 40


def _pool(shape):
    c = Canvas(80, 80, PAL, fill="night_1")
    rm = light_ramp(PAL, 3, key="sun_1")
    light_pool(c, 40, 40, 30, rm, steps=3, shape=shape, seed=4, dither=None, soft=0)
    return c.data != PAL["night_1"]


def test_irregular_pool_is_not_round():
    def radii(m):
        ys, xs = np.nonzero(m)
        ang = np.arctan2(ys - 40, xs - 40)
        r = np.hypot(ys - 40, xs - 40)
        return np.array([r[(ang >= a) & (ang < a + .5)].max() for a in np.arange(-3.1, 3, .5)])
    rd, ri = radii(_pool("round")), radii(_pool("irregular"))
    assert ri.std() > 3 * max(rd.std(), 0.3)
    assert (_pool("irregular") == _pool("irregular")).all()


def test_reflection_lights_only():
    c = Canvas(64, 40, PAL, fill="night_1")
    c.rect(0, 20, 64, 20, "night_2")
    c.rect(10, 5, 4, 4, "sun_1"); c.rect(50, 5, 4, 4, "sun_1")   # two lamps
    reflection(c, (0, 20, 64, 20), 20, ripple=None, stretch=1.0, lights=[(12, 7)], light_radius=6)
    sun = PAL["sun_1"]
    assert (c.data[20:, 8:16] == sun).any()
    assert not (c.data[20:, 48:56] == sun).any()                  # other lamp ignored


def test_review_exempts_stars_but_not_noise():
    c = Canvas(60, 80, PAL, fill="night_1")
    rng = np.random.default_rng(0)
    for _ in range(25):
        c.px(int(rng.integers(0, 60)), int(rng.integers(0, 80)), "cream")
    assert fx_speck_mask(c).sum() >= 20
    assert review(c, "scene")["orphans"].value < 0.005
    d = Canvas(60, 80, PAL, fill="night_1")
    d.noise_fill((0, 0, 60, 80), ["night_1", "night_2", "night_3", "ink"], seed=3)
    assert review(d, "scene").status("orphans") == "fail"
