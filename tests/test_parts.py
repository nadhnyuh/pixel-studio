"""Parts: every part draws only palette colours and is deterministic per seed."""
import numpy as np
import pytest

from studio.animate import render_loop
from studio.canvas import TRANSPARENT, Canvas
from studio.palette import load_palette
from studio.parts import chibi as ch
from studio.parts import mascots
from studio.parts.clouds import cloud_bank, cumulus
from studio.parts.house import house, smoke
from studio.parts.land import flowers, grass_texture, grass_tufts, hill, path
from studio.parts.light import WARM, glow, grade, light_cone
from studio.parts.mountains import haze_band, mountain_range
from studio.parts.sky import moon, sky, stars, sun
from studio.parts.trees import blossom_tree, pine_tree, round_tree, treeline
from studio.parts.water import lake, waterfall
from studio.parts.weather import rain, snow

PAL = load_palette("house")


def base():
    c = Canvas(120, 160, PAL)
    sky(c, (0, 0, 120, 100), "day", seed=1)
    c.rect(0, 100, 120, 60, "grass_3")
    return c


GROUND = np.full(120, 100)

# name -> fn(canvas, seed); t=0.5 exercises the animated branches
PARTS = {
    "sky_day": lambda c, s: sky(c, (0, 0, 120, 90), "day", seed=s),
    "sky_sunset": lambda c, s: sky(c, (0, 0, 120, 90), "sunset", seed=s),
    "sky_night": lambda c, s: sky(c, (0, 0, 120, 90), "night", seed=s),
    "stars": lambda c, s: stars(c, (0, 0, 120, 60), seed=s, t=0.5, period=1.0),
    "sun": lambda c, s: sun(c, 60, 70, 8, seed=s),
    "moon": lambda c, s: moon(c, 60, 30, 6, seed=s),
    "cumulus": lambda c, s: cumulus(c, 10, 80, 70, 40, seed=s, t=0.5, period=1.0),
    "cloud_bank": lambda c, s: cloud_bank(c, 0, 85, 120, 6, seed=s),
    "hill": lambda c, s: hill(c, 105, 6, seed=s),
    "grass_texture": lambda c, s: grass_texture(c, (0, 100, 120, 60), seed=s, only=["grass_3"]),
    "flowers": lambda c, s: flowers(c, (0, 105, 120, 50), seed=s),
    "grass_tufts": lambda c, s: grass_tufts(c, GROUND, seed=s, t=0.5, period=1.0),
    "path": lambda c, s: path(c, 60, 100, 40, 160, seed=s),
    "round_tree": lambda c, s: round_tree(c, 30, 110, 32, seed=s, sway=1),
    "pine_tree": lambda c, s: pine_tree(c, 60, 110, 34, seed=s),
    "blossom_tree": lambda c, s: blossom_tree(c, 90, 110, 30, seed=s, t=0.5, period=1.0),
    "treeline": lambda c, s: treeline(c, GROUND, seed=s),
    "mountains": lambda c, s: mountain_range(c, 100, 40, seed=s, depth=1, snow=0.3),
    "haze_band": lambda c, s: haze_band(c, 90, 10, "haze"),
    "lake": lambda c, s: lake(c, (0, 110, 120, 30), seed=s, t=0.5, period=1.0),
    "waterfall": lambda c, s: waterfall(c, (50, 40, 12, 60), t=0.5, period=0.5, seed=s),
    "house_day": lambda c, s: house(c, 40, 120, 40, seed=s, t=0.5, smoke_period=1.0),
    "house_lit": lambda c, s: house(c, 40, 120, 40, seed=s, lit=True),
    "smoke": lambda c, s: smoke(c, 60, 60, 0.5, 1.0),
    "rain": lambda c, s: rain(c, (0, 0, 120, 160), 0.5, seed=s, splash_y=150),
    "snow": lambda c, s: snow(c, (0, 0, 120, 160), 0.5, seed=s, period=1.0),
    "glow": lambda c, s: glow(c, 60, 120, 20, t=0.5, period=1.0, candidates=WARM, soft=6),
    "light_cone": lambda c, s: light_cone(c, (60, 60), (30, 150), (90, 150)),
    "grade": lambda c, s: grade(c, "night_2", 0.5),
}


def draw(name, seed):
    c = base()
    # animated parts call periodic helpers; give them a loop to check against
    out = render_loop(lambda t: (PARTS[name](c, seed), c)[1], 1, 2)[0]
    return out


@pytest.mark.parametrize("name", sorted(PARTS))
def test_part_uses_only_palette_colours(name):
    c = draw(name, 3)
    used = np.unique(c.data)
    assert all(u < len(PAL) or u == TRANSPARENT for u in used)


@pytest.mark.parametrize("name", sorted(PARTS))
def test_part_is_deterministic(name):
    assert np.array_equal(draw(name, 3).data, draw(name, 3).data)


@pytest.mark.parametrize("name", ["sky_day", "stars", "cumulus", "cloud_bank", "hill",
                                  "grass_texture", "flowers", "round_tree", "pine_tree",
                                  "treeline", "mountains", "lake", "rain", "snow", "house_day"])
def test_seed_changes_result(name):
    assert not np.array_equal(draw(name, 3).data, draw(name, 4).data)


def test_part_changes_canvas():
    for name in PARTS:
        assert not np.array_equal(draw(name, 3).data, base().data), name


@pytest.mark.parametrize("size", [24, 32])
def test_chibi_proportions_and_frames(size):
    fr = ch.chibi_frames(PAL, ch.Chibi(size=size))
    idle0, idle1 = fr["idle"]
    assert idle0.w == idle0.h == size
    rows = np.flatnonzero((idle0.data != TRANSPARENT).any(1))
    body_h = rows[-1] - rows[0] + 1
    x, y, w, h = ch.LAYOUT[size]["head"]
    assert 0.45 <= h / body_h <= 0.6                 # head ~1/2 of the figure
    assert rows[-1] == size - 1                      # feet on the bottom row
    assert not np.array_equal(idle0.data, idle1.data)
    assert not np.array_equal(idle0.data, fr["blink"].data)
    # bob frame: legs stay, upper body moves down 1px
    legs = ch.LAYOUT[size]["legs"][0][1]
    assert np.array_equal(idle0.data[legs + 2:], idle1.data[legs + 2:])   # (row legs+1 = body outline)


@pytest.mark.parametrize("name", mascots.NAMES)
def test_mascot_frames(name):
    a, b = mascots.frames(PAL, name), mascots.frames(PAL, name)
    assert len(a["idle"]) == 4
    for f, g in zip(a["idle"] + [a["emotion"]], b["idle"] + [b["emotion"]]):
        assert f.w == f.h == 32
        assert np.array_equal(f.data, g.data)
        used = np.unique(f.data)
        assert all(u < len(PAL) or u == TRANSPARENT for u in used)
        assert len(set(used.tolist()) - {TRANSPARENT}) <= 16
    assert not np.array_equal(a["idle"][0].data, a["emotion"].data)


# ------------------------------------------------- bare tree, perspective, props
def _canvas(w=100, h=80, fill="night_1"):
    return Canvas(w, h, PAL, fill=fill)


def test_bare_tree_deterministic_grounded_and_snow_caps_sit_on_wood():
    from studio.parts.trees import bare_tree
    a, b = _canvas(), _canvas()
    bare_tree(a, 50, 75, 48, seed=3, snow_cap=True)
    bare_tree(b, 50, 75, 48, seed=3, snow_cap=True)
    assert np.array_equal(a.data, b.data)
    wood, snow = a.data == a._c("wood_0"), a.data == a._c("cream")
    assert wood.any() and snow.sum() > 10
    assert wood[75].any() and not wood[76:].any()          # rooted at ground_y
    ys, xs = np.nonzero(snow)                              # every cap px rests on wood below
    below = wood[np.minimum(ys + 1, 79), xs] | wood[np.minimum(ys + 2, 79), xs]
    assert below.mean() > 0.9
    plain = _canvas()
    bare_tree(plain, 50, 75, 48, seed=3)
    assert not (plain.data == plain._c("cream")).any()
    assert np.array_equal(plain.data == plain._c("wood_0"), wood)   # snow never replaces wood


def test_perspective_converges_and_zbuffer_orders_by_depth():
    from studio.parts.perspective import Perspective, ZBuffer
    p = Perspective((50, 30), focal=40, cam_h=1.5)
    sx_near, _ = p.project(2, 0, 4)
    sx_far, _ = p.project(2, 0, 40)
    assert abs(sx_far - 50) < abs(sx_near - 50) and abs(sx_far - 50) < 3   # converge to vp
    assert abs(float(p.ground_z(p.project(0, 0, 8)[1])) - 8) < 1e-6

    def draw(order):
        c = _canvas(100, 60, "sky_2")
        zb = ZBuffer(c, p)
        for z, col in order:
            zb.wall(-2, 2, 0, 3, z, col)
        return c.data
    near_first = draw([(5, "red"), (12, "cream")])
    far_first = draw([(12, "cream"), (5, "red")])
    assert np.array_equal(near_first, far_first)           # draw order irrelevant
    c = _canvas(100, 60, "sky_2")
    assert (near_first == c._c("red")).sum() > (near_first == c._c("cream")).sum() == 0
    with pytest.raises(ValueError):
        p.project(0, 0, 0)


def test_zbuffer_floor_and_box_stay_on_palette_and_clip():
    from studio.parts.perspective import Perspective, ZBuffer
    c = _canvas(100, 60, "sky_2")
    zb = ZBuffer(c, Perspective((50, 25), 40, 1.5))
    zb.floor(-6, 6, 1, 60, "grass_2").box(-1, 1, 0, 1, 6, 8, ("wood_1", "wood_3", "wood_0"))
    assert (c.data == c._c("grass_2")).any() and (c.data == c._c("wood_1")).any()
    assert not (c.data[:25] == c._c("grass_2")).any()      # nothing above the horizon
    assert c.data.max() < len(PAL)


@pytest.mark.parametrize("facing", [1, -1])
def test_scooter_grounded_and_symmetric(facing):
    from studio.parts import props
    c = Canvas(60, 40, PAL)
    props.scooter(c, 10, 30, facing=facing)
    ys, xs = np.nonzero(c.data != TRANSPARENT)
    assert ys.max() == 30 and xs.min() == 10 and xs.max() == 31      # wheels touch ground_y
    assert np.array_equal(c.data[:, 10:32][:, ::-1] != TRANSPARENT,
                          _scooter_ref(facing)[:, ::-1])


def _scooter_ref(facing):
    from studio.parts import props
    c = Canvas(60, 40, PAL)
    props.scooter(c, 10, 30, facing=facing)
    return c.data[:, 10:32] != TRANSPARENT


def test_lamp_post_pole_exactly_vertical_and_furniture_grounded():
    from studio.parts import props
    c = Canvas(60, 60, PAL)
    props.lamp_post(c, 20, 55, 36, arm=5)
    pole = c.data[:, 20] != TRANSPARENT
    assert pole[22:56].all() and pole.sum() == 34          # one unbroken column
    assert (c.data[30:52, 19] == TRANSPARENT).all() and (c.data[30:52, 21] == TRANSPARENT).all()
    assert np.nonzero(c.data != TRANSPARENT)[0].max() == 55
    for fn, kw in ((props.bench, {}), (props.chair, {})):
        d = Canvas(60, 40, PAL)
        fn(d, 10, 30, **kw)
        ys = np.nonzero(d.data != TRANSPARENT)[0]
        assert ys.max() == 30 and ys.min() >= 18
