import numpy as np
import pytest

from studio.canvas import TRANSPARENT, Canvas
from studio.fx import (RampMap, add_cycle_slots, apply_field, base_indices, cone,
                       cycle_indices, dark_ramp, depth_fog, fog_layer, fog_ramp, god_rays,
                       identity_lut, light_pool, light_ramp, palette_lut, quantise, ramp_lut,
                       reflection, rim_light, shift_ramp, toward_lut, vignette)

RAMP = ["ink", "night_1", "night_2", "night_3", "sky_1", "sky_2", "sky_3"]


def night(pal, w=64, h=36):
    return Canvas(w, h, pal, fill="night_1")


def test_identity_and_palette_lut(pal):
    lut = palette_lut(pal, {"ink": "cream"})
    assert lut[pal["ink"]] == pal["cream"]
    assert (np.delete(lut, pal["ink"]) == np.delete(identity_lut(), pal["ink"])).all()
    assert lut[TRANSPARENT] == TRANSPARENT


def test_ramp_lut_shifts_along_ramp_and_clamps(pal):
    up = ramp_lut(pal, 2, [RAMP])
    assert up[pal["ink"]] == pal["night_2"]
    assert up[pal["sky_3"]] == pal["sky_3"]                    # clamped at the top
    down = ramp_lut(pal, -1, [RAMP])
    assert down[pal["ink"]] == pal["ink"]
    assert down[pal["night_3"]] == pal["night_2"]


def test_toward_lut_monotone_never_darkens(pal):
    lut = toward_lut(pal, "sun_1", 0.5, 0.05)
    L = pal.lab[:, 0]
    assert all(L[lut[i]] >= L[i] - 1e-6 for i in range(len(pal)))
    assert all(lut[i] < len(pal) for i in range(len(pal)))


def test_quantise_hard_vs_dithered():
    f = np.full((8, 8), 0.5)
    hard = quantise(f, 2, None)
    assert (hard == 1).all()
    d = quantise(np.full((8, 8), 0.25), 1, "bayer4", soft=1.0)
    assert 0.2 <= d.mean() <= 0.3 and set(np.unique(d)) == {0, 1}   # mean preserved


def test_light_pool_brightens_centre_not_edges(pal):
    c = night(pal)
    rm = light_ramp(pal, 3, key="sun_1")
    before = c.data.copy()
    light_pool(c, 32, 18, 12, rm, steps=3)
    L = pal.lab[:, 0]
    assert L[c.data[18, 32]] > L[before[18, 32]]
    assert c.data[0, 0] == before[0, 0]
    assert set(np.unique(c.data)) <= set(range(len(pal)))
    # deterministic
    c2 = night(pal)
    light_pool(c2, 32, 18, 12, rm, steps=3)
    assert (c.data == c2.data).all()


def test_light_pool_hard_bands_have_steps_levels(pal):
    c = Canvas(80, 9, pal, fill="ink")
    light_pool(c, 40, 4, 40, shift_ramp(pal, 3, [RAMP]), "linear", 3, dither=None)
    row = c.data[4]
    assert len(set(row.tolist())) == 4                         # 3 bands + untouched


def test_light_pool_respects_mask_protect_transparent(pal):
    c = night(pal)
    c.data[:5] = TRANSPARENT
    c.rect(30, 16, 4, 4, "red")
    m = np.zeros((c.h, c.w), bool)
    m[18:] = True
    light_pool(c, 32, 18, 30, light_ramp(pal, 2, key="sun_1"), mask=m, protect=["red"])
    assert (c.data[:5] == TRANSPARENT).all()
    assert (c.data[16:20, 30:34] == pal["red"]).all()
    assert (c.data[5:16] == pal["night_1"]).all()


def test_cone_lights_only_inside_angle(pal):
    c = night(pal, 64, 40)
    cone(c, (32, 0), 90, 40, 40, light_ramp(pal, 2, key="sun_1"), dither=None)
    assert c.data[20, 32] != pal["night_1"]                    # under the lamp
    assert c.data[2, 2] == pal["night_1"]                      # outside the cone


def test_god_rays_one_step_and_banded(pal):
    c = night(pal, 80, 60)
    rm = shift_ramp(pal, 1, [RAMP])
    god_rays(c, (10, 0), 60, 70, rm, n=4, seed=3)
    used = set(np.unique(c.data).tolist())
    assert used == {pal["night_1"], pal["night_2"]}            # +1 step only
    a = night(pal, 80, 60)
    god_rays(a, (10, 0), 60, 70, rm, n=4, seed=3)
    assert (a.data == c.data).all()


def test_rim_light_only_on_light_side(pal):
    c = night(pal, 20, 20)
    c.rect(5, 5, 8, 8, "ink")
    m = c.data == pal["ink"]
    rim = rim_light(c, m, "left", "sun_1")
    assert rim[5:13, 5].all() and not rim[:, 6:].any()
    assert (c.data[5:13, 5] == pal["sun_1"]).all()
    rim2 = rim_light(c, m, (1, -1), "cream", width=2)
    assert rim2[5:13, 11:13].all()


def test_vignette_darkens_corners_keeps_centre(pal):
    c = Canvas(64, 36, pal, fill="sky_1")
    vignette(c, dark_ramp(pal, 2, ramps=[RAMP]), 1.0)
    assert c.data[18, 32] == pal["sky_1"]
    assert pal.lab[c.data[0, 0], 0] < pal.lab[pal["sky_1"], 0]


def test_fog_layer_bottom_profile_and_wrap(pal):
    c = Canvas(64, 40, pal, fill="ink")
    fog_layer(c, (10, 30), fog_ramp(pal, "sky_2", 3), 0.9, profile="bottom", edge_amp=0)
    assert (c.data[:9] == pal["ink"]).all() and (c.data[31:] == pal["ink"]).all()
    L = pal.lab[:, 0]
    assert L[c.data[29]].mean() > L[c.data[12]].mean()
    # scrolling by the full width is identical (seamless)
    a, b = Canvas(64, 40, pal, fill="ink"), Canvas(64, 40, pal, fill="ink")
    fog_layer(a, (10, 30), fog_ramp(pal, "sky_2", 3), 0.8, wisps=0.6, offset=0)
    fog_layer(b, (10, 30), fog_ramp(pal, "sky_2", 3), 0.8, wisps=0.6, offset=64)
    assert (a.data == b.data).all()


def test_depth_fog_dict_planes(pal):
    c = Canvas(10, 10, pal, fill="ink")
    m = np.zeros((10, 10), bool)
    m[:5] = True
    depth_fog(c, {1.0: m}, fog_ramp(pal, "sky_2", 3), dither=None)
    assert (c.data[5:] == pal["ink"]).all() and (c.data[:5] != pal["ink"]).all()


def test_reflection_mirrors_rows(pal):
    c = Canvas(20, 20, pal, fill="ink")
    c.rect(8, 6, 2, 4, "sun_1")                                # rows 6-9 above axis 10
    reflection(c, (0, 10, 20, 10), 10, ripple=None)
    assert (c.data[10:14, 8:10] == pal["sun_1"]).all()         # rows 10..13 mirror 9..6
    assert c.data[14, 8] == pal["ink"]


def test_reflection_darken_bright_only_and_stretch(pal):
    c = Canvas(20, 30, pal, fill="night_1")
    c.rect(8, 8, 2, 2, "cream")
    dm = dark_ramp(pal, 1, ramps=[RAMP + ["cream"]])
    reflection(c, (0, 10, 20, 20), 10, None, dm, bright_only=0.8, stretch=3)
    col = c.data[10:20, 8]
    assert (col[:6] == dm.level(1)[pal["cream"]]).all()        # 2 rows x3 stretch
    assert (c.data[10:, 0] == pal["night_1"]).all()            # dark sources don't reflect


def test_reflection_ripple_loops(pal):
    from studio.animate import render_loop

    def f(t):
        c = Canvas(20, 20, pal, fill="ink")
        c.rect(8, 2, 3, 8, "sun_1")
        return reflection(c, (0, 10, 20, 10), 10, (1, 4), t=t, period=1.0)
    fr = render_loop(f, 2, 12)
    assert (fr[0].data == f(2.0).data).all()
    assert any((a.data != fr[0].data).any() for a in fr[1:])


def test_cycle_slots_excluded_from_luts(pal):
    p2, slots = add_cycle_slots(pal, {"rain": ["night_1", "night_1", "night_2", "sky_1", "night_1"]})
    lo, hi = slots["rain"]
    assert (lo, hi) == (len(pal), len(pal) + 4)
    assert cycle_indices(p2) == set(range(lo, hi + 1))
    assert not set(base_indices(p2)) & cycle_indices(p2)
    for lut in (toward_lut(p2, "sun_1", 0.6, 0.1), fog_ramp(p2, "sky_2", 2).level(2),
                ramp_lut(p2, 1), light_ramp(p2, 3, key="sun_1").level(3)):
        assert not set(lut[:lo].tolist()) & cycle_indices(p2)     # never produce a slot
        assert (lut[lo:hi + 1] == np.arange(lo, hi + 1)).all()   # slots never remapped


def test_rampmap_power_and_errors(pal):
    lut = ramp_lut(pal, 1, [RAMP])
    rm = RampMap.power(lut, 3)
    assert rm.level(3)[pal["ink"]] == pal["night_3"]
    assert rm.level(9)[pal["ink"]] == pal["night_3"]
    assert (rm.level(0) == identity_lut()).all()
    with pytest.raises(ValueError):
        RampMap([])
    c = night(pal)
    apply_field(c, np.ones((c.h, c.w)), lut, 2, dither=None)    # bare LUT accepted
    assert (c.data == pal["night_3"]).all()


# ---------------------------------------------------------------- cycling
from studio.fx import CycleSpec, apply_cycles, check_loop, paint_path, paint_phase, render_cycled  # noqa: E402
from studio.review import review  # noqa: E402


def test_cyclespec_shift_rotate_pingpong_pattern():
    s = CycleSpec((0, 1, 2, 3), 8)
    assert [s.shift(f) for f in range(9)] == [0, 0, 1, 1, 2, 2, 3, 3, 0]
    r = CycleSpec((0, 1, 2, 3), 4, direction=-1)
    assert [r.shift(f) for f in range(4)] == [0, 3, 2, 1]
    p = CycleSpec((0, 1, 2), 4, mode="pingpong")
    assert [p.shift(f) for f in range(4)] == [0, 1, 2, 1]
    q = CycleSpec((0, 1, 2), 8, pattern=(0, 0, 0, 2))
    assert [q.shift(f) for f in range(8)] == [0, 0, 0, 0, 0, 0, 2, 2]
    with pytest.raises(ValueError):
        CycleSpec((0, 1), 0)


def test_apply_cycles_rotates_colours_and_flows_forward(pal):
    p2, slots = add_cycle_slots(pal, {"w": ["night_1", "night_2", "night_3", "sky_1"]})
    lo, hi = slots["w"]
    c = Canvas(1, 8, p2, fill="ink")
    paint_phase(c, slots["w"], axis="v")
    assert c.data[:, 0].tolist() == [lo, lo + 1, lo + 2, lo + 3] * 2
    spec = CycleSpec.slots(slots["w"], 4)
    f1 = apply_cycles(c, [spec], 1)
    # the colour at row 0 moves to row 1 (flows down)
    assert p2.colors[f1.data[1, 0]] == p2.colors[c.data[0, 0]]
    assert (apply_cycles(c, [spec], 4).data == c.data).all()
    assert (c.data[:, 0] >= lo).all()                       # source untouched


def test_apply_cycles_mask_and_overlap(pal):
    p2, slots = add_cycle_slots(pal, {"a": ["ink", "cream"]})
    c = Canvas(4, 1, p2)
    c.data[0] = slots["a"][0]
    m = np.array([[True, True, False, False]])
    out = apply_cycles(c, [CycleSpec.slots(slots["a"], 2, mask=m)], 1)
    assert out.data[0].tolist() == [slots["a"][1]] * 2 + [slots["a"][0]] * 2
    with pytest.raises(ValueError):
        apply_cycles(c, [CycleSpec.slots(slots["a"], 2), CycleSpec.slots(slots["a"], 4)], 1)


def test_render_cycled_is_seamless_and_checks_period(pal):
    p2, slots = add_cycle_slots(pal, {"rain": ["night_1", "night_1", "night_2", "sky_1", "night_1"],
                                      "water": ["night_2", "night_3", "sky_1", "night_3"]})
    c = Canvas(40, 30, p2, fill="night_1")
    for x0 in range(0, 40, 7):
        from studio.canvas import line_points
        paint_path(c, line_points(x0, 0, x0 + 6, 12), slots["rain"], offset=x0)
    paint_phase(c, slots["water"], (0, 20, 40, 10), axis="water", jitter=2, seed=1)
    specs = [CycleSpec.slots(slots["rain"], 10), CycleSpec.slots(slots["water"], 24)]
    fr = render_cycled(c, specs, 10, 12)
    assert len(fr) == 120
    rep = review(fr, "scene")
    assert rep["loop_seam"].status == "pass"
    used = set()
    for f in fr:
        used |= set(np.unique(f.data).tolist())
    assert used <= set(range(len(p2)))
    with pytest.raises(ValueError):
        check_loop([CycleSpec.slots(slots["rain"], 7)], 96)
    with pytest.raises(ValueError):
        render_cycled(c, [CycleSpec.slots(slots["rain"], 7)], 8, 12)


# ---------------------------------------------------------------- mood palettes
def test_mood_palettes_match_builder_and_budget():
    import json
    from studio.fx import ramps_of
    from studio.fx.moods import MOODS, build_mood
    from studio.palette import PALETTE_DIR, load_palette
    assert len(MOODS) >= 9
    for n in MOODS:
        on_disk = json.loads((PALETTE_DIR / f"mood-{n}.json").read_text())
        assert on_disk == build_mood(n), f"regenerate: python3 -m studio.fx.moods ({n})"
        p = load_palette(f"mood-{n}")
        assert 24 <= len(p) <= 40
        r = ramps_of(p)
        assert {"ambient", "key", "accent", "fog", "material"} <= set(r)
        L = p.lab[:, 0]
        for v in r.values():
            assert (np.diff(L[v]) > -1e-6).all()                  # dark -> light
        assert len(set(p.colors)) == len(p)
        assert p.meta["mood"] in ("night", "day")


def test_mood_light_ramp_turns_ambient_warm(pal):
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    c = Canvas(40, 20, p, fill="amb_4")
    light_pool(c, 20, 10, 12, light_ramp(p, 3, key="key"), steps=3, dither=None)
    centre = p.lab[c.data[10, 20]]
    assert centre[0] > p.lab[p["amb_4"], 0]
    hue = np.degrees(np.arctan2(centre[2], centre[1])) % 360
    assert 20 <= hue <= 110                                        # warm, lamp-coloured
