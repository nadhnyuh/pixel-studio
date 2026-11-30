"""Lyric-edit sequences: cinematic pixel scenes cut to music, with a few
words of elegant serif text, exported as 16:9 and 9:16 MP4.

    from studio.sequence import Scene, Sequence, render, beats_from_audio
    seq = Sequence([Scene(frames_a, text="if only"), Scene(fn_b), ...],   # 8-11 scenes
                   preset="lyric-edit", end_card="fin.")
    render(seq, "out/edit_16x9.mp4", "out/edit_9x16.mp4",
           beat_times=beats_from_audio("my_original_track.wav"))

* ``preset='lyric-edit'`` applies the measured reference targets
  (docs/research/reference-study.md §1, §7): ~2 s scenes (about one bar),
  hard cuts, fade from black on the first scene and to black on the last,
  white serif text with cap height 0.05 H (54 px at 1080p) centred at
  y 0.495 H, a thin underline, very light shadow, fast 0.15 s entrance with
  a slight glitch, 0.55 s exit that breaks into horizontal slices.
  Scenes without text are fine (``text=None``). Lyrics can also run on their
  own clock across cuts: ``Sequence(lyrics=[(t_in, t_out, "words"), ...])``.
* Art stays pixel art: each 1x frame is enlarged by the largest integer
  factor with nearest neighbour. **Square masters** (e.g. 320x320, the
  "square world" of reference-study §8) are cropped to a centred 16:9 band
  (rows 70-250 -> 320x180 x6 = 1920x1080) and a centred 9:16 column (cols
  70-250 -> 180x320 x6 = 1080x1920), through ``export.crop_master(canvas,
  aspect)`` when it exists, else a local centred crop. Other 16:9 masters go
  to 9:16 via ``export.derive_vertical`` (``vertical='auto'``) or a
  letterbox fallback. Vertical text stays inside ``export.SAFE_BOX``.
* Text is NOT the pixel font: it is drawn at full output resolution with
  Cormorant Garamond (SIL OFL 1.1, Cormorant Project Authors; vendored from
  github.com/google/fonts in ``studio/fonts/`` with ``OFL.txt``; covers
  Vietnamese).
* ``beat_times`` (seconds) snap scene cuts and scene-text entrances to the
  music. We never embed copyrighted songs: output is silent by default (the
  user adds the TikTok sound in-app); ``audio=`` muxes an original track.

Everything is deterministic (glitch offsets are seeded).
"""
from __future__ import annotations

import inspect
import os
import subprocess
import tempfile
import unicodedata
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import export
from .canvas import Canvas

FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONTS = {"serif": FONT_DIR / "CormorantGaramond-VF.ttf",
         "serif-italic": FONT_DIR / "CormorantGaramond-Italic-VF.ttf"}
W169, H169 = 1920, 1080
W916, H916 = export.OUT_W, export.OUT_H
#: transition -> seconds of darkening on EACH side of the cut
TRANSITIONS = {"cut": 0.0, "fade-black": 0.5, "dip": 0.125}
POSITIONS = {"center": 0.5, "upper": 0.25, "lower": 0.76}


@dataclass(frozen=True)
class TextStyle:
    """How words look and move. Sizes are px on the output frame.

    Attributes:
        font: ``'serif'``, ``'serif-italic'`` or a path to a TTF/OTF.
        weight: variable-font weight (Cormorant: 300-700).
        size: font size on the 1920x1080 frame; ``size_vertical`` on the
            1080x1920 frame (default ``0.86*size``).
        cap_height, cap_height_vertical: if set, override the sizes so the
            capitals are exactly this tall (px).
        case: ``None`` (as written), ``'upper'`` or ``'lower'``.
        tracking: extra letter spacing in em.
        position: ``'center'``, ``'upper'``, ``'lower'`` or a y fraction of
            the art (16:9); ``vertical_y``: y fraction of the 9:16 frame
            (default: same place on the art), always clamped to ``SAFE_BOX``.
        delay: scene-text entrance after the cut when no beat is close (s).
        fade_in, fade_out: fade lengths (s); text is gone ``tail`` s before the cut.
        shadow: shadow opacity (0 = none); ``shadow_blur``/``shadow_offset`` in em.
        underline: thin rule under the last line, ``underline_weight`` thick,
            ``underline_gap`` below the baseline, ``underline_extend`` past
            each end (all in em).
        rise: px (on 1080p) the text drifts up while fading in.
        glitch: slice glitch + RGB split + flicker for ``glitch_frames``
            video frames on entrance; ``glitch_out``: slices drift apart
            while fading out.
    """
    font: str = "serif"
    weight: int = 500
    size: int = 80
    size_vertical: int | None = None
    cap_height: float | None = None
    cap_height_vertical: float | None = None
    case: str | None = None
    color: tuple = (255, 255, 255)
    tracking: float = 0.03
    line_spacing: float = 1.08
    position: str | float = "center"
    vertical_y: float | None = None
    delay: float = 0.35
    fade_in: float = 0.6
    fade_out: float = 0.45
    tail: float = 0.12
    shadow: float = 0.6
    shadow_blur: float = 0.12
    shadow_offset: float = 0.035
    underline: bool = False
    underline_weight: float = 0.035
    underline_gap: float = 0.19
    underline_extend: float = 0.65
    rise: float = 6.0
    glitch: bool = False
    glitch_frames: int = 3
    glitch_out: bool = False
    glitch_px: float = 0.10
    seed: int = 0


DEFAULT_STYLE = TextStyle()
END_CARD_STYLE = TextStyle(font="serif-italic", weight=400, size=60, tracking=0.06,
                           delay=0.25, fade_in=0.8, fade_out=0.0, tail=0.0, rise=0.0)
#: reference-study §7: cap 0.05 H, centre y 0.495 H, underline at ~0.535 H,
#: in 0.1-0.2 s with a light glitch, out 0.5-0.6 s breaking into slices.
LYRIC_EDIT_STYLE = TextStyle(weight=500, cap_height=54, cap_height_vertical=58,
                             tracking=0.06, position=0.495, vertical_y=0.435,
                             delay=0.3, fade_in=0.15, fade_out=0.55, tail=0.15,
                             shadow=0.35, shadow_blur=0.08, underline=True, rise=0.0,
                             glitch=True, glitch_frames=2, glitch_out=True, glitch_px=0.08)
PRESETS = {
    "lyric-edit": dict(text_style=LYRIC_EDIT_STYLE, transitions="cut", scene_seconds=2.0,
                       fade_in_start=0.4, fade_out_end=0.5),
}


def _resolve_style(arg, base: TextStyle) -> TextStyle:
    if isinstance(arg, TextStyle):
        return arg
    if isinstance(arg, dict):
        return replace(base, **arg)
    return base


class Scene:
    """One shot: art frames + duration + optional words.

    Args:
        source: ``frame_fn(t) -> Canvas`` (t in seconds from the scene start),
            a list of frames (Canvas, (h, w, 3|4) uint8 arrays or PIL images;
            played cyclically, e.g. a :func:`studio.animate.render_loop`), or
            ``None`` for solid black (end cards). 16:9 or square masters.
        seconds: nominal length (default: the preset's, else 4); beat
            snapping may move the cut slightly.
        text: a few words or ``None``; ``\\n`` breaks lines.
        text_style: a :class:`TextStyle`, or a dict of overrides on top of the
            sequence's style (preset).
    """

    def __init__(self, source=None, seconds: float | None = None, text: str | None = None,
                 text_style: TextStyle | dict | None = None, *, frame_fn=None, frames=None):
        if frame_fn is not None:
            source = frame_fn
        if frames is not None:
            source = frames
        if source is not None and not callable(source):
            source = list(source)
            if not source:
                raise ValueError("frames is empty")
        if seconds is not None and seconds <= 0:
            raise ValueError("seconds must be > 0")
        self.source = source
        self._seconds = None if seconds is None else float(seconds)
        self.seconds = self._seconds or 4.0
        self.text = unicodedata.normalize("NFC", text) if text else None
        self._style_arg = text_style
        self.style = _resolve_style(text_style, DEFAULT_STYLE)
        self._cache: dict = {}

    def art(self, i: int, fps: int):
        """Frame ``i`` (at ``fps``) as the original object (Canvas/array/None)."""
        if self.source is None:
            return None
        if callable(self.source):
            if i not in self._cache:
                if len(self._cache) > 256:
                    self._cache.clear()
                self._cache[i] = self.source(i / fps)
            return self._cache[i]
        return self.source[i % len(self.source)]

    def __repr__(self):
        return f"Scene({self.seconds}s, text={self.text!r})"


class Sequence:
    """Scenes in order, plus transitions, lyrics and an optional end card.

    Args:
        preset: ``None`` or ``'lyric-edit'`` (see module doc); explicit
            arguments below win over the preset.
        transitions: ``'cut'``, ``'fade-black'`` or ``'dip'`` (a quick 3+3
            frame dip to black); one name for every boundary or a list per
            boundary. Going into the end card is ``'fade-black'`` unless a
            full list says otherwise.
        text_style: base style for every scene and the lyrics (scene dicts
            override it).
        fade_in_start, fade_out_end: fade from black at the very start / to
            black at the end of the last scene (s).
        lyrics: ``[(t_in, t_out, text), ...]`` in seconds of the video,
            independent of cuts (``t_out`` = end of the fade-out).
        end_card: a :class:`Scene`, or a string shown in italic on black for
            ``end_seconds``.
    """

    def __init__(self, scenes, fps: int = 12, video_fps: int = 24, transitions=None,
                 end_card=None, end_seconds: float = 2.5, *, preset: str | None = None,
                 text_style: TextStyle | dict | None = None, fade_in_start: float | None = None,
                 fade_out_end: float | None = None, lyrics=None):
        scenes = list(scenes)
        if not scenes:
            raise ValueError("a sequence needs at least one scene")
        if video_fps % fps:
            raise ValueError(f"video_fps {video_fps} must be a multiple of fps {fps}")
        if preset is not None and preset not in PRESETS:
            raise ValueError(f"unknown preset {preset!r}; use {sorted(PRESETS)}")
        p = PRESETS.get(preset, {})
        self.preset = preset
        self.text_style = _resolve_style(text_style, p.get("text_style", DEFAULT_STYLE))
        for s in scenes:
            s.style = _resolve_style(s._style_arg, self.text_style)
            s.seconds = s._seconds or p.get("scene_seconds", 4.0)
        transitions = p.get("transitions", "cut") if transitions is None else transitions
        self.fade_in_start = p.get("fade_in_start", 0.0) if fade_in_start is None else fade_in_start
        self.fade_out_end = p.get("fade_out_end", 0.0) if fade_out_end is None else fade_out_end
        if isinstance(end_card, str):
            end_card = Scene(None, end_seconds, end_card, END_CARD_STYLE)
        self.scenes = scenes
        self.end_card = end_card
        self.fps, self.video_fps = fps, video_fps
        self.lyrics = [(float(a), float(b), unicodedata.normalize("NFC", txt))
                       for a, b, txt in (lyrics or []) if txt]
        for a, b, _ in self.lyrics:
            if b <= a:
                raise ValueError(f"lyric ends before it starts: {a}..{b}")
        nb = len(self.all_scenes) - 1
        if isinstance(transitions, str):
            if transitions not in TRANSITIONS:
                raise ValueError(f"unknown transition {transitions!r}; use {sorted(TRANSITIONS)}")
            trans = [transitions] * nb
            if end_card is not None:
                trans[-1] = "fade-black"
        else:
            trans = list(transitions)
            if end_card is not None and len(trans) == nb - 1:
                trans.append("fade-black")
            if len(trans) != nb:
                raise ValueError(f"need {nb} transitions, got {len(trans)}")
        for t in trans:
            if t not in TRANSITIONS:
                raise ValueError(f"unknown transition {t!r}; use {sorted(TRANSITIONS)}")
        self.transitions = trans

    @property
    def all_scenes(self):
        return self.scenes + ([self.end_card] if self.end_card is not None else [])

    def timeline(self, beat_times=None):
        """Shot list with cut and text times (s, on video frames); see :func:`plan`."""
        return plan(self, beat_times)


@dataclass
class Shot:
    scene: Scene
    index: int
    start: float
    end: float
    text_in: float | None
    text_out: float | None
    fade_before: float     # darkening at the start (s)
    fade_after: float      # darkening at the end (s)

    @property
    def seconds(self):
        return self.end - self.start


@dataclass
class Cue:
    """Words on screen from ``t_in`` (fade-in starts) to ``t_out`` (fade-out
    ends); never shown at or after ``hard_end``."""
    text: str
    t_in: float
    t_out: float
    hard_end: float
    style: TextStyle
    key: int


def _nearest_beat(beats, target, lo, hi):
    c = beats[(beats >= lo - 1e-9) & (beats <= hi + 1e-9)]
    if not len(c):
        return None
    return float(c[np.argmin(np.abs(c - target))])


def plan(seq: Sequence, beat_times=None) -> list[Shot]:
    """Work out cut and scene-text times.

    Without beats each scene lasts its nominal ``seconds``. With
    ``beat_times`` every cut moves to the beat nearest ``previous cut +
    seconds`` (never more than 40% of the scene away, never leaving a
    scene shorter than 60% of nominal; the end card keeps its length), and
    each text enters on the first beat 0.1 s .. 45% into its scene, else
    after ``delay``. All times are rounded to video frames.
    """
    vf = seq.video_fps
    q = lambda t: round(t * vf) / vf  # noqa: E731
    beats = None if beat_times is None else np.sort(np.asarray(beat_times, float))
    scenes = seq.all_scenes
    n_main = len(seq.scenes)
    cuts, prev = [], 0.0
    for k, s in enumerate(scenes):
        target = prev + s.seconds
        end = target
        if beats is not None and k < n_main:
            b = _nearest_beat(beats, target, prev + 0.6 * s.seconds, target + 0.4 * s.seconds)
            if b is not None and abs(b - target) <= 0.4 * s.seconds:
                end = b
        end = max(q(end), q(prev) + 1 / vf)
        cuts.append((q(prev), end))
        prev = end
    shots = []
    for k, (s, (a, b)) in enumerate(zip(scenes, cuts)):
        fb = TRANSITIONS[seq.transitions[k - 1]] if k > 0 else seq.fade_in_start
        fa = TRANSITIONS[seq.transitions[k]] if k < len(scenes) - 1 else 0.0
        if k == n_main - 1:
            fa = max(fa, seq.fade_out_end)
        fb, fa = min(fb, (b - a) / 3), min(fa, (b - a) / 3)
        tin = tout = None
        if s.text:
            st = s.style
            tin = a + max(st.delay, fb)
            if beats is not None:
                bt = _nearest_beat(beats, a, a + max(0.1, fb * 0.5), a + 0.45 * (b - a))
                if bt is not None:
                    tin = bt
            tout = b - st.tail - (fa if st.fade_out > 0 else 0.0) * 0.5
            if k == len(scenes) - 1 and st.fade_out == 0:
                tout = b
            tin, tout = q(min(tin, b - 2 / vf)), q(tout)
            tout = max(tout, tin + 2 / vf)
        shots.append(Shot(s, k, a, b, tin, tout, fb, fa))
    return shots


def cues(seq: Sequence, shots: list[Shot]) -> list[Cue]:
    """All text on the timeline: scene texts (ending at their cut) + lyrics."""
    vf = seq.video_fps
    q = lambda t: round(t * vf) / vf  # noqa: E731
    out = [Cue(s.scene.text, s.text_in, s.text_out, s.end, s.scene.style, s.index)
           for s in shots if s.scene.text]
    for i, (a, b, txt) in enumerate(seq.lyrics):
        out.append(Cue(txt, q(a), q(b), q(b) + 1 / vf, seq.text_style, 1000 + i))
    return out


# --------------------------------------------------------------------------
# art -> full-resolution frames
# --------------------------------------------------------------------------

def _rgb(frame, shape_hint=None) -> np.ndarray:
    """1x art as (h, w, 3) uint8; transparency composited over black."""
    if frame is None:
        h, w = shape_hint or (180, 320)
        return np.zeros((h, w, 3), np.uint8)
    if isinstance(frame, Canvas):
        a = frame.to_rgba()
    elif isinstance(frame, Image.Image):
        a = np.asarray(frame.convert("RGBA"))
    else:
        a = np.asarray(frame)
    if a.ndim != 3 or a.shape[2] not in (3, 4):
        raise ValueError(f"frame must be (h, w, 3|4), got {a.shape}")
    if a.shape[2] == 4:
        al = a[..., 3:4].astype(np.uint16)
        return (a[..., :3].astype(np.uint16) * al // 255).astype(np.uint8)
    return a.astype(np.uint8)


def _place(rgb, W, H):
    """Integer nearest-neighbour enlargement, centred on black.
    Returns (frame, art_rect (x, y, w, h))."""
    h, w = rgb.shape[:2]
    s = min(W // w, H // h)
    if s < 1:
        raise ValueError(f"art {w}x{h} is larger than {W}x{H}")
    big = np.repeat(np.repeat(rgb, s, 0), s, 1) if s > 1 else rgb
    out = np.zeros((H, W, 3), np.uint8)
    x, y = (W - w * s) // 2, (H - h * s) // 2
    out[y:y + h * s, x:x + w * s] = big
    return out, (x, y, w * s, h * s)


def _is_square(frame) -> bool:
    if frame is None:
        return False
    if isinstance(frame, Canvas):
        return frame.w == frame.h
    if isinstance(frame, Image.Image):
        return frame.width == frame.height
    a = np.asarray(frame)
    return a.ndim == 3 and a.shape[0] == a.shape[1]


def crop_square(frame, aspect: str) -> np.ndarray:
    """Local fallback for ``export.crop_master``: the centred ``'16x9'`` band
    or ``'9x16'`` column of a square master (320x320 -> rows / cols 70-250)."""
    rgb = _rgb(frame)
    h, w = rgb.shape[:2]
    aspect = aspect.replace(":", "x")
    if aspect == "16x9":
        ch = round(w * 9 / 16)
        y = (h - ch) // 2
        return rgb[y:y + ch]
    if aspect == "9x16":
        cw = round(h * 9 / 16)
        x = (w - cw) // 2
        return rgb[:, x:x + cw]
    raise ValueError("aspect must be '16x9' or '9x16'")


def _crop_master(frame, aspect):
    cm = getattr(export, "crop_master", None)
    if cm is not None and isinstance(frame, Canvas):
        return _rgb(cm(frame, aspect))
    return crop_square(frame, aspect)


def letterbox_vertical(frame):
    """Fallback 9:16 layout: art at the largest integer scale (320x180 -> x3),
    centred on black. Returns ``(rgb 1920x1080x3, art_rect)``."""
    return _place(_rgb(frame), W916, H916)


def _vertical_fn(mode):
    if callable(mode):
        return mode
    if mode == "letterbox":
        return letterbox_vertical
    if mode != "auto":
        raise ValueError("vertical must be 'auto', 'letterbox' or a callable")
    dv = getattr(export, "derive_vertical", None)
    if dv is None:
        return letterbox_vertical
    try:
        wants_rect = "return_rect" in inspect.signature(dv).parameters
    except (TypeError, ValueError):
        wants_rect = False

    def via_export(frame):
        if not isinstance(frame, Canvas):
            return letterbox_vertical(frame)
        out = dv(frame, return_rect=True) if wants_rect else dv(frame)
        rect = None
        if isinstance(out, tuple):
            out, rect = out[0], (out[1] if len(out) > 1 else None)
        rgb = _rgb(out)
        if rgb.shape[:2] != (H916, W916):
            raise ValueError(f"derive_vertical returned {rgb.shape[1]}x{rgb.shape[0]}")
        return rgb, tuple(rect) if rect is not None else (0, 0, W916, H916)
    return via_export


# --------------------------------------------------------------------------
# text
# --------------------------------------------------------------------------

@lru_cache(maxsize=32)
def _font(name: str, size: int, weight: int):
    path = FONTS.get(name, name)
    f = ImageFont.truetype(str(path), size)
    try:
        f.set_variation_by_axes([weight])
    except (OSError, ValueError):
        pass  # static font
    return f


@lru_cache(maxsize=32)
def _cap_ratio(name: str, weight: int) -> float:
    return -_font(name, 200, weight).getbbox("H", anchor="ls")[1] / 200


def _font_size(style: TextStyle, vertical: bool) -> int:
    if vertical:
        cap = style.cap_height_vertical or (style.cap_height and style.cap_height * 1.07)
        if cap:
            return round(cap / _cap_ratio(style.font, style.weight))
        return style.size_vertical or round(style.size * 0.86)
    if style.cap_height:
        return round(style.cap_height / _cap_ratio(style.font, style.weight))
    return style.size


def _line_width(f, line, track):
    return f.getlength(line) + track * max(len(line) - 1, 0)


@dataclass
class _TextLayer:
    x: int
    y: int
    mask: np.ndarray      # float32 0..1 (h, w)
    shadow: np.ndarray    # float32 0..1 (h, w), already offset
    size: int
    ink_w: int            # width of the widest line incl. underline


@lru_cache(maxsize=64)
def text_layer(text: str, style: TextStyle, size: int, max_w: int) -> _TextLayer:
    """Rasterise ``text`` (alpha mask + blurred shadow), shrinking the font
    until every line fits ``max_w``. ``x``/``y`` are the offsets of the
    optical centre (cap-height middle) inside the layer."""
    if style.case == "upper":
        text = text.upper()
    elif style.case == "lower":
        text = text.lower()
    lines = text.split("\n")
    ext = style.underline_extend if style.underline else 0.0
    while True:
        f = _font(style.font, size, style.weight)
        track = style.tracking * size
        widths = [_line_width(f, ln, track) for ln in lines]
        if max(widths) + 2 * ext * size <= max_w or size <= 12:
            break
        size = int(size * 0.94)
    cap_top = f.getbbox("H", anchor="ls")[1]          # negative: above baseline
    lead = round(size * style.line_spacing)
    margin = int(size * (0.6 + ext))
    W = int(max(widths)) + 2 * margin
    base0 = margin + int(-cap_top) + int(size * 0.25)   # room for stacked marks
    H = base0 + lead * (len(lines) - 1) + int(size * 0.35) + margin
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    for li, (ln, lw) in enumerate(zip(lines, widths)):
        x0 = (W - lw) / 2
        by = base0 + li * lead
        for ci, ch in enumerate(ln):
            if ch == " ":
                continue
            cx = x0 + f.getlength(ln[:ci]) + track * ci
            d.text((cx, by), ch, font=f, fill=255, anchor="ls")
    if style.underline:
        lw = widths[-1] - track          # trailing tracking is not ink
        uy = base0 + (len(lines) - 1) * lead + round(style.underline_gap * size)
        th = max(1, round(style.underline_weight * size))
        ux0 = round((W - lw) / 2 - ext * size)
        ux1 = round((W + lw) / 2 + ext * size)
        d.rectangle([ux0, uy, ux1 - 1, uy + th - 1], fill=255)
    mask = np.asarray(img, np.float32) / 255.0
    cy = (base0 + cap_top / 2) + (len(lines) - 1) * lead / 2   # optical centre
    off = max(1, round(style.shadow_offset * size))
    sh_img = img.filter(ImageFilter.GaussianBlur(max(1.0, style.shadow_blur * size)))
    sh = np.asarray(sh_img, np.float32) / 255.0
    sh = np.roll(sh, off, axis=0)
    sh[:off] = 0
    ink_w = int(max(widths) + 2 * ext * size)
    return _TextLayer(W // 2, int(round(cy)), mask, np.clip(sh * 1.6, 0, 1), size, ink_w)


def _smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _text_alpha(cue: Cue, t: float):
    """(alpha, entrance progress, exit progress) at time ``t``."""
    st = cue.style
    tin, tout = cue.t_in, cue.t_out
    if t < tin or (t >= tout + 1e-9 and st.fade_out > 0) or t >= cue.hard_end - 1e-9:
        return 0.0, 0.0, 0.0
    span = tout - tin
    fi = min(st.fade_in, span / 2)
    fo = min(st.fade_out, span / 2)
    p_in = _smooth((t - tin) / fi) if fi > 0 else 1.0
    p_out = _smooth((tout - t) / fo) if fo > 0 else 1.0
    return p_in * p_out, p_in, p_out


def _glitch(arr, rng, amp):
    """Horizontal slice offsets: rows in random bands shift left/right."""
    out = arr.copy()
    h = arr.shape[0]
    y = 0
    while y < h:
        bh = int(rng.integers(max(2, h // 14), max(3, h // 5)))
        if rng.random() < 0.55:
            out[y:y + bh] = np.roll(arr[y:y + bh], int(rng.integers(-amp, amp + 1)), axis=1)
        y += bh
    return out


def _composite(frame, layer: _TextLayer, cx, cy, alpha, color, shadow_op,
               glitch_rng=None, glitch_amp=0, rgb_split=True):
    """Blend the text layer onto ``frame`` (float32 HxWx3, 0..255) in place,
    with its optical centre at (cx, cy); clipped to the frame."""
    if alpha <= 0:
        return
    H, W = frame.shape[:2]
    h, w = layer.mask.shape
    x0, y0 = int(round(cx - layer.x)), int(round(cy - layer.y))
    fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sl = (slice(fy0 - y0, fy1 - y0), slice(fx0 - x0, fx1 - x0))
    region = frame[fy0:fy1, fx0:fx1]
    if glitch_rng is not None:
        base = _glitch(layer.mask, glitch_rng, glitch_amp)
        split = max(1, glitch_amp // 3) if rgb_split else 0
        masks = [np.roll(base, -split, 1), base, np.roll(base, split, 1)]  # R, G, B
        shadow = _glitch(layer.shadow, glitch_rng, glitch_amp)
    else:
        masks = [layer.mask] * 3
        shadow = layer.shadow
    if shadow_op > 0:
        region *= (1 - alpha * shadow_op * shadow[sl])[..., None]
    for c in range(3):
        m = alpha * masks[c][sl]
        region[..., c] = region[..., c] * (1 - m) + color[c] * m


# --------------------------------------------------------------------------
# frames
# --------------------------------------------------------------------------

class _Renderer:
    def __init__(self, seq: Sequence, beat_times=None, vertical="auto"):
        self.seq = seq
        self.shots = plan(seq, beat_times)
        self.cues = cues(seq, self.shots)
        self.duration = self.shots[-1].end
        self.vertical = _vertical_fn(vertical)
        first = next((s.art(0, seq.fps) for s in seq.all_scenes if s.source is not None), None)
        self.shape = _rgb(first).shape[:2] if first is not None else (180, 320)
        if self.shape[0] == self.shape[1]:            # square master: 16:9 band
            self.shape = (round(self.shape[1] * 9 / 16), self.shape[1])
        self.n_frames = int(round(self.duration * seq.video_fps))

    def shot_at(self, t):
        for s in self.shots:
            if s.start - 1e-9 <= t < s.end - 1e-9:
                return s
        return self.shots[-1]

    def _art_frame(self, art, vertical):
        if art is None:
            black = _rgb(None, self.shape)
            return letterbox_vertical(black) if vertical else _place(black, W169, H169)
        if _is_square(art):
            return _place(_crop_master(art, "9x16" if vertical else "16x9"),
                          *((W916, H916) if vertical else (W169, H169)))
        if vertical:
            return self.vertical(art)
        return _place(_rgb(art), W169, H169)

    def frame(self, t: float, vertical: bool = False) -> np.ndarray:
        sh = self.shot_at(t)
        local = t - sh.start
        ai = int(local * self.seq.fps + 1e-6)
        img, rect = self._art_frame(sh.scene.art(ai, self.seq.fps), vertical)
        out = img.astype(np.float32)
        for cue in self.cues:
            if cue.t_in - 1e-9 <= t < cue.hard_end:
                self._draw_cue(out, cue, t, rect, vertical)
        m = self._brightness(sh, t)
        if m < 1:
            out *= m
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    def _draw_cue(self, out, cue: Cue, t, rect, vertical):
        st = cue.style
        vf = self.seq.video_fps
        a, p_in, p_out = _text_alpha(cue, t)
        gk = int(round((t - cue.t_in) * vf))
        glitch_in = st.glitch and 0 <= gk < st.glitch_frames
        if glitch_in:  # flicker on: bright, dim, bright...
            a = max(a, 0.85 if gk % 2 == 0 else 0.35)
        if a <= 0:
            return
        size = _font_size(st, vertical)
        if vertical:
            x0, y0, x1, y1 = export.SAFE_BOX
            max_w = x1 - x0 - 24
        else:
            max_w = int(W169 * 0.84)
        layer = text_layer(cue.text, st, size, max_w)
        frac = float(POSITIONS.get(st.position, st.position))
        cx = rect[0] + rect[2] / 2
        cy = rect[1] + frac * rect[3]
        if vertical:  # keep the ink inside the safe box (TikTok UI)
            if st.vertical_y is not None:
                cy = st.vertical_y * H916
            x0, y0, x1, y1 = export.SAFE_BOX
            half = layer.ink_w / 2
            cx = min(max(W916 / 2, x0 + half), x1 - half)
            up, down = layer.y, layer.mask.shape[0] - layer.y
            m = int(layer.size * 0.6)
            cy = min(max(cy, y0 + up - m), y1 - down + m)
        scale = (H169 if not vertical else W916) / 1080
        cy -= st.rise * scale * (1 - p_in)
        rng, amp, split = None, 0, True
        if glitch_in:
            rng = np.random.default_rng([st.seed, cue.key, gk])
            amp = max(2, int(st.glitch_px * layer.size))
        elif st.glitch_out and p_out < 1:   # break into drifting slices
            rng = np.random.default_rng([st.seed, cue.key, 7919, gk])
            amp = max(1, int(st.glitch_px * layer.size * 1.5 * (1 - p_out)))
            split = False
        _composite(out, layer, cx, cy, a, st.color, st.shadow, rng, amp, split)

    @staticmethod
    def _brightness(sh: Shot, t):
        m = 1.0
        if sh.fade_before > 0:
            m = min(m, _smooth((t - sh.start) / sh.fade_before))
        if sh.fade_after > 0:
            vf_eps = 1e-6
            m = min(m, _smooth((sh.end - vf_eps - t) / sh.fade_after))
        return m


def frame_at(seq: Sequence, t: float, vertical: bool = False, beat_times=None,
             vertical_mode="auto") -> np.ndarray:
    """One output frame (H, W, 3) uint8 at time ``t`` — for previews/tests."""
    return _Renderer(seq, beat_times, vertical_mode).frame(t, vertical)




# --------------------------------------------------------------------------
# encoding
# --------------------------------------------------------------------------

class _Encoder:
    def __init__(self, path, w, h, fps, crf, audio=None, duration=None, preset="slow"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
               "-framerate", str(fps), "-i", "-"]
        if audio:
            cmd += ["-i", str(audio)]
        cmd += ["-map", "0:v", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709",
                "-color_trc", "bt709", "-color_range", "tv"]
        if audio:
            cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-af", "apad",
                    "-t", f"{duration:.3f}"]
        cmd += ["-movflags", "+faststart", str(self.path)]
        self.err = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=self.err)

    def write(self, rgb):
        self.proc.stdin.write(np.ascontiguousarray(rgb).tobytes())

    def close(self):
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        code = self.proc.wait()
        self.err.seek(0)
        msg = self.err.read().decode(errors="replace")
        self.err.close()
        if code != 0:
            raise RuntimeError(f"ffmpeg failed for {self.path}: {msg}")
        return self.path


def render(seq: Sequence, out_16x9, out_9x16=None, beat_times=None, *, audio=None,
           vertical="auto", crf: int = 16, preset: str = "slow") -> dict:
    """Render the sequence to a 1920x1080 MP4 (and optionally 1080x1920).

    Args:
        beat_times: beat positions in seconds (e.g. :func:`beats_from_audio`
            or :func:`beat_grid`) to snap cuts and text entrances to.
        audio: path to an ORIGINAL audio track to mux (AAC); default silent —
            never embed copyrighted songs, the user adds the sound in TikTok.
        vertical: ``'auto'`` (``export.derive_vertical`` if available, else
            letterbox), ``'letterbox'``, or ``callable(frame) -> (rgb, art_rect)``.
    Returns:
        ``{'16x9': Path, '9x16': Path|None, 'duration': s, 'shots': [Shot]}``.
    """
    if out_16x9 is None and out_9x16 is None:
        raise ValueError("nothing to render")
    r = _Renderer(seq, beat_times, vertical)
    vf = seq.video_fps
    encs = []
    if out_16x9 is not None:
        encs.append((False, _Encoder(out_16x9, W169, H169, vf, crf, audio, r.duration, preset)))
    if out_9x16 is not None:
        encs.append((True, _Encoder(out_9x16, W916, H916, vf, crf, audio, r.duration, preset)))
    try:
        for k in range(r.n_frames):
            t = k / vf
            for vert, enc in encs:
                enc.write(r.frame(t, vert))
    finally:
        paths = [enc.close() for _, enc in encs]
    out = {"16x9": None, "9x16": None, "duration": r.duration, "shots": r.shots}
    for (vert, _), p in zip(encs, paths):
        out["9x16" if vert else "16x9"] = p
    return out


# --------------------------------------------------------------------------
# beats
# --------------------------------------------------------------------------

def beat_grid(bpm: float, offset: float = 0.0, seconds: float = 60.0) -> list[float]:
    """Evenly spaced beats (for a TikTok sound whose BPM you know)."""
    step = 60.0 / bpm
    n = int((seconds - offset) / step) + 1
    return [round(offset + i * step, 4) for i in range(max(n, 0))]


def _decode(path, sr):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", os.fspath(path),
           "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg could not decode {path}: {p.stderr.decode(errors='replace')}")
    return np.frombuffer(p.stdout, np.float32)


def onset_envelope(x: np.ndarray, sr: int, n_fft: int = 1024, hop: int = 256):
    """Spectral-flux onset strength (one value per ``hop`` samples, centred)."""
    x = np.pad(x.astype(np.float32), (n_fft // 2, n_fft // 2))
    n = 1 + max(0, (len(x) - n_fft) // hop)
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * np.hanning(n_fft)[None, :], axis=1))
    logm = np.log1p(100.0 * spec)
    flux = np.maximum(0.0, np.diff(logm, axis=0)).sum(axis=1)
    env = np.concatenate([[0.0], flux])
    k = max(1, int(0.4 * sr / hop))                  # remove slow loudness drift
    local = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.maximum(0.0, env - local)
    s = env.std()
    return env / s if s > 0 else env


def beats_from_audio(path, sr: int = 22050, bpm: float | None = None,
                     bpm_range=(70, 180), tightness: float = 100.0) -> list[float]:
    """Estimate beat times (s) of an audio file: spectral-flux onsets,
    autocorrelation tempo (or ``bpm`` if given) and dynamic-programming beat
    tracking (Ellis 2007). Good enough for snapping cuts; check by ear."""
    hop = 256
    x = _decode(path, sr)
    if len(x) < sr // 2:
        return []
    env = onset_envelope(x, sr, hop=hop)
    fr = sr / hop
    if bpm is None:
        lags = np.arange(int(fr * 60 / bpm_range[1]), int(fr * 60 / bpm_range[0]) + 1)
        ac = np.array([np.dot(env[:-L], env[L:]) / (len(env) - L) for L in lags])
        bpms = 60 * fr / lags
        weight = np.exp(-0.5 * (np.log2(bpms / 120.0) / 0.9) ** 2)
        i = int(np.argmax(ac * weight))
        if 0 < i < len(ac) - 1:  # parabolic refinement
            a, b, c = ac[i - 1], ac[i], ac[i + 1]
            den = a - 2 * b + c
            shift = 0.5 * (a - c) / den if den != 0 else 0.0
        else:
            shift = 0.0
        period = lags[i] + shift
    else:
        period = fr * 60.0 / bpm
    n = len(env)
    score = env.copy()
    back = -np.ones(n, int)
    lo, hi = int(round(period / 2)), int(round(period * 2))
    for i in range(lo, n):
        j = np.arange(max(0, i - hi), i - lo + 1)
        if not len(j):
            continue
        cand = score[j] - tightness * np.log((i - j) / period) ** 2
        b = int(np.argmax(cand))
        if cand[b] > 0:
            score[i] += cand[b]
            back[i] = j[b]
    tail = int(np.ceil(period))
    i = int(np.argmax(score[-tail:])) + n - tail if n > tail else int(np.argmax(score))
    beats = []
    while i >= 0:
        beats.append(i)
        i = back[i]
    beats = np.array(beats[::-1]) / fr
    return [round(float(b), 4) for b in beats]
