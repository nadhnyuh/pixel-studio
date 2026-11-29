import json

import numpy as np
import pytest

from studio.palette import (PALETTE_DIR, Palette, hex_to_rgb, list_palettes,
                            load_palette, oklab_to_srgb, ramp, srgb_to_oklab)


def test_shipped_palettes_have_licence_and_source():
    names = list_palettes()
    assert "house" in names and len(names) >= 4
    for n in names:
        d = json.loads((PALETTE_DIR / f"{n}.json").read_text())
        assert d["license"] and d["source"]
        p = load_palette(n)
        assert 1 <= len(p) <= 255
        assert len(set(p.colors)) == len(p), f"duplicate colours in {n}"


def test_house_palette_names():
    p = load_palette("house")
    assert 20 <= len(p) <= 32
    assert p["grass_2"] == p.names.index("grass_2")
    assert p[p.colors[3]] == 3          # exact hex lookup
    assert p[5] == 5


def test_oklab_roundtrip_and_reference_values():
    rgb = np.array([[255, 255, 255], [0, 0, 0], [255, 0, 0], [12, 200, 99]])
    back = oklab_to_srgb(srgb_to_oklab(rgb))
    assert np.allclose(back, rgb, atol=0.01)
    white, red = srgb_to_oklab(rgb[[0, 2]])
    assert white == pytest.approx([1.0, 0.0, 0.0], abs=1e-4)
    assert red == pytest.approx([0.62796, 0.22486, 0.12585], abs=1e-4)  # Ottosson


def test_nearest_exact_and_vectorised():
    p = load_palette("house")
    # every palette colour maps to itself
    assert list(p.nearest(p.rgb)) == list(range(len(p)))
    img = np.broadcast_to(p.rgb[None, :, :], (7, len(p), 3))
    assert p.nearest(img).shape == (7, len(p))


def test_nearest_brute_force_agrees():
    p = load_palette("paleto-fantasy-rpg")
    rng = np.random.default_rng(1)
    q = rng.integers(0, 256, size=(500, 3))
    lab_q, lab_p = srgb_to_oklab(q), p.lab
    brute = [int(np.argmin(((lp - lab_p) ** 2).sum(1))) for lp in lab_q]
    assert list(p.nearest(q)) == brute


def test_nearest_perceptual_and_alpha():
    p = Palette("t", ["#000000", "#ffffff", "#ff0000"])
    assert int(p.nearest((250, 10, 10))) == 2
    assert int(p.nearest((40, 40, 40))) == 0
    rgba = np.array([[255, 255, 255, 255], [255, 255, 255, 0]])
    assert list(p.nearest(rgba)) == [1, 255]


def test_ramp_hue_shift():
    r = ramp("#4e8a45", 5, hue_shift=20)
    assert len(r) == 5 and r[2] == "#4e8a45"
    L = srgb_to_oklab(np.array([hex_to_rgb(c) for c in r]))[:, 0]
    assert np.all(np.diff(L) > 0.04), "ramp must go dark -> light"
    hue = np.degrees(np.arctan2(*srgb_to_oklab(np.array([hex_to_rgb(c) for c in r]))[:, [2, 1]].T)) % 360
    # green (~140 deg): shadows move toward blue (higher hue), lights toward yellow (lower)
    assert hue[0] > hue[2] > hue[4]
    assert ramp("#4e8a45", 5, hue_shift=0) != r
    assert ramp("#c4493b", 6) == ramp("#c4493b", 6)  # deterministic


def test_shade():
    p = load_palette("house")
    g = p["grass_2"]
    d = p.shade(g, -0.15)
    assert p.lightness(d) < p.lightness(g)
    assert p.shade(p.darkest(), -0.15) == p.darkest()
