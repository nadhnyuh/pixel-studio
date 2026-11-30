import numpy as np
import pytest
from PIL import Image

from studio.animate import render_loop, saw
from studio.canvas import Canvas
from studio.palette import Palette, ramp
from studio.review import (FAIL, PASS, SKIP, WARN, Report, flicker_mask, review,
                           review_sheet, thumbnail, wcag_contrast)


def clean_scene(pal, w=60, h=80):
    c = Canvas(w, h, pal, fill="sky_2")
    c.rect(0, 50, w, h - 50, "grass_2")
    c.rect(20, 34, 20, 16, "cream")
    c.polygon([(18, 34), (30, 24), (42, 34)], "red")
    c.rect(26, 42, 5, 8, "wood_1")
    return c


def sprite(pal, outline=True):
    c = Canvas(24, 24, pal)
    c.circle(12, 12, 8, "red", fill=True)
    c.circle(10, 9, 3, "orange", fill=True)
    if outline:
        c.outline("ink")
    return c


def test_clean_scene_passes(pal):
    r = review(clean_scene(pal), "scene")
    assert isinstance(r, Report) and r.ok
    for name in ("colors", "palette", "orphans", "specks", "elbows"):
        assert r.status(name) == PASS, r.summary()
    assert r["orphans"].value == 0
    assert r.status("loop_seam") == SKIP and r.status("pillow") == SKIP
    s = r.summary()
    assert "uncalibrated" in s and "orphans" in s and s.startswith("review scene 60x80")


def test_noise_fails_orphans(pal):
    c = clean_scene(pal)
    c.noise_fill((0, 0, 60, 50), ["sky_1", "sky_2", "sky_3", "haze"], seed=3)
    r = review(c, "scene")
    assert r.status("orphans") == FAIL and not r.ok
    # the same noise marked as intended texture is not counted
    m = np.zeros((80, 60), bool)
    m[:50] = True
    assert review(c, "scene", mask=m).status("orphans") == PASS


def test_dither_checkerboard_is_not_orphans(pal):
    c = Canvas(40, 40, pal, fill="sky_1")
    c.dither_gradient((0, 0, 40, 40), ["sky_1", "sky_3"], "v", matrix="bayer2")
    assert review(c, "scene")["orphans"].value < 0.005
    c4 = Canvas(40, 40, pal, fill="sky_1")
    c4.dither_gradient((0, 0, 40, 40), ["sky_1", "sky_3"], "v", matrix="bayer4")
    assert review(c4, "scene")["orphans"].value < 0.005


def test_colour_count_limits():
    pal = Palette("many", [f"#{i * 6:02x}{(255 - i * 6):02x}80" for i in range(40)])
    c = Canvas(40, 4, pal)
    c.data[:] = np.arange(40)[None, :]
    r = review(c, "scene")
    assert r.status("colors") == FAIL and r["colors"].value == 40
    assert review(c, "scene", max_colors=64).status("colors") != FAIL
    s = Canvas(40, 4, pal)
    s.data[:, :12] = np.arange(12)[None, :]
    assert review(s, "sprite").status("colors") == WARN      # 12 > 8


def test_palette_conformity(pal):
    c = clean_scene(pal)
    assert review(c, palette=pal).status("palette") == PASS
    other = Palette("odd", ["#123456", "#abcdef"])
    o = Canvas(10, 10, other, fill=0)
    o.rect(0, 0, 5, 10, 1)
    r = review(o, palette=pal)
    assert r.status("palette") == FAIL and "#123456" in r["palette"].note


def test_elbows_on_sprite_lines(pal):
    c = Canvas(16, 16, pal, fill="sky_3")
    for x, y in [(2, 2), (3, 2), (4, 2), (4, 3), (5, 4), (6, 5), (6, 6), (7, 7), (7, 8), (8, 8), (9, 9)]:
        c.px(x, y, "ink")
    r = review(c, "scene")
    assert r["elbows"].value >= 2
    good = Canvas(16, 16, pal, fill="sky_3").line(2, 2, 12, 8, "ink")
    assert review(good, "scene")["elbows"].value == 0


def test_sprite_silhouette_contrast(pal):
    assert review(sprite(pal, outline=True), "sprite").status("silhouette") == PASS
    weak = Canvas(24, 24, pal)
    weak.circle(12, 12, 8, "sky_1", fill=True)             # mid-blue on mid-grey
    assert review(weak, "sprite").status("silhouette") in (WARN, FAIL)
    assert wcag_contrast((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)


def test_value_spread(pal):
    flat = Canvas(40, 40, pal, fill="sky_2").rect(0, 20, 40, 20, "sky_3")
    assert review(flat, "scene").status("values") == FAIL
    assert review(clean_scene(pal), "scene").status("values") in (PASS, WARN)


def test_thumbnail_and_focal(pal):
    post = Canvas(180, 320, pal, fill="sky_2")
    assert thumbnail(post, width=45).shape == (80, 45, 3)
    assert thumbnail(post).shape == (80, 45, 3)
    post.rect(70, 150, 40, 40, "ink")
    r = review(post, "post", focal=(70, 150, 40, 40))
    assert r.status("thumbnail") == PASS and r.status("silhouette") == PASS
    faint = Canvas(180, 320, pal, fill="sky_2").rect(70, 150, 40, 40, "sky_3")
    assert review(faint, "post", focal=(70, 150, 40, 40)).status("thumbnail") != PASS


def test_safe_zone(pal):
    post = Canvas(180, 320, pal, fill="sky_2")
    post.rect(70, 150, 40, 40, "ink")
    ok = review(post, "post", focal=(70, 150, 40, 40), text=[(20, 30, 100, 20)])
    assert ok.status("safe_zone") == PASS
    bad = review(post, "post", focal=(70, 150, 40, 40), text=[(20, 280, 100, 20)])
    assert bad.status("safe_zone") == FAIL and not bad.ok
    assert review(sprite(pal), "sprite").status("safe_zone") == SKIP


def test_banding_flags_parallel_staircases(pal):
    c = Canvas(60, 60, pal, fill="grass_1")
    for b in range(6):              # 6 short dark|mid|light staircases with a
        for j in range(4):          # 2-px mid-tone band that shifts in parallel
            y, x = b * 10 + j, 10 + j + (b % 3) * 12
            c.rect(0, y, x, 1, "grass_0")
            c.rect(x, y, 2, 1, "grass_2")
            c.rect(x + 2, y, 60, 1, "grass_4")
    assert review(c, "scene").status("banding") == WARN
    assert review(clean_scene(pal), "scene").status("banding") == PASS


def test_pillow_shading_detected(pal):
    rp = Palette("r", ["#1b1421"] + ramp("#c4493b", 4))
    pillow = Canvas(32, 32, rp)
    for r, col in ((13, 0), (12, 1), (9, 2), (6, 3), (3, 4)):   # concentric rings
        pillow.circle(16, 16, r, col, fill=True)
    assert review(pillow, "sprite").status("pillow") == WARN
    lit = Canvas(32, 32, rp)
    lit.circle(16, 16, 13, 0, fill=True).circle(16, 16, 12, 2, fill=True)
    lit.circle(12, 12, 6, 3, fill=True).circle(11, 11, 2, 4, fill=True)
    lit.circle(21, 21, 5, 1, fill=True)
    assert review(lit, "sprite").status("pillow") == PASS


def scroller(pal):
    def frame(t):
        c = Canvas(48, 8, pal, fill="sky_2")
        off = int(saw(t, 2) * 48)
        for k in range(0, 48, 8):
            c.rect((k + off) % 48, 2, 2, 3, "ink")
        return c
    return render_loop(frame, 2, 12)


def test_loop_seam_and_flicker(pal):
    good = review(scroller(pal), "scene")
    assert good.frames == 24 and good.status("loop_seam") == PASS
    assert good.status("flicker") == PASS
    slide = [Canvas(60, 8, pal, fill="sky_2").rect(i * 2, 0, 4, 8, "ink") for i in range(20)]
    assert review(slide, "scene").status("loop_seam") == FAIL
    blink = []
    for i in range(12):
        c = Canvas(20, 20, pal, fill="sky_2").rect(2, 2, 16, 16, "grass_2")
        if i % 2:
            c.rect(8, 8, 6, 6, "cream")
        blink.append(c)
    fm = flicker_mask(blink)
    assert fm.sum() == 36
    assert review(blink, "scene").status("flicker") == FAIL
    assert review(blink, "scene", mask=fm).status("flicker") == PASS


def test_bad_kind(pal):
    with pytest.raises(ValueError):
        review(clean_scene(pal), "poster")


def test_review_sheet(tmp_path, pal):
    c = clean_scene(pal)
    other = clean_scene(pal)
    src = Image.new("RGB", (300, 400), (120, 160, 200))
    p = review_sheet(c, tmp_path / "s.png", compare=other, compare_label="naive", source=src)
    im = Image.open(p)
    assert im.width > c.w * 8 * 2 and im.height > c.h * 8
    p2 = review_sheet(sprite(pal), tmp_path / "sprite.png", report=review(sprite(pal), "sprite"))
    assert p2.exists()


# ---------------------------------------------------------------- cinematic
def _night(lamps=1):
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    c = Canvas(320, 180, p, fill="amb_2")
    c.rect(0, 0, 320, 60, "amb_1")
    c.rect(0, 120, 320, 60, "amb_4")                    # snow, blue
    c.rect(0, 160, 320, 20, "amb_0")
    for i in range(lamps):
        x = 200 - 120 * i
        c.rect(x - 4, 44, 12, 12, "acc_0")             # 144 px = 0.25% of the frame
        c.rect(x - 2, 46, 8, 8, "acc_1")
        c.rect(x, 48, 4, 4, "acc_2")
        c.rect(x - 6, 118, 16, 3, "key_3")
    return c


def test_cinematic_night_passes_style_targets():
    from studio.review import cinematic_stats
    c = _night()
    rep = review(c, "cinematic", focal=(190, 44, 24, 24))
    st = rep.stats
    assert st["mood"] == "night" and st["mood_auto"] == "night"
    for name in ("dark_share", "highlight_share", "dominant_hue", "accent_share",
                 "accent_contrast", "accent_hue", "light_sources", "focal_contrast", "focal_light"):
        assert rep.status(name) == "pass", rep[name].line()
    assert st["lights"] == 1 and 0.002 <= st["accent_area"] <= 0.01
    assert cinematic_stats(c)["dominant"] >= 0.8
    assert "stats:" in rep.summary()


def test_cinematic_flags_grey_bright_frame_and_many_lights():
    from studio.palette import load_palette
    c = _night(lamps=2)
    assert review(c, "cinematic")["light_sources"].value == 2
    assert review(c, "cinematic").status("light_sources") == "warn"
    p = load_palette("mood-pastel-day")
    d = Canvas(320, 180, p, fill="amb_6")
    rep = review(d, "cinematic")
    assert rep.stats["mood"] == "day"
    assert rep.status("dark_share") == "warn"              # no dark anchor
    rn = review(d, "cinematic", mood="night")
    assert rn.status("dark_share") == "fail" and not rn.ok


def test_cinematic_motion_and_pulse():
    from studio.fx import CycleSpec, add_cycle_slots, paint_phase, render_cycled
    c = _night()
    p2, slots = add_cycle_slots(c.palette, {"w": ["amb_4", "amb_5", "amb_6", "amb_5"]})
    c2 = Canvas(c.w, c.h, p2)
    c2.data = c.data.copy()
    paint_phase(c2, slots["w"], (0, 130, 320, 10), axis="water")
    fr = render_cycled(c2, [CycleSpec.slots(slots["w"], 8)], 2, 12)
    rep = review(fr, "cinematic")
    assert 0 < rep.stats["motion"] <= 0.06 and rep.status("motion") == "pass"
    assert rep.status("loop_seam") == "pass"


# ------------------------------------------------- cinematic: scene-level checks
def _textured(pal_name="mood-night-blue-snow"):
    """Night frame with a noisy ground so stripes/rings stand out; one lamp."""
    from studio.palette import load_palette
    p = load_palette(pal_name)
    c = Canvas(320, 180, p, fill="amb_2")
    c.noise_fill((0, 0, 320, 180), ["amb_1", "amb_2", "amb_3"], seed=1, density=1.0)
    c.rect(200, 44, 12, 12, "acc_0")
    c.rect(202, 46, 8, 8, "acc_1")
    c.rect(204, 48, 4, 4, "acc_2")
    return c


def test_cinematic_target_rings_fail_and_pass():
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    c = Canvas(320, 180, p, fill="amb_0")
    for r, col in ((80, "amb_2"), (60, "amb_3"), (42, "key_1"), (24, "key_2"), (8, "acc_2")):
        c.circle(160, 90, r, col, fill=True)
    bad = review(c, "cinematic")
    assert bad.status("target_rings") == "warn" and bad["target_rings"].value >= 3
    assert review(_night(), "cinematic").status("target_rings") == "pass"


def test_cinematic_straight_band_fail_and_pass():
    bad = _textured()
    bad.rect(0, 120, 320, 3, "amb_4")                      # ruler stripe through noise
    rep = review(bad, "cinematic")
    assert rep.status("straight_band") == "warn" and rep["straight_band"].value >= 1
    assert review(_textured(), "cinematic").status("straight_band") == "pass"
    assert review(_night(), "cinematic").status("straight_band") == "pass"   # flat fills: no stripe
    m = np.zeros((180, 320), bool)
    m[120:123] = True                                      # same stripe declared as FX
    assert review(bad, "cinematic", mask=m).status("straight_band") == "pass"


def test_cinematic_outshine_pass_and_skip_without_accent():
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    assert review(_night(), "cinematic").status("outshine") == "pass"
    assert review(Canvas(320, 180, p, fill="amb_2"), "cinematic").status("outshine") == "skip"


def test_cinematic_outshine_flags_snow_brighter_than_lamp():
    from studio.palette import Palette
    pal = Palette("t", ["#101828", "#c2410c", "#ffd9a0", "#f4f4f4", "#202838"],
                  ["bg", "amber", "core", "snow", "mid"], {})
    c = Canvas(200, 120, pal, fill="bg")
    c.rect(150, 20, 8, 8, "amber")
    c.rect(152, 22, 4, 4, "core")
    ok = review(c, "cinematic")
    assert ok.status("outshine") == "pass"
    c.rect(20, 70, 60, 30, "snow")                          # snow pane brighter than the lamp
    assert review(c, "cinematic").status("outshine") == "warn"


def test_cinematic_motion_below_2_percent_warns():
    c = _night()
    still = [c.copy() for _ in range(6)]
    assert review(still, "cinematic").status("motion") == "warn"
    moving = [c.copy() for _ in range(6)]
    for i, f in enumerate(moving):
        f.rect(10 + i, 10, 2, 2, "key_3")                   # ~0.01% change per frame
    rep = review(moving, "cinematic")
    assert rep.stats["motion"] < 0.02 and rep.status("motion") == "warn"
    assert "still" in rep["motion"].note


def test_cinematic_text_clutter_fail_and_pass():
    from studio.font import draw_text
    clean = _night()
    draw_text(clean, "hello", 20, 150, "key_3")
    box = [(18, 148, 60, 14)]
    assert review(clean, "cinematic", text=box).status("text_clutter") == "pass"
    busy = _textured()
    busy.noise_fill((18, 148, 60, 14), ["amb_0", "amb_1", "amb_2", "amb_3", "amb_4", "key_1",
                                       "key_2", "key_3"], seed=2, density=1.0)
    rep = review(busy, "cinematic", text=box)
    assert rep.status("text_clutter") == "warn" and rep["text_clutter"].value > 5
    assert review(clean, "cinematic").status("text_clutter") == "skip"


def test_cinematic_orphan_fx_mask_fail_and_pass():
    c = _night()
    c.px(30, 30, "key_3")                                   # an orphan, not rain
    speck = np.zeros((180, 320), bool)
    speck[::7, ::7] = True                                  # sparse particle mask
    assert review(c, "cinematic", mask=speck).status("orphan_fx_mask") == "pass"
    area = np.zeros((180, 320), bool)
    area[10:60, 10:80] = True                               # a block declared "FX" hides it
    rep = review(c, "cinematic", mask=area)
    assert rep.status("orphan_fx_mask") == "warn" and rep["orphan_fx_mask"].value >= 1
    big = np.ones((180, 320), bool)
    assert review(_night(), "cinematic", mask=big).status("orphan_fx_mask") == "warn"
    assert review(c, "cinematic").status("orphan_fx_mask") == "skip"


def test_cinematic_depth_pass_and_fail():
    from studio.palette import load_palette
    p = load_palette("mood-pastel-day")
    flat = Canvas(320, 180, p, fill="amb_2")
    rep = review(flat, "cinematic")
    assert rep.status("depth") == "warn" and "flat" in rep["depth"].note
    # layered: pale back, darker mid, darkest front
    c = Canvas(320, 180, p, fill="amb_6")
    c.rect(0, 72, 320, 63, "amb_3")
    c.rect(0, 135, 320, 45, "amb_0")
    assert review(c, "cinematic").status("depth") == "pass", review(c, "cinematic")["depth"].line()
    # back darker, more chromatic and warmer than mid: no atmospheric haze
    r = Canvas(320, 180, p, fill="amb_3")
    r.rect(0, 72, 320, 63, "amb_6")
    r.rect(0, 135, 320, 45, "amb_0")
    rr = review(r, "cinematic")
    assert rr.status("depth") == "warn" and "darker" in rr["depth"].note


def _load_master(name):
    import numpy as np
    from pathlib import Path
    from PIL import Image
    from studio.palette import Palette, rgb_to_hex
    p = Path(__file__).resolve().parents[1] / "works" / name / "final" / "master.png"
    if not p.exists():
        pytest.skip("work master not present")
    a = np.array(Image.open(p).convert("RGBA"))
    cols, inv = np.unique(a[..., :3].reshape(-1, 3), axis=0, return_inverse=True)
    c = Canvas(a.shape[1], a.shape[0], Palette("t", [rgb_to_hex(x) for x in cols]))
    c.data = inv.reshape(a.shape[:2]).astype(np.uint8)
    return c


def test_depth_back_darker_than_mid_warns_snow_lamp():
    # measured: mean L back/mid/front = 0.14/0.24/0.20 (y bands), spread 0.10 but back is darker
    rep = review(_load_master("2026-11-30-snow-lamp"), "cinematic")
    assert rep.status("depth") == "warn" and "darker" in rep["depth"].note


def test_depth_layers_for_one_point_perspective_neon_alley():
    c = _load_master("2026-11-30-neon-alley")
    assert review(c, "cinematic").status("depth") == "warn"        # y bands misread the alley
    mid = np.zeros((320, 320), bool)
    mid[60:240] = True
    mid[110:200, 125:195] = False                                  # walls, not the fog
    layers = ((125, 110, 70, 90), mid, (0, 240, 320, 80))          # fog (L .37) / walls (.16) / floor
    rep = review(c, "cinematic", layers=layers)
    assert rep.status("depth") == "pass", rep["depth"].line()
    with pytest.raises(ValueError):
        review(c, "cinematic", layers=(layers[0], layers[1]))


# ------------------------- dither-tolerant target_rings / straight_band (v3 eval §3)
def _load_master(work, crop=False):
    """Real master PNG -> Canvas over an ad-hoc palette of its own colours."""
    from pathlib import Path
    from PIL import Image
    from studio.palette import Palette, rgb_to_hex
    f = Path(__file__).resolve().parent / "fixtures" / f"{work}-master.png"
    a = np.array(Image.open(f).convert("RGB"))
    a = a[70:250] if crop else a
    cols, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    c = Canvas(a.shape[1], a.shape[0], Palette("t", [rgb_to_hex(tuple(x)) for x in cols]))
    c.data[:] = inv.reshape(a.shape[:2]).astype(np.uint8)
    return c


def _dithered_rings():
    """Bullseye whose every ring edge is a checker of the two neighbours."""
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    names = ["amb_0", "amb_2", "amb_3", "key_1", "key_2", "acc_1", "acc_2"]
    c = Canvas(320, 180, p, fill="amb_0")
    yy, xx = np.mgrid[0:180, 0:320]
    r = np.hypot(xx - 160, yy - 90)
    chk = (xx + yy) % 2 == 0
    for i, rad in enumerate((70, 58, 46, 34, 22, 12)):
        col, nxt = c._c(names[i + 1]), c._c(names[min(i + 2, 6)])
        c.data[r < rad] = col
        c.data[(r < rad) & (r >= rad - 3) & chk] = c._c(names[i])   # dithered outer rim
    return c


@pytest.mark.parametrize("work", ["2026-11-30-cloud-sea", "2026-11-30-snow-lamp",
                                  "2026-11-30-neon-alley", "2026-12-01-test-pier-lantern"])
def test_real_masters_warn_target_rings(work):
    c = _load_master(work)
    assert review(c, "cinematic").status("target_rings") == "warn"


def test_pier_lantern_glow_disc_and_grey_band_found():
    c = _load_master("2026-12-01-test-pier-lantern")
    rep = review(c, "cinematic")
    assert rep["target_rings"].value >= 5 and "(205, 118)" in rep["target_rings"].note
    assert rep.status("straight_band") == "warn"
    from studio.review import _straight_bands
    from studio.review import _L_image
    bands = _straight_bands(c.data, np.zeros(c.data.shape, bool), _L_image(c))
    assert any(a == "row" and 183 <= s <= 190 for a, s, t in bands)


def test_dithered_rings_still_warn_and_clean_images_pass():
    assert review(_dithered_rings(), "cinematic").status("target_rings") == "warn"
    assert review(_night(), "cinematic").status("target_rings") == "pass"
    assert review(_textured(), "cinematic").status("target_rings") == "pass"
    assert review(_textured(), "cinematic").status("straight_band") == "pass"


def test_dithered_sheen_band_warns_and_gradient_does_not():
    from studio.palette import load_palette
    p = load_palette("mood-night-blue-snow")
    c = _textured()
    yy, xx = np.mgrid[0:180, 0:320]
    c.data[110:122] = c._c("key_2")                         # 12-row stripe ...
    chk = (xx + yy) % 2 == 0
    c.data[(yy >= 110) & (yy < 122) & chk & (xx % 5 == 0)] = c._c("amb_2")   # ... with dither holes
    assert review(c, "cinematic").status("straight_band") == "warn"
    g = Canvas(320, 180, p, fill="amb_0")                   # monotone dithered gradient: no stripe
    for i, n in enumerate(("amb_0", "amb_1", "amb_2", "amb_3")):
        g.data[i * 45:(i + 1) * 45] = g._c(n)
        lo = max(0, (i + 1) * 45 - 2)
        blk = g.data[lo:lo + 4]
        blk[(xx[:len(blk)] + yy[lo:lo + len(blk)]) % 2 == 0] = g._c(n)
    assert review(g, "cinematic").status("straight_band") == "pass"


def test_review_accepts_png_path_upscaled(pal, tmp_path):
    from studio.review import load_review_input
    c = clean_scene(pal)
    p = tmp_path / "a.png"
    Image.fromarray(c.to_rgba()).resize((c.w * 4, c.h * 4), Image.NEAREST).save(p)
    c2 = load_review_input(p)
    assert (c2.w, c2.h) == (c.w, c.h)
    assert (c2.palette.rgb[c2.data] == c.palette.rgb[c.data]).all()
    assert review(str(p)).size == (c.w, c.h)
    assert review(p, scale=4).size == (c.w, c.h)


def test_review_accepts_mp4_path(pal, tmp_path):
    import shutil
    if shutil.which("ffmpeg") is None:
        pytest.skip("no ffmpeg")
    from studio.export import save_mp4
    frames = [clean_scene(pal, 64, 48) for _ in range(4)]
    for i, f in enumerate(frames):
        f.px(i, 0, "red")
    p = tmp_path / "a.mp4"
    save_mp4(frames, p, scale=6, repeat=1)
    rep = review(str(p))
    assert rep.size == (64, 48) and rep.frames >= 4


def test_mp4_duplicate_frames_do_not_dilute_motion(pal, tmp_path):
    import shutil
    if shutil.which("ffmpeg") is None:
        pytest.skip("no ffmpeg")
    from studio.export import save_mp4
    from studio.review import cinematic_stats, load_review_input
    frames = [clean_scene(pal, 64, 48) for _ in range(6)]
    for i, f in enumerate(frames):
        for dx in range(5):
            f.px(4 + i * 3 + dx, 10, "red")
    m = {}
    for vfps in (12, 24):
        p = tmp_path / f"v{vfps}.mp4"
        save_mp4(frames, p, fps=12, video_fps=vfps, scale=6, repeat=1)
        fr = load_review_input(p, palette=pal)
        m[vfps] = cinematic_stats(fr)["motion"]
        assert len(fr) == 6
    assert m[12] > 0 and m[12] == m[24]


def test_review_path_errors(tmp_path):
    with pytest.raises(FileNotFoundError):
        review(tmp_path / "missing.png")
