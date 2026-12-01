"""Parts extracted from the big scenes: palette_from_lch, ridge_profile,
quantise_rows, halo_bands, edge_rim, light_streak, phone_sheet, floor props."""
import numpy as np
from PIL import Image

from studio.canvas import Canvas
from studio.export import phone_sheet
from studio.fx import edge_rim, halo_bands, light_streak, quantise_rows
from studio.palette import lch_hex, load_palette, palette_from_lch
from studio.parts.land import ridge_profile
from studio.parts.props import contact_shadow, floor_boards, wallet, winged_coin

PAL = load_palette("house")


def test_palette_from_lch_gamut_and_ramps():
    spec = [("a", .2, .03, 280), ("b", .5, .4, 30), ("c", .9, .05, 95)]
    p = palette_from_lch("t", spec, ramps={"r": ["a", "b"]})
    assert p.names == ["a", "b", "c"] and len(p) == 3
    assert p.colors[1] == lch_hex(.5, .4, 30) and p.colors[0].startswith("#")
    assert lch_hex(.5, .4, 30) == lch_hex(.5, .4, 30)
    assert p.lab[0, 0] < p.lab[1, 0] < p.lab[2, 0]


def test_ridge_profile_deterministic_and_follows_points():
    a = ridge_profile(0, 100, [(0, 50), (99, 20)], 1.0, 3)
    b = ridge_profile(0, 100, [(0, 50), (99, 20)], 1.0, 3)
    assert (a == b).all() and len(a) == 100 and a.dtype.kind == "i"
    assert (a != ridge_profile(0, 100, [(0, 50), (99, 20)], 1.0, 4)).any()
    assert abs(a[:10].mean() - 50) < abs(a[-10:].mean() - 50)
    flat = ridge_profile(0, 64, [(0, 30), (63, 30)], 0.0, 1)
    assert (flat == 30).all()


def test_quantise_rows_levels_and_stripes():
    f = np.tile(np.linspace(0, 3, 40)[:, None], (1, 10))
    out = quantise_rows(f, [7, 8, 9, 10])
    assert set(np.unique(out)) <= {7, 8, 9, 10} and out[0, 0] == 7 and out[-1, 0] == 10
    assert (out == out[:, :1]).all()                   # rows only, never a checker


def test_halo_bands_lights_only_and_deterministic():
    def mk():
        c = Canvas(60, 60, PAL, fill="night_1")
        return halo_bands(c, 30, 30, [(5, "cream"), (12, "sun_1"), (20, "night_3")], seed=1)
    a, b = mk(), mk()
    assert (a.data == b.data).all()
    assert a.data[30, 30] == PAL["cream"] and a.data[0, 0] == PAL["night_1"]
    lab = PAL.lab[:, 0]
    assert (lab[a.data] >= lab[Canvas(60, 60, PAL, fill="night_1").data]).all()
    c = Canvas(60, 60, PAL, fill="cream")
    halo_bands(c, 30, 30, [(20, "night_3")])
    assert (c.data == PAL["cream"]).all()             # never darkens


def test_edge_rim_grades_by_distance():
    c = Canvas(100, 10, PAL, fill="night_1")
    done = edge_rim(c, range(100), 5, 50, [(10, "cream"), (30, "sun_1")])
    assert c.data[5, 50] == PAL["cream"] and c.data[5, 70] == PAL["sun_1"]
    assert c.data[5, 95] == PAL["night_1"] and done.sum() == 59


def test_light_streak_loops_and_narrows():
    def mk(t):
        c = Canvas(40, 80, PAL, fill="night_1")
        return light_streak(c, 20, 2, ["cream", "sun_1", "night_3"], 40, t=t, period=4.0)
    a, b = mk(0.0), mk(4.0)
    assert (a.data == b.data).all()                    # seamless loop
    top, bot = (a.data[3] != PAL["night_1"]).sum(), (a.data[40] != PAL["night_1"]).sum()
    assert top > bot >= 0 and (a.data[:, :5] == PAL["night_1"]).all()


def test_phone_sheet_writes_png(tmp_path):
    c = Canvas(320, 320, PAL, fill="night_1")
    p = phone_sheet(c, tmp_path / "x" / "phone.png")
    im = Image.open(p)
    assert im.size[0] >= 560 and im.size[1] >= 360


def test_floor_and_coin_props_deterministic():
    def mk():
        c = Canvas(90, 60, PAL, fill="haze")
        floor_boards(c, 20)
        winged_coin(c, 20, 10, 3)
        wallet(c, 40, 40)
        contact_shadow(c, 5, 50, 10)
        return c
    assert (mk().data == mk().data).all()
    c = mk()
    assert c.data[50, 7] == PAL["skin_1"] and c.data[10, 20] != PAL["haze"]
    assert (c.data[26:, :] == PAL["skin_1"]).any()
