import json
import subprocess
import wave

import numpy as np
import pytest

from studio import export
from studio.canvas import Canvas
from studio.sequence import (FONTS, Scene, Sequence, TextStyle, beat_grid, beats_from_audio,
                             frame_at, letterbox_vertical, plan, render, text_layer)


def solid(rgb, w=320, h=180):
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = rgb
    return a


def checker(w=320, h=180):
    a = np.zeros((h, w, 3), np.uint8)
    yy, xx = np.mgrid[:h, :w]
    a[(xx + yy) % 2 == 0] = (40, 60, 90)
    a[(xx + yy) % 2 == 1] = (20, 30, 45)
    return a


def seq2(**kw):
    return Sequence([Scene([solid((30, 40, 70))], 2.0, "if only"),
                     Scene([solid((70, 40, 30))], 2.0, "you knew")], **kw)


def white_px(img, thr=235):
    return np.argwhere((img > thr).all(axis=2))


def test_scene_validation():
    with pytest.raises(ValueError):
        Scene([solid(0)], 0)
    with pytest.raises(ValueError):
        Scene([], 2)
    s = Scene(frame_fn=lambda t: solid(int(t * 12)), seconds=1, text_style={"size": 50})
    assert s.style.size == 50 and s.art(3, 12)[0, 0, 0] == 3
    with pytest.raises(ValueError):
        Sequence([s], transitions="wipe")
    with pytest.raises(ValueError):
        Sequence([s], fps=12, video_fps=30)


def test_timeline_nominal():
    seq = seq2(end_card="fin.", end_seconds=1.5)
    shots = plan(seq)
    assert [(s.start, s.end) for s in shots] == [(0, 2), (2, 4), (4, 5.5)]
    assert shots[0].text_in == pytest.approx(round(0.35 * 24) / 24)
    assert all(s.text_out <= s.end for s in shots)
    assert seq.transitions == ["cut", "fade-black"]


def test_beats_snap_cuts_and_text():
    seq = seq2()
    beats = beat_grid(100, 0.13, 10)  # 0.6 s apart
    shots = plan(seq, beats)
    for s in shots:
        for t in (s.end, s.text_in):
            assert min(abs(np.array(beats) - t)) <= 1 / 48 + 1e-9  # on a beat (frame-rounded)
        assert s.text_in > s.start
    assert shots[0].end == pytest.approx(round(1.93 * 24) / 24)
    # no beat anywhere near: nominal timing kept
    assert [s.end for s in plan(seq, [30.0])] == [2.0, 4.0]


def test_frame_is_integer_upscale_and_text_timing():
    art = checker()
    seq = Sequence([Scene([art], 3.0, "if only")])
    early = frame_at(seq, 0.0)
    assert early.shape == (1080, 1920, 3)
    assert np.array_equal(early[::6, ::6], art)          # x6 nearest, no text yet
    mid = frame_at(seq, 1.5)
    pts = white_px(mid)
    assert len(pts) > 500                                # text is drawn, white
    cy, cx = pts.mean(axis=0)
    assert abs(cx - 960) < 60 and abs(cy - 540) < 80     # centred
    assert np.array_equal(mid[:200], early[:200])        # art untouched away from text
    # fading in: partial alpha between entrance and full
    tin = plan(seq)[0].text_in
    assert white_px(frame_at(seq, tin + 0.1)).shape[0] < len(pts)


def test_vertical_letterbox_and_safe_zone():
    seq = Sequence([Scene([solid((30, 40, 70))], 3.0, "remember the summer")])
    v = frame_at(seq, 1.5, vertical=True, vertical_mode="letterbox")
    assert v.shape == (1920, 1080, 3)
    assert (v[:600] == 0).all() and (v[-600:] == 0).all()   # letterbox bars
    pts = white_px(v)
    x0, y0, x1, y1 = export.SAFE_BOX
    assert len(pts) > 300
    assert pts[:, 1].min() >= x0 and pts[:, 1].max() < x1
    assert pts[:, 0].min() >= y0 and pts[:, 0].max() < y1
    img, rect = letterbox_vertical(solid(9))
    assert rect == (60, 690, 960, 540)


def test_vertical_text_shrinks_to_safe_box():
    long = "the summer we never got back"
    seq = Sequence([Scene([solid((20, 20, 20))], 3.0, long, {"size": 140})])
    pts = white_px(frame_at(seq, 1.5, vertical=True, vertical_mode="letterbox"))
    x0, _, x1, _ = export.SAFE_BOX
    assert pts[:, 1].min() >= x0 and pts[:, 1].max() < x1


def test_custom_vertical_callable():
    called = []

    def fn(frame):
        called.append(frame.shape)
        return np.full((1920, 1080, 3), 50, np.uint8), (0, 0, 1080, 1920)
    seq = Sequence([Scene([solid(1)], 1.0)])
    v = frame_at(seq, 0.1, vertical=True, vertical_mode=fn)
    assert called and v[0, 0, 0] == 50


def test_transitions_darken_around_cut():
    seq = seq2(transitions="fade-black")
    near_cut = frame_at(seq, 2.0 - 1 / 24)
    assert near_cut.mean() < 3
    assert frame_at(seq, 1.0)[:100].mean() > 30
    dip = seq2(transitions="dip")
    assert frame_at(dip, 2.0)[:100].mean() < 10           # first frame after the cut
    assert frame_at(dip, 2.25)[:100].mean() > 30          # back up after 3 frames
    cut = seq2()
    assert frame_at(cut, 2.0)[:100].mean() > 30


def test_glitch_deterministic_and_visible():
    st = {"glitch": True, "seed": 4}
    a = Sequence([Scene([solid((30, 40, 70))], 3.0, "you knew", st)])
    b = Sequence([Scene([solid((30, 40, 70))], 3.0, "you knew")])
    tin = plan(a)[0].text_in
    fa, fb = frame_at(a, tin), frame_at(b, tin)
    assert not np.array_equal(fa, fb)
    assert np.array_equal(fa, frame_at(a, tin))
    # colour fringe (RGB split): some text pixels are not grey
    d = fa.astype(int)
    assert (np.abs(d[..., 0] - d[..., 2]) > 60).any()
    # after the glitch frames both are the same again
    assert np.array_equal(frame_at(a, tin + 0.5), frame_at(b, tin + 0.5))


def test_font_vendored_and_vietnamese():
    for p in FONTS.values():
        assert p.exists()
    assert (p.parent / "OFL.txt").read_text().find("SIL OPEN FONT LICENSE") >= 0
    st = TextStyle()
    a = text_layer("nhớ", st, 80, 1600).mask
    b = text_layer("nho", st, 80, 1600).mask
    assert a.shape == b.shape and not np.array_equal(a, b)
    tofu = text_layer("", st, 80, 1600).mask
    assert not np.array_equal(a, tofu)


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _click_track(path, bpm=120, seconds=8.0, sr=22050, offset=0.25):
    n = int(seconds * sr)
    rng = np.random.default_rng(0)
    x = rng.normal(0, 0.01, n)
    step = 60 / bpm
    t = offset
    clicks = []
    while t < seconds - 0.05:
        i = int(t * sr)
        k = np.arange(int(0.03 * sr))
        x[i:i + len(k)] += 0.8 * np.exp(-k / (0.004 * sr)) * np.sin(2 * np.pi * 1500 * k / sr)
        clicks.append(t)
        t += step
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return clicks


def test_beats_from_audio_click_track(tmp_path):
    wav = tmp_path / "clicks.wav"
    clicks = _click_track(wav)
    beats = beats_from_audio(wav)
    assert len(beats) >= len(clicks) - 2
    assert np.median(np.diff(beats)) == pytest.approx(0.5, abs=0.02)
    err = [min(abs(np.array(clicks) - b)) for b in beats]
    assert np.median(err) < 0.03


def test_render_mp4s(tmp_path, pal):
    seq = Sequence([Scene([solid((30, 40, 70))], 1.0, "if only"),
                    Scene(lambda t: Canvas(320, 180, pal, fill="sky_2"), 1.0)],
                   transitions="dip", end_card="fin.", end_seconds=0.5)
    wav = tmp_path / "orig.wav"
    _click_track(wav, seconds=1.0)
    res = render(seq, tmp_path / "a.mp4", tmp_path / "b.mp4", preset="ultrafast")
    assert res["duration"] == pytest.approx(2.5)
    pa, pb = _probe(res["16x9"]), _probe(res["9x16"])
    va = pa["streams"][0]
    assert (va["width"], va["height"], va["r_frame_rate"]) == (1920, 1080, "24/1")
    assert (pb["streams"][0]["width"], pb["streams"][0]["height"]) == (1080, 1920)
    assert float(pa["format"]["duration"]) == pytest.approx(2.5, abs=0.05)
    assert all(s["codec_type"] == "video" for s in pa["streams"])   # silent by default
    res2 = render(seq, tmp_path / "c.mp4", audio=wav, preset="ultrafast")
    p = _probe(res2["16x9"])
    assert {s["codec_type"] for s in p["streams"]} == {"video", "audio"}
    assert float(p["format"]["duration"]) == pytest.approx(2.5, abs=0.08)   # audio padded


# --- lyric-edit preset (docs/research/reference-study.md §1, §7, §8) -------

def dark_scene(text=None, **kw):
    return Scene([solid((14, 16, 30))], text=text, **kw)


def test_lyric_edit_preset_defaults():
    seq = Sequence([dark_scene("if only"), dark_scene(), dark_scene("you knew")],
                   preset="lyric-edit")
    shots = plan(seq)
    assert [s.seconds for s in shots] == [2.0, 2.0, 2.0]            # ~1 bar each
    assert seq.transitions == ["cut", "cut"]
    assert shots[0].fade_before > 0 and shots[-1].fade_after > 0    # fade only at ends
    assert shots[0].fade_after == 0 and shots[1].fade_before == 0
    assert shots[1].text_in is None                                 # text=None is fine
    st = shots[0].scene.style
    assert st.underline and st.glitch and st.fade_in <= 0.2 and 0.5 <= st.fade_out <= 0.6
    # explicit args still win; dict overrides sit on top of the preset style
    s2 = Sequence([dark_scene("x", text_style={"case": "upper"})], preset="lyric-edit",
                  transitions="dip")
    assert s2.scenes[0].style.case == "upper" and s2.scenes[0].style.underline
    with pytest.raises(ValueError):
        Sequence([dark_scene()], preset="nope")


def test_lyric_edit_text_metrics():
    seq = Sequence([dark_scene("REMEMBER")], preset="lyric-edit", fade_in_start=0)
    img = frame_at(seq, 1.0)
    pts = white_px(img, 200)
    rows = np.unique(pts[:, 0])
    # underline: a thin full-width-of-text rule, the widest white row run
    widths = {r: np.ptp(pts[pts[:, 0] == r][:, 1]) for r in rows}
    ul = max(widths, key=widths.get)
    assert abs(ul / 1080 - 0.535) < 0.012
    letters = pts[pts[:, 0] < ul - 4]
    cap = np.ptp(letters[:, 0]) + 1
    assert 50 <= cap <= 58                                           # 0.05 H
    assert abs(letters[:, 0].mean() / 1080 - 0.495) < 0.015          # centred
    assert widths[ul] > np.ptp(letters[:, 1]) + 60                   # extends past the text
    v = frame_at(seq, 1.0, vertical=True)
    vp = white_px(v, 200)
    x0, y0, x1, y1 = export.SAFE_BOX
    assert vp[:, 1].min() >= x0 and vp[:, 1].max() < x1
    assert 0.40 < vp[:, 0].mean() / 1920 < 0.47


def test_glitch_out_breaks_text_into_slices():
    a = Sequence([dark_scene("you knew")], preset="lyric-edit")
    b = Sequence([dark_scene("you knew", text_style={"glitch_out": False})], preset="lyric-edit")
    t = plan(a)[0].text_out - 0.2
    assert not np.array_equal(frame_at(a, t), frame_at(b, t))
    assert np.array_equal(frame_at(a, t), frame_at(a, t))


def test_lyrics_run_across_cuts():
    seq = Sequence([dark_scene(), dark_scene()], preset="lyric-edit",
                   lyrics=[(1.0, 3.5, "across the cut")])
    assert len(white_px(frame_at(seq, 0.5), 200)) == 0
    assert len(white_px(frame_at(seq, 1.95), 200)) > 300
    assert len(white_px(frame_at(seq, 2.1), 200)) > 300          # still there after the cut
    assert len(white_px(frame_at(seq, 3.6), 200)) == 0
    with pytest.raises(ValueError):
        Sequence([dark_scene()], lyrics=[(2, 1, "bad")])


def square_master():
    a = np.zeros((320, 320, 3), np.uint8)
    a[:, :, 0] = np.arange(320)[None, :] % 256       # x in red
    a[:, :, 1] = np.arange(320)[:, None] % 256       # y in green
    return a


def test_square_master_crops(monkeypatch):
    monkeypatch.delattr(export, "crop_master", raising=False)
    seq = Sequence([Scene([square_master()], 1.0)])
    h = frame_at(seq, 0.0)
    v = frame_at(seq, 0.0, vertical=True)
    assert np.array_equal(h[::6, ::6], square_master()[70:250])            # rows 70-250 x6
    assert np.array_equal(v[::6, ::6], square_master()[:, 70:250])         # cols 70-250 x6


def test_square_master_uses_export_crop_master(monkeypatch, pal):
    calls = []

    def fake(canvas, aspect):
        calls.append(aspect)
        w, h = (320, 180) if aspect == "16x9" else (180, 320)
        return Canvas(w, h, pal, fill="red")
    monkeypatch.setattr(export, "crop_master", fake, raising=False)
    seq = Sequence([Scene([Canvas(320, 320, pal, fill="ink")], 1.0)])
    frame_at(seq, 0.0)
    frame_at(seq, 0.0, vertical=True)
    assert calls == ["16x9", "9x16"]
