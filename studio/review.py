"""Measurable self-review of pixel art (craft guide section 6).

``review(canvas_or_frames, kind)`` runs the code-checkable items of the
checklist on the **1x** art and returns a :class:`Report` of
pass / warn / fail checks with numbers. ``review_sheet`` saves one PNG with
the art at 1x, upscaled, at phone-thumbnail size and its palette strip, for
a human (or Claude, by reading the PNG) to look at.

All thresholds below are **uncalibrated engineering guesses** (craft guide
tags them [eng]); calibrate them on 5-10 approved pieces and adjust. Checks
that are heuristics (banding, pillow shading, auto-detected focal point)
only ever warn, never fail.

kinds:
    ``'sprite'``  transparent background, <=16 colours, outline matters.
    ``'scene'``   opaque landscape / background, <=32 colours.
    ``'post'``    a 9:16 TikTok frame (180x320 at 1x): scene + safe zone.
    ``'cinematic'`` a moody 16:9 frame (320x180) or square master (320x320):
                  scene checks + the style targets measured on the reference
                  lyric-edit clips (docs/research/reference-study.md §2), with
                  separate NIGHT and DAY target sets chosen by median L
                  (override with ``mood=``). Numbers: :func:`cinematic_stats`.
                  These targets ARE measured [M], unlike the guesses above.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .animate import loop_seam_score
from .canvas import TRANSPARENT, Canvas
from .convert import (_N4, _lightness_lut, _shift, components, dither_mask,
                      elbow_mask, orphan_mask)
from .palette import srgb_to_oklab

# --- thresholds: UNCALIBRATED guesses, see module docstring ----------------
#: colour count (pass <= first, warn <= second, fail above)
COLOR_LIMITS = {"sprite": (8, 16), "scene": (16, 32), "post": (24, 32),
                "cinematic": (48, 64)}   # lead 2026-11-30: 32-64 base + cycling
ORPHAN_PASS, ORPHAN_WARN = 0.005, 0.02      #: orphan px / opaque px
SPECK_WARN = 0.03                           #: px in 1-2 px components / opaque px
ELBOW_PASS, ELBOW_WARN = 0.002, 0.01        #: elbow px / opaque px (scene)
SPRITE_ELBOW_WARN = 2                       #: elbows on a sprite before it fails
CONTRAST_PASS, CONTRAST_WARN = 3.0, 2.0     #: WCAG ratio, silhouette vs background
SPRITE_BG = "#8a8a8a"                       #: assumed background behind a sprite
SPREAD_PASS, SPREAD_WARN = 0.45, 0.30       #: OKLab L, 95th - 5th percentile
VALUE_LEVELS_MIN = 3                        #: of 5 L bins, each holding >= 3% px
THUMB_DIV = 4                               #: sprites/scenes: 1/4 size
THUMB_POST_W = 45                           #: posts: fixed 45 px wide (180x320 -> 45x80)
THUMB_STD_PASS, THUMB_STD_WARN = 0.10, 0.06  #: std of thumbnail L (no focal given)
FOCAL_DL_PASS, FOCAL_DL_WARN = 0.15, 0.08    #: focal vs surroundings L in thumbnail
SAFE_ZONE = (10 / 180, 18 / 320, 156 / 180, 240 / 320)  #: x0, y0, x1, y1 fractions
#: cinematic 16:9: title-safe 5% margins (= export.SAFE_BOX_LANDSCAPE)
SAFE_ZONE_LANDSCAPE = (0.05, 0.05, 0.95, 0.95)

# --- cinematic style targets: reference-study.md §2 (measured on 54 scenes
# of 6 reference clips, OKLab L/C). (pass, warn) unless noted. ------------
NIGHT_MEDIAN_L = 0.40          #: median L below this -> NIGHT set (night 0.19, day 0.62)
DARK_L, DARKER_L = 0.25, 0.40  #: "dark" pixel thresholds (L)
HIGH_L = 0.75                  #: "highlight" pixel threshold (L)
NIGHT = dict(
    dark=(0.60, 0.45),         #: share L<0.25 >= (ref night median 68%)
    dark40=(0.85, 0.70),       #: share L<0.40 >= (ref 91%)
    high=(0.01, 0.03),         #: share L>0.75 <= (ref 0.9%; only lamp cores, moon, stars)
    p99=(0.65, 0.80),          #: p99 L inside -> pass, else warn (ref 0.74)
    colors=(20, 30),           #: colours covering >=0.2% area, inside -> pass (ref 24)
)
DAY = dict(
    dark=(0.03, 0.10),         #: share L<0.25 inside -> pass: a dark anchor (ref 5%)
    dark40=None,
    high=None,
    p99=(0.85, 1.0),
    colors=(32, 48),           #: (ref 40)
)
FLOOR_L = (0.10, 0.06)         #: p05 L >= (H.264 crushes darker; ref night p05 0.09)
COLOR_AREA = 0.002             #: a colour "counts" when it covers >= 0.2% of the frame
HICHROMA_C = 0.12              #: "saturated" pixel
HICHROMA = (0.15, 0.25)        #: share C>0.12 <= (ref 10%)
SHADOW_C = 0.03                #: mean C of L<0.35 px >= : shadows have colour (ref 0.043)
ACCENT_C, ACCENT_L = 0.10, 0.55  #: accent pixel = saturated AND bright (recipe accents C .11-.20)
CORE_L = 0.85                  #: near-white lamp cores also count toward light sources
ACCENT_AREA = (0.002, 0.010, 0.03, 0.06)  #: pass in [a, b]; warn <= c; fail > d
ACCENT_DL = (0.35, 0.25)       #: accent mean L - frame median L >= (ref +0.42)
ACCENT_HUE = (30.0, 100.0)     #: accent vs dominant hue: < first or > second = pass
DOMINANT = (0.80, 0.66, 0.50)  #: chroma share in best 90deg arc: pass, warn, fail below
DOMINANT_ARC = 90.0
LIGHT_MERGE = 3                #: px gap that still counts as one light source
LIGHT_MIN_PX = 2               #: smaller accent blobs are glints, not sources
LIGHTS = (1, 3, 5)             #: sources: ==1 pass, <=3 warn (0 warns too), >5 fail
FOCAL_CONTRAST = (0.35, 0.25)  #: focal p95 L - ring median L >=
FOCAL_LIGHT = 0.60             #: share of the top-1% L px inside the focal box (techniques §12)
MOTION = (0.06, 0.15)          #: mean share of px changing per frame <= (ref: <6% in most scenes)
MOTION_MIN = 0.02              #: cinematic loops: < 2% of px changing reads as a still (warn)
RINGS_WINDOW = 0.25            #: dither-tolerant ring pass: radius (fraction of min(h, w)) around the light
RINGS_STEP = 0.06              #: ... L step that counts as a distinct level (also stripe bins)
RINGS_SD = 0.08                #: ... a ring is circular when its sector means differ <= this (OKLab L)
RINGS_LEVELS = 5               #: ... this many distinct circular levels = a bullseye
BAND_DITHER_FRAC = 0.6         #: dithered stripe: dominant L bin covers this much of each row
BAND_DITHER_THICK = 28         #: ... and is at most this many rows thick
BAND_THICK_MIN = 3             #: ... and at least this many
RINGS_MIN = 3                  #: concentric annuli around the brightest spot = a target
BAND_FULL = 0.95               #: a row/col this uniform = "pure"; thin pure runs are straight bands
BAND_THICK = 8                 #: ... a pure run up to this many rows/cols thick
OUTSHINE_AREA = 0.002          #: neutral px as bright as the accent peak, share of frame
CLUTTER_COLORS = 5             #: colours >=2% of a text box above this = busy backdrop
CLUTTER_BRIGHT = 0.35          #: share of L>HIGH_L px in a text box
MASK_SHARE = 0.12              #: an FX mask covering more than this hides orphan checks
PULSE = 3.0                    #: warn if the busiest step changes > this x the mean step
                               #: (everything blinking together; steady rain/water flow ~1)
BAND_MAX_RUN = 3                            #: runs this short can form bands
BAND_ROWS = 3                               #: consecutive parallel steps = a band
BAND_WARN = 4                               #: band hotspots before warning
SEAM_PASS, SEAM_WARN = 0.25, 1.0            #: animate.loop_seam_score
FLICKER_FRAMES = 6                          #: A,B,A,B,A,B toggling = flicker
FLICKER_WARN = 0.001                        #: flickering px / px (0 passes)
FRAME_SAMPLE = 12                           #: frames checked for per-frame stats

PASS, WARN, FAIL, SKIP = "pass", "warn", "fail", "skip"


@dataclass
class Check:
    name: str
    status: str
    value: float | int | None = None
    limit: str = ""
    note: str = ""

    def line(self) -> str:
        v = "" if self.value is None else (f"{self.value:.3g}" if isinstance(self.value, float)
                                           else str(self.value))
        lim = f" ({self.limit})" if self.limit else ""
        note = f" - {self.note}" if self.note else ""
        return f"[{self.status.upper():4}] {self.name}: {v}{lim}{note}"


@dataclass
class Report:
    kind: str
    size: tuple[int, int]
    frames: int = 1
    checks: list[Check] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True when no check failed (warnings are allowed)."""
        return all(c.status != FAIL for c in self.checks)

    def __getitem__(self, name: str) -> Check:
        for c in self.checks:
            if c.name == name:
                return c
        raise KeyError(name)

    def __contains__(self, name: str) -> bool:
        return any(c.name == name for c in self.checks)

    def status(self, name: str) -> str:
        return self[name].status

    @property
    def warnings(self) -> list[Check]:
        return [c for c in self.checks if c.status == WARN]

    @property
    def failures(self) -> list[Check]:
        return [c for c in self.checks if c.status == FAIL]

    def summary(self) -> str:
        n = {s: sum(c.status == s for c in self.checks) for s in (PASS, WARN, FAIL)}
        head = (f"review {self.kind} {self.size[0]}x{self.size[1]}"
                f"{f' x{self.frames} frames' if self.frames > 1 else ''}: "
                f"{'OK' if self.ok else 'NOT OK'} ({n[PASS]} pass, {n[WARN]} warn, {n[FAIL]} fail)")
        tail = ["  (craft thresholds are uncalibrated guesses)"]
        if self.stats:
            tail = ["  stats: " + ", ".join(f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}"
                                            for k, v in self.stats.items())] + \
                   ["  (cinematic targets: reference-study.md §2 [M]; craft ones are guesses)"]
        return "\n".join([head] + ["  " + c.line() for c in self.checks] + tail)

    def __str__(self):
        return self.summary()


# ==========================================================================
# helpers
# ==========================================================================
def _grade(v, pass_, warn, higher_is_better=False):
    if higher_is_better:
        return PASS if v >= pass_ else WARN if v >= warn else FAIL
    return PASS if v <= pass_ else WARN if v <= warn else FAIL


def _rel_lum(rgb) -> np.ndarray:
    c = np.asarray(rgb, dtype=np.float64)[..., :3] / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


def wcag_contrast(rgb_a, rgb_b) -> np.ndarray:
    """WCAG 2 contrast ratio (1..21) between sRGB colours (broadcasting)."""
    la, lb = _rel_lum(rgb_a), _rel_lum(rgb_b)
    hi, lo = np.maximum(la, lb), np.minimum(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def _L_image(c: Canvas, bg=None) -> np.ndarray:
    """OKLab L per pixel; transparent pixels take ``bg`` (default: NaN)."""
    lut = np.full(256, np.nan)
    lut[:len(c.palette)] = c.palette.lab[:, 0]
    if bg is not None:
        lut[TRANSPARENT] = float(srgb_to_oklab(_hex_rgb(bg))[0])
    return lut[c.data]


def _rgb_over(c: Canvas, bg: str) -> np.ndarray:
    a = c.to_rgba().astype(np.float64)
    al = a[..., 3:] / 255.0
    return a[..., :3] * al + _hex_rgb(bg) * (1 - al)


def thumbnail(c: Canvas, div: int = THUMB_DIV, bg: str = SPRITE_BG,
              width: int | None = None) -> np.ndarray:
    """Box-downscaled RGB uint8 image, ``1/div`` of the size or ``width``
    px wide: how the art reads as a tiny phone-grid thumbnail."""
    rgb = np.clip(_rgb_over(c, bg), 0, 255).astype(np.uint8)
    if width:
        tw, th = int(width), max(1, round(c.h * width / c.w))
    else:
        tw, th = max(1, round(c.w / div)), max(1, round(c.h / div))
    return np.asarray(Image.fromarray(rgb).resize((tw, th), Image.BOX))


def _auto_focal(L: np.ndarray):
    """Tile with the highest lightness std on a 4x5 grid = likely focal."""
    h, w = L.shape
    gx, gy = 4, 5
    best, box = -1.0, (0, 0, w, h)
    for j in range(gy):
        for i in range(gx):
            x0, x1 = i * w // gx, (i + 1) * w // gx
            y0, y1 = j * h // gy, (j + 1) * h // gy
            t = L[y0:y1, x0:x1]
            t = t[~np.isnan(t)]
            if t.size and t.std() > best:
                best, box = float(t.std()), (x0, y0, x1 - x0, y1 - y0)
    return box


def _ring(box, w, h, grow=0.5):
    x, y, bw, bh = box
    gx, gy = max(1, int(bw * grow)), max(1, int(bh * grow))
    outer = np.zeros((h, w), bool)
    outer[max(0, y - gy):min(h, y + bh + gy), max(0, x - gx):min(w, x + bw + gx)] = True
    inner = np.zeros((h, w), bool)
    inner[max(0, y):min(h, y + bh), max(0, x):min(w, x + bw)] = True
    return inner, outer & ~inner


def _bands(data: np.ndarray, Lut: np.ndarray) -> list[tuple[int, int]]:
    """Banding hotspots along rows: thin runs of a colour whose lightness
    lies between its left and right neighbours (a ramp step), repeating on
    >= BAND_ROWS consecutive rows with the same constant offset (parallel
    staircases). Returns ``(x, y)`` of each hotspot's first run."""
    rows = []
    for y in range(data.shape[0]):
        r = data[y]
        cut = np.flatnonzero(r[1:] != r[:-1]) + 1
        st = np.concatenate(([0], cut))
        en = np.concatenate((cut, [len(r)]))
        runs = {}
        for i in range(1, len(st) - 1):
            n = en[i] - st[i]
            a, b, c = r[st[i - 1]], r[st[i]], r[st[i + 1]]
            if n > BAND_MAX_RUN or TRANSPARENT in (a, b, c):
                continue
            La, Lb, Lc = Lut[a], Lut[b], Lut[c]
            if min(La, Lc) < Lb < max(La, Lc):
                runs[(int(st[i]), int(n), int(a), int(b), int(c))] = True
        rows.append(runs)
    hot, used = [], set()
    for y, runs in enumerate(rows):
        for key in runs:
            if (y, key) in used:
                continue
            x, n, a, b, c = key
            for s in (-2, -1, 1, 2):
                k, yy, xx = 1, y, x
                while yy + 1 < len(rows) and (xx + s, n, a, b, c) in rows[yy + 1]:
                    yy, xx, k = yy + 1, xx + s, k + 1
                if k >= BAND_ROWS:
                    hot.append((x, y))
                    xx = x
                    for j in range(k):
                        used.add((y + j, (xx, n, a, b, c)))
                        xx += s
                    break
    return hot


def _pillow(c: Canvas) -> tuple[int, str]:
    """Concentric shade rings that follow the silhouette (sprites)."""
    solid = c.data != TRANSPARENT
    if solid.sum() < 30:
        return 0, "too small"
    dist = np.zeros(c.data.shape, int)
    cur = solid.copy()
    k = 0
    while cur.any():
        k += 1
        er = cur.copy()
        for dy, dx in _N4:
            er &= _shift(cur, dy, dx, False)
        dist[cur & ~er] = k
        cur = er
    ring1 = c.data[dist == 1]
    vals, cnt = np.unique(ring1, return_counts=True)
    outline_col = int(vals[np.argmax(cnt)]) if cnt.size else -1
    Lut = _lightness_lut(c.palette)
    ys, xs = np.nonzero(solid)
    cy, cx = ys.mean(), xs.mean()
    rings = []
    for col in np.unique(c.data[solid]):
        if col == outline_col:
            continue
        m = c.data == col
        if m.sum() < 8:
            continue
        d = dist[m]
        if d.max() >= dist.max():          # touches the core: a fill, not a ring
            continue
        yy, xx = np.nonzero(m)
        ang = np.arctan2(yy - cy, xx - cx)
        sectors = np.unique(((ang + np.pi) / (2 * np.pi) * 8).astype(int) % 8).size
        if sectors >= 7 and d.std() <= 1.0:
            rings.append((float(d.mean()), float(Lut[col])))
    rings.sort()
    # pillow = at least one ring, and rings get lighter toward the centre
    if rings and all(rings[i][1] <= rings[i + 1][1] for i in range(len(rings) - 1)):
        return len(rings), "shade rings follow the outline (light from the centre)"
    return 0, ""


def flicker_mask(frames) -> np.ndarray:
    """Pixels that toggle A,B,A,B... for >= FLICKER_FRAMES frames (wrap included)."""
    st = np.stack([f.data for f in frames])
    st = np.concatenate([st, st[:FLICKER_FRAMES]])          # loop wrap
    tog = (st[:-2] != st[1:-1]) & (st[:-2] == st[2:])
    run = np.zeros(st.shape[1:], int)
    best = np.zeros(st.shape[1:], int)
    for t in tog:
        run = np.where(t, run + 1, 0)
        best = np.maximum(best, run)
    return best >= FLICKER_FRAMES - 2


# ==========================================================================
# review
# ==========================================================================

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}


def _detect_scale(rgb: np.ndarray, tol: float) -> int:
    """Largest k (<=16) dividing both sides for which every k x k block is
    near-constant (mean abs deviation from the block mean <= tol)."""
    h, w = rgb.shape[:2]
    for k in range(16, 1, -1):
        if h % k or w % k:
            continue
        b = rgb.reshape(h // k, k, w // k, k, 3).astype(np.float32)
        if np.abs(b - b.mean(axis=(1, 3), keepdims=True)).mean() <= tol:
            return k
    return 1


def _snap_palette(px: np.ndarray, merge: float = 14.0):
    """Palette from lossy colours: most frequent first, skip any within
    ``merge`` (RGB euclid) of one already taken. Returns (n, 3) uint8."""
    cols, cnt = np.unique(px.reshape(-1, 3), axis=0, return_counts=True)
    out = []
    for i in np.argsort(-cnt, kind="stable"):
        c = cols[i].astype(np.float32)
        if all(np.linalg.norm(c - o) > merge for o in out):
            out.append(c)
            if len(out) >= 255:
                break
    return np.array(out).round().astype(np.uint8)


def load_review_input(path, scale: int | None = None, palette=None):
    """Load an image/GIF/video file as a Canvas (or list of Canvas) for :func:`review`.

    Upscaled exports are reduced to 1x by sampling block centres (``scale``
    auto-detected when omitted). PNG/GIF: exact colours become the palette
    (max 255; alpha < 128 = transparent). Video: lossy, so colours are snapped
    to ``palette`` (a :class:`Palette`) or, if None, to a palette merged from
    the frames. Returns a Canvas for a still, a list for GIF/video.
    """
    from .palette import Palette

    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(p)
    lossy = p.suffix.lower() in VIDEO_EXT
    if lossy:
        import shutil
        import subprocess
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            raise RuntimeError("ffmpeg/ffprobe needed to review video files")
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                             "stream=width,height", "-of", "csv=p=0", str(p)],
                            capture_output=True, text=True)
        if pr.returncode or not pr.stdout.strip():
            raise ValueError(f"cannot read video {p}: {pr.stderr.strip()}")
        W, H = (int(v) for v in pr.stdout.strip().split(",")[:2])
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], capture_output=True)
        if r.returncode:
            raise ValueError(f"ffmpeg failed on {p}: {r.stderr.decode(errors='replace').strip()}")
        arr = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)
        if not len(arr):
            raise ValueError(f"no frames in {p}")
        rgbs = [(f, None) for f in arr]
    else:
        im = Image.open(p)
        rgbs = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            a = np.array(im.convert("RGBA"))
            rgbs.append((a[..., :3], a[..., 3]))
    k = scale if scale else _detect_scale(rgbs[0][0], 1.0 if lossy else 0.0)
    if k < 1:
        raise ValueError("scale must be >= 1")
    c = k // 2
    small = []
    for rgb, a in rgbs:
        if rgb.shape[0] % k or rgb.shape[1] % k:
            raise ValueError(f"scale {k} does not divide {rgb.shape[1]}x{rgb.shape[0]}")
        small.append((rgb[c::k, c::k], None if a is None else a[c::k, c::k]))
    allpx = np.concatenate([s[0][(s[1] >= 128) if s[1] is not None else slice(None)].reshape(-1, 3)
                            for s in small])
    if palette is not None:
        pal_rgb = np.asarray(palette.rgb, np.uint8)
        pal = palette
    else:
        pal_rgb = _snap_palette(allpx) if lossy else np.unique(allpx, axis=0)
        if len(pal_rgb) > 255:
            raise ValueError(f"{len(pal_rgb)} colours: not palette-indexed; pass palette=")
        pal = Palette(p.stem, ["#%02x%02x%02x" % tuple(int(v) for v in x) for x in pal_rgb])
    lut_lab = srgb_to_oklab(pal_rgb)
    cache: dict = {}
    frames = []
    for rgb, a in small:
        h, w = rgb.shape[:2]
        u, inv = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
        key = []
        for x in u.tolist():
            kv = cache.get(tuple(x))
            if kv is None:
                d = ((srgb_to_oklab(np.array([x], np.uint8)) - lut_lab) ** 2).sum(-1)
                kv = cache[tuple(x)] = int(d.argmin())
            key.append(kv)
        idx = np.array(key, np.uint8)[inv.reshape(-1)].reshape(h, w)
        cv = Canvas(w, h, pal)
        cv.data[:] = idx
        if a is not None:
            cv.data[a < 128] = TRANSPARENT
        frames.append(cv)
    if lossy:
        frames = _undo_frame_repeat(frames)
    return frames if (lossy or len(frames) > 1) else frames[0]


def _undo_frame_repeat(frames, max_rep: int = 4):
    """Video exported at a higher fps than the art (12 fps art in a 24 fps MP4)
    repeats every frame d times; keep one per run so motion is measured per
    source frame. Only a uniform factor d in 2..max_rep is undone (every
    block of d frames identical), so genuine holds are left alone."""
    n = len(frames)
    for d in range(max_rep, 1, -1):
        if n < 2 * d or n % d:
            continue
        if all(np.array_equal(frames[i].data, frames[i - i % d].data) for i in range(n)):
            return frames[::d]
    return frames


def review(canvas_or_frames, kind: str = "scene", *, palette=None, focal=None,
           text=None, mask=None, bg: str | None = None, max_colors: int | None = None,
           mood: str | None = None, layers=None, scale: int | None = None,
           figures=None) -> Report:
    """Run the self-review checklist on a Canvas or a list of frames.

    Args:
        canvas_or_frames: a :class:`Canvas`, a list of them (a loop), or a
            path (``str``/``Path``) to a PNG/GIF/MP4: see :func:`load_review_input`.
        scale: paths only: integer upscale of the file (default: auto-detect).
        kind: ``'scene'``, ``'sprite'``, ``'post'`` or ``'cinematic'``.
        palette: reference :class:`Palette` (e.g. the house palette): every
            opaque pixel must use one of its colours.
        focal: ``(x, y, w, h)`` of the focal subject at 1x; if omitted the
            highest-contrast tile is used (and its checks only warn).
        text: list of ``(x, y, w, h)`` caption/text boxes (safe-zone check).
        layers: cinematic only: ``(back, mid, front)`` for the ``depth`` check, each a
            bool ``(h, w)`` mask or an ``(x, y, w, h)`` rect; default = y bands
            (right for side-lit landscapes; give layers for one-point perspective).
        mask: bool ``(h, w)`` array of intended texture/FX pixels (stars,
            sparkles, rain) excluded from orphan and flicker checks.
        bg: background colour assumed behind transparent pixels.
        max_colors: override the colour-count fail limit.
        mood: cinematic only: ``'night'`` or ``'day'`` target set
            (default: auto from median L < NIGHT_MEDIAN_L).
        figures: cinematic only: people in the frame for ``figure_readable``, each an
            ``(x, y, w, h)`` rect or a bool ``(h, w)`` mask (``person(..., out=d)['rect']``).
    Returns:
        :class:`Report`.
    """
    if kind not in COLOR_LIMITS:
        raise ValueError(f"kind must be one of {sorted(COLOR_LIMITS)}, not {kind!r}")
    if isinstance(canvas_or_frames, (str, Path)):
        canvas_or_frames = load_review_input(canvas_or_frames, scale=scale, palette=palette)
    frames = list(canvas_or_frames) if isinstance(canvas_or_frames, (list, tuple)) else [canvas_or_frames]
    if not frames:
        raise ValueError("nothing to review")
    c0 = frames[0]
    h, w = c0.data.shape
    rep = Report(kind, (w, h), len(frames))
    add = rep.checks.append
    bg = bg or SPRITE_BG
    ex = np.zeros((h, w), bool) if mask is None else np.asarray(mask, bool)
    idx = np.unique(np.linspace(0, len(frames) - 1, min(FRAME_SAMPLE, len(frames))).round().astype(int))
    sample = [frames[i] for i in idx]
    Lut = _lightness_lut(c0.palette)

    # 1 colour count (union over sampled frames, by RGB)
    cols = set()
    for f in sample:
        used = np.unique(f.data[f.data != TRANSPARENT])
        cols |= {f.palette.colors[i] for i in used}
    pa, wa = COLOR_LIMITS[kind]
    if max_colors is not None:
        wa = max_colors
        pa = min(pa, wa)
    add(Check("colors", _grade(len(cols), pa, wa), len(cols), f"pass<={pa}, fail>{wa}"))

    # 2 palette conformity
    if palette is not None:
        ref = set(palette.colors)
        frac = []
        for f in sample:
            op = f.data[f.data != TRANSPARENT]
            inpal = np.array([f.palette.colors[i] in ref for i in range(len(f.palette))] + [True])
            lut = np.zeros(256, bool)
            lut[:len(f.palette)] = inpal[:-1]
            frac.append(lut[op].mean() if op.size else 1.0)
        v = float(min(frac))
        off = sorted(cols - ref)
        add(Check("palette", PASS if v >= 1.0 else FAIL, v, f"in '{palette.name}' = 100%",
                  f"off-palette: {', '.join(off[:6])}" if off else ""))
    else:
        add(Check("palette", PASS, 1.0, "", f"indexed to '{c0.palette.name}' (no reference given)"))

    # 3 orphans / 4 specks (worst sampled frame; dither checkers and mask excluded)
    worst_o, worst_s, n_op = 0.0, 0.0, 1
    edge_orph = 0
    for f in sample:
        op = f.data != TRANSPARENT
        n_op = max(1, int(op.sum()))
        keep = ~dither_mask(f.data) & ~ex
        o = orphan_mask(f.data) & keep
        if kind != "sprite":                       # auto-exempt stars/motes/moths
            o &= ~fx_speck_mask(f)
        _, sz = components(f.data)
        s = (sz <= 2) & op & keep
        worst_o = max(worst_o, o.sum() / n_op)
        worst_s = max(worst_s, s.sum() / n_op)
        if kind == "sprite":
            rim = op.copy()
            for dy, dx in _N4:
                rim &= _shift(op, dy, dx, False)
            edge_orph = max(edge_orph, int((o & op & ~rim).sum()))
    st = _grade(worst_o, ORPHAN_PASS, ORPHAN_WARN)
    note = ""
    if kind == "sprite" and edge_orph:
        st = FAIL if st == FAIL else WARN
        note = f"{edge_orph} on the silhouette edge"
    add(Check("orphans", st, round(worst_o, 4), f"pass<{ORPHAN_PASS:.1%} of opaque px", note))
    add(Check("specks", PASS if worst_s <= SPECK_WARN else WARN, round(worst_s, 4),
              f"1-2px components, warn>{SPECK_WARN:.0%}"))

    # 5 L-corners on 1-px dark lines
    el = int(elbow_mask(c0.data, Lut).sum())
    if kind == "sprite":
        add(Check("elbows", PASS if el == 0 else WARN if el <= SPRITE_ELBOW_WARN else FAIL, el,
                  f"0 on sprite lines, fail>{SPRITE_ELBOW_WARN}"))
    else:
        add(Check("elbows", _grade(el / n_op, ELBOW_PASS, ELBOW_WARN), el,
                  f"pass<={ELBOW_PASS:.1%} of px"))

    # 6 silhouette contrast
    Lb = _L_image(c0, bg)
    auto = focal is None
    if kind == "sprite":
        op = c0.data != TRANSPARENT
        inner = op.copy()
        for dy, dx in _N4:
            inner &= _shift(op, dy, dx, False)
        edge = op & ~inner
        if edge.any():
            rgb = c0.palette.rgb[c0.data[edge]]
            cr = float(np.median(wcag_contrast(rgb, _hex_rgb(bg))))
            add(Check("silhouette", _grade(cr, CONTRAST_PASS, CONTRAST_WARN, True), round(cr, 2),
                      f"WCAG vs {bg}, pass>={CONTRAST_PASS}"))
        else:
            add(Check("silhouette", FAIL, 0.0, "", "no opaque pixels"))
        fbox = _bbox(op) if op.any() else (0, 0, w, h)
    else:
        fbox = _auto_focal(Lb) if auto else tuple(int(v) for v in focal)
        inner, ring = _ring(fbox, w, h)
        rgb = _rgb_over(c0, bg)
        if inner.any() and ring.any():
            # subject = the focal pixels that stand out most from the
            # surroundings' median lightness (top 40%)
            Lr = np.nanmedian(Lb[ring])
            dev = np.abs(Lb[inner] - Lr)
            subj = rgb[inner][dev >= np.quantile(dev, 0.6)]
            cr = float(wcag_contrast(np.median(subj, 0), np.median(rgb[ring], 0)))
            st = _grade(cr, CONTRAST_PASS, CONTRAST_WARN, True)
            if (auto or kind == "cinematic") and st == FAIL:
                st = WARN   # cinematic: the measured focal_contrast check governs
            add(Check("silhouette", st, round(cr, 2), f"focal vs surroundings, pass>={CONTRAST_PASS}",
                      f"{'auto ' if auto else ''}focal {fbox}"))
        else:
            add(Check("silhouette", SKIP, None, "", "focal box empty"))

    # 7 value structure
    Lv = Lb[~np.isnan(Lb)] if kind != "sprite" else _L_image(c0)[c0.data != TRANSPARENT]
    if Lv.size:
        spread = float(np.percentile(Lv, 95) - np.percentile(Lv, 5))
        hist = np.histogram(np.clip(Lv, 0, 0.999), bins=5, range=(0, 1))[0] / Lv.size
        levels = int((hist >= 0.03).sum())
        st = _grade(spread, SPREAD_PASS, SPREAD_WARN, True)
        if st == PASS and levels < VALUE_LEVELS_MIN:
            st = WARN
        if kind == "cinematic" and st == FAIL:
            st = WARN       # a night key is compressed on purpose; key_value governs
        add(Check("values", st, round(spread, 3), f"L p95-p5, pass>={SPREAD_PASS}",
                  f"{levels}/5 value levels used"))

    # 8 thumbnail legibility (45x80 for a 180x320 post)
    tw = THUMB_POST_W if kind == "post" and c0.w > THUMB_POST_W else None
    th = thumbnail(c0, THUMB_DIV, bg, tw)
    tL = srgb_to_oklab(th)[..., 0]
    if kind == "sprite" or auto:
        v = float(tL.std())
        add(Check("thumbnail", _grade(v, THUMB_STD_PASS, THUMB_STD_WARN, True), round(v, 3),
                  f"std L at {th.shape[1]}x{th.shape[0]}, pass>={THUMB_STD_PASS}"))
    else:
        sc = th.shape[1] / w
        tb = tuple(int(round(v * sc)) for v in fbox)
        tb = (tb[0], tb[1], max(1, tb[2]), max(1, tb[3]))
        inner, ring = _ring(tb, tL.shape[1], tL.shape[0])
        v = float(abs(tL[inner].mean() - tL[ring].mean())) if inner.any() and ring.any() else 0.0
        add(Check("thumbnail", _grade(v, FOCAL_DL_PASS, FOCAL_DL_WARN, True), round(v, 3),
                  f"focal vs ring dL at {th.shape[1]}x{th.shape[0]}, pass>{FOCAL_DL_PASS}"))

    # 9 safe zone
    if kind == "sprite":
        add(Check("safe_zone", SKIP, None, "", "sprites have no UI overlay"))
    else:
        sz = SAFE_ZONE_LANDSCAPE if kind == "cinematic" else SAFE_ZONE
        zx0, zy0, zx1, zy1 = (sz[0] * w, sz[1] * h, sz[2] * w, sz[3] * h)
        boxes = [("text", tuple(b)) for b in (text or [])]
        if not auto or kind == "post":
            boxes.append(("focal" + (" (auto)" if auto else ""), fbox))
        if not boxes:
            add(Check("safe_zone", SKIP, None, "", "no text/focal boxes given"))
        else:
            bad = [n for n, (x, y, bw, bh) in boxes
                   if x < zx0 or y < zy0 or x + bw > zx1 or y + bh > zy1]
            hard = [b for b in bad if b == "text" or b == "focal"]
            st = PASS if not bad else (FAIL if hard else WARN)
            add(Check("safe_zone", st, len(bad), f"inside x{zx0:.0f}-{zx1:.0f} y{zy0:.0f}-{zy1:.0f}",
                      f"outside: {', '.join(bad)}" if bad else f"{len(boxes)} box(es) inside"))

    # 10 banding (rows + columns), 11 pillow shading
    hot = _bands(c0.data, Lut) + [(x, y) for y, x in _bands(c0.data.T, Lut)]
    add(Check("banding", PASS if len(hot) <= BAND_WARN else WARN, len(hot),
              f"hotspots, warn>{BAND_WARN}", f"e.g. at {hot[:3]}" if hot else ""))
    if kind == "sprite":
        n, why = _pillow(c0)
        add(Check("pillow", WARN if n else PASS, n, "concentric shade rings", why))
    else:
        add(Check("pillow", SKIP, None, "", "sprites only"))

    # 12 loop seam, 13 flicker
    if len(frames) >= 3:
        s = loop_seam_score(frames)
        add(Check("loop_seam", _grade(s, SEAM_PASS, SEAM_WARN), round(s, 3),
                  f"pass<={SEAM_PASS}, fail>{SEAM_WARN}"))
        fl = int((flicker_mask(frames) & ~ex).sum())
        frac = fl / (w * h)
        add(Check("flicker", PASS if fl == 0 else WARN if frac <= FLICKER_WARN else FAIL, fl,
                  f"px toggling for >={FLICKER_FRAMES} frames"))
    else:
        add(Check("loop_seam", SKIP, None, "", "single image"))
        add(Check("flicker", SKIP, None, "", "single image"))
    if kind == "cinematic":
        _cinematic_checks(rep, frames, bg, None if auto else fbox, mood, ex, text, layers, figures)
    return rep


# ==========================================================================
# cinematic style targets (reference-study.md §2)
# ==========================================================================
def _hue_deg(a, b):
    return np.degrees(np.arctan2(b, a)) % 360.0


def _hdist(h1, h2):
    return np.abs((h1 - h2 + 180.0) % 360.0 - 180.0)


def _dominant_arc(hue, wgt, arc=DOMINANT_ARC):
    """Best ``arc``-degree window of a chroma-weighted hue histogram:
    returns (share, centre hue)."""
    if wgt.sum() <= 0:
        return 1.0, 0.0
    hist = np.bincount(np.floor(hue).astype(int) % 360, weights=wgt, minlength=360)
    k = int(arc)
    win = np.convolve(np.concatenate([hist, hist[:k - 1]]), np.ones(k), "valid")[:360]
    i = int(np.argmax(win))
    return float(win[i] / wgt.sum()), (i + (k - 1) / 2.0) % 360.0


def _components_count(m: np.ndarray, merge: int, min_px: int, need=None) -> int:
    """Blobs of ``m`` (8-connected after growing by ``merge`` px) holding at
    least ``min_px`` pixels of ``m`` (and, with ``need``, >= 1 px of it)."""
    if not m.any():
        return 0
    g = m.copy()
    for _ in range(merge // 2 + merge % 2):
        g2 = g.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                g2 |= _shift(g, dy, dx, False)
        g = g2
    lab = np.zeros(g.shape, np.int32)
    n = 0
    sizes = []
    for y, x in zip(*np.nonzero(g)):
        if lab[y, x]:
            continue
        n += 1
        stack, cnt, hit = [(y, x)], 0, need is None
        lab[y, x] = n
        while stack:
            cy, cx = stack.pop()
            cnt += int(m[cy, cx])
            hit = hit or bool(need[cy, cx])
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < g.shape[0] and 0 <= xx < g.shape[1] and g[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
        sizes.append(cnt if hit else 0)
    return int(sum(s >= min_px for s in sizes))


def cinematic_stats(canvas_or_frames, bg: str | None = None, focal=None) -> dict:
    """The reference-study §2 measurements for a frame (or the first frame
    of a loop; motion from all frames). OKLab L and C on the 1x art.

    Keys: mood_auto, median_L, p05_L, p99_L, dark (share L<0.25), dark40,
    high (L>0.75), colors (covering >= 0.2%), hichroma (C>0.12), shadow_C,
    dominant (chroma share in best 90deg arc), dominant_hue, accent_area,
    accent_C, accent_L, accent_dL, accent_hue_delta, lights; with ``focal``
    also focal_contrast and focal_light; with frames motion and pulse.
    """
    frames = list(canvas_or_frames) if isinstance(canvas_or_frames, (list, tuple)) \
        else [canvas_or_frames]
    c0 = frames[0]
    bg = bg or SPRITE_BG
    rgb = _rgb_over(c0, bg)
    lab = srgb_to_oklab(np.clip(rgb, 0, 255))
    L = lab[..., 0]
    C = np.hypot(lab[..., 1], lab[..., 2])
    H = _hue_deg(lab[..., 1], lab[..., 2])
    n = L.size
    st = {}
    med = float(np.median(L))
    st["mood_auto"] = "night" if med < NIGHT_MEDIAN_L else "day"
    st["median_L"] = round(med, 3)
    st["p05_L"] = round(float(np.percentile(L, 5)), 3)
    st["p99_L"] = round(float(np.percentile(L, 99)), 3)
    st["dark"] = round(float((L < DARK_L).mean()), 4)
    st["dark40"] = round(float((L < DARKER_L).mean()), 4)
    st["high"] = round(float((L > HIGH_L).mean()), 4)
    q = np.clip(np.round(rgb), 0, 255).astype(np.int64)
    keys = (q[..., 0] << 16) | (q[..., 1] << 8) | q[..., 2]
    _, cnt = np.unique(keys, return_counts=True)
    st["colors"] = int((cnt >= COLOR_AREA * n).sum())
    st["hichroma"] = round(float((C > HICHROMA_C).mean()), 4)
    dk = L < 0.35
    st["shadow_C"] = round(float(C[dk].mean()) if dk.any() else 0.0, 4)
    share, dom = _dominant_arc(H.ravel(), C.ravel())
    st["dominant"] = round(share, 3)
    st["dominant_hue"] = round(dom, 1)
    acc = (C >= ACCENT_C) & (L >= ACCENT_L)
    st["accent_area"] = round(float(acc.mean()), 4)
    if acc.any():
        st["accent_C"] = round(float(C[acc].mean()), 3)
        st["accent_L"] = round(float(L[acc].mean()), 3)
        st["accent_dL"] = round(float(L[acc].mean()) - med, 3)
        ah = _hue_deg(lab[..., 1][acc].sum(), lab[..., 2][acc].sum())   # chroma-weighted mean
        st["accent_hue_delta"] = round(float(_hdist(ah, dom)), 1)
    # a source = a blob of accent/core px that holds a near-white core; the
    # pool it throws on the ground is a separate blob without one
    st["lights"] = _components_count(acc | (L >= CORE_L), LIGHT_MERGE, LIGHT_MIN_PX,
                                     need=L >= CORE_L) or \
        _components_count(acc, LIGHT_MERGE, LIGHT_MIN_PX)
    if focal is not None:
        h, w = L.shape
        inner, ring = _ring(tuple(int(v) for v in focal), w, h)
        if inner.any() and ring.any():
            st["focal_contrast"] = round(float(np.percentile(L[inner], 95) - np.median(L[ring])), 3)
            p99 = np.percentile(L, 99)
            top = L > p99 if (L > p99).any() else L >= p99   # ties: a flat bright mass
            st["focal_light"] = round(float((top & inner).sum() / max(top.sum(), 1)), 3)
    if len(frames) >= 2:
        stk = np.stack([f.data for f in frames])
        ch = stk != np.roll(stk, -1, axis=0)                     # incl. the wrap
        per = ch.reshape(len(frames), -1).mean(1)
        anim = ch.any(0)
        st["motion"] = round(float(per.mean()), 4)
        st["pulse"] = round(float(per.max() / per.mean()) if per.mean() > 0 else 0.0, 3)
    return st


def fx_speck_mask(canvas, min_dl: float = 0.18) -> np.ndarray:
    """Bright 1px specks on a darker surround (stars, fireflies, moths,
    sparkles): lone opaque pixels at least ``min_dl`` OKLab L brighter than
    every one of their 8 neighbours. Review exempts them from the orphan
    check so FX need no manual ``mask=``."""
    d = canvas.data
    h, w = d.shape
    Lt = np.concatenate([canvas.palette.lab[:, 0], [0.0]])
    L = Lt[np.minimum(d, len(Lt) - 1)]
    L = np.where(d == TRANSPARENT, -1.0, L)
    pad = np.pad(L, 1, constant_values=-1.0)
    diff_min = np.full((h, w), np.inf)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                nb = pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
                diff_min = np.minimum(diff_min, np.where(nb >= 0, L - nb, np.inf))
    diff_min = np.where(np.isinf(diff_min), 0.0, diff_min)    # all-transparent surround
    return (d != TRANSPARENT) & (diff_min >= min_dl)


def _cinematic_checks(rep, frames, bg, focal, mood, ex=None, text=None, layers=None, figures=None):
    st = cinematic_stats(frames, bg, focal)
    mood = mood or st["mood_auto"]
    if mood not in ("night", "day"):
        raise ValueError("mood must be 'night' or 'day'")
    T = NIGHT if mood == "night" else DAY
    st["mood"] = mood
    rep.stats = st
    add = rep.checks.append
    tag = f"[{mood}]"
    if mood == "night":
        add(Check("dark_share", _grade(st["dark"], *T["dark"], True), st["dark"],
                  f"L<{DARK_L} share, pass>={T['dark'][0]:.0%} {tag}", f"L<{DARKER_L}: {st['dark40']:.0%}"
                  + ("" if st["dark40"] >= T["dark40"][0] else f" (want >={T['dark40'][0]:.0%})")))
        hs = PASS if st["high"] <= T["high"][0] else WARN if st["high"] <= T["high"][1] else FAIL
        add(Check("highlight_share", hs, st["high"], f"L>{HIGH_L} share, pass<={T['high'][0]:.0%} {tag}",
                  "only lamp cores, moon, stars"))
    else:
        lo, hi = T["dark"]
        add(Check("dark_share", PASS if lo <= st["dark"] <= hi else WARN, st["dark"],
                  f"L<{DARK_L} share, pass {lo:.0%}-{hi:.0%} (dark anchor) {tag}"))
        add(Check("highlight_share", PASS, st["high"], f"L>{HIGH_L} share {tag}", "no limit by day"))
    lo, hi = T["p99"]
    add(Check("key_value", PASS if lo <= st["p99_L"] <= hi else WARN, st["p99_L"],
              f"p99 L in {lo}-{hi} {tag}", f"median {st['median_L']}"))
    add(Check("floor", _grade(st["p05_L"], *FLOOR_L, True) if st["p05_L"] < FLOOR_L[0] else PASS,
              st["p05_L"], f"p05 L >= {FLOOR_L[0]} (H.264-safe)"))
    lo, hi = T["colors"]
    add(Check("mood_colors", PASS if lo <= st["colors"] <= hi else WARN, st["colors"],
              f"colours >=0.2% area in {lo}-{hi} {tag}"))
    v = st["dominant"]
    add(Check("dominant_hue", PASS if v >= DOMINANT[0] else WARN if v >= DOMINANT[2] else FAIL, v,
              f"chroma in best {DOMINANT_ARC:.0f}deg arc, pass>={DOMINANT[0]}",
              f"hue {st['dominant_hue']}"))
    add(Check("saturation", _grade(st["hichroma"], *HICHROMA), st["hichroma"],
              f"C>{HICHROMA_C} share, pass<={HICHROMA[0]:.0%}",
              f"shadow C {st['shadow_C']}" + ("" if st["shadow_C"] >= SHADOW_C
                                             else f" (grey shadows; want >={SHADOW_C})")))
    a = st["accent_area"]
    pa, pb, wa, fa = ACCENT_AREA
    s_ = PASS if pa <= a <= pb else FAIL if a > fa else WARN
    note = "no accent light" if a == 0 else f"C {st.get('accent_C')} L {st.get('accent_L')}"
    add(Check("accent_share", s_, a, f"C>={ACCENT_C}&L>={ACCENT_L} area, pass {pa:.1%}-{pb:.0%}", note))
    if a > 0:
        add(Check("accent_contrast", _grade(st["accent_dL"], *ACCENT_DL, True), st["accent_dL"],
                  f"accent L - median L, pass>={ACCENT_DL[0]}"))
        d = st["accent_hue_delta"]
        add(Check("accent_hue", PASS if d < ACCENT_HUE[0] or d > ACCENT_HUE[1] else WARN, d,
                  f"vs dominant: <{ACCENT_HUE[0]:.0f} or >{ACCENT_HUE[1]:.0f} deg",
                  "analogous" if d < ACCENT_HUE[0] else "complement-ish" if d > ACCENT_HUE[1]
                  else "in-between hues read muddy"))
    nl = st["lights"]
    add(Check("light_sources", PASS if nl == LIGHTS[0] else FAIL if nl > LIGHTS[2] else WARN, nl,
              "exactly 1 accent light", "" if nl == 1 else ("none" if nl == 0 else "several - pick one")))
    if "focal_contrast" in st:
        add(Check("focal_contrast", _grade(st["focal_contrast"], *FOCAL_CONTRAST, True),
                  st["focal_contrast"], f"focal p95 L - ring median, pass>={FOCAL_CONTRAST[0]}"))
        add(Check("focal_light", PASS if st["focal_light"] >= FOCAL_LIGHT else WARN, st["focal_light"],
                  f"top-1% L px inside focal, pass>={FOCAL_LIGHT:.0%}"))
    if "motion" in st:
        ok_m = MOTION_MIN <= st["motion"] <= MOTION[0]
        add(Check("motion", PASS if ok_m else WARN, st["motion"],
                  f"px changing per frame, pass {MOTION_MIN:.0%}-{MOTION[0]:.0%}",
                  "reads as a still" if st["motion"] < MOTION_MIN else ""))
        add(Check("pulse", PASS if st["pulse"] <= PULSE else WARN, st["pulse"],
                  f"busiest step / mean step of changed px, warn>{PULSE}"))
    _scene_checks(rep, frames, bg, ex, text, layers)
    _figure_check(rep, frames[0], bg, figures)


def _box(a: np.ndarray, k: int, axis=None) -> np.ndarray:
    """Mean over a (2k+1) window (both axes, or just ``axis``), edge-padded."""
    axes = (0, 1) if axis is None else (axis,)
    out = a.astype(float)
    for ax in axes:
        pad = [(0, 0), (0, 0)]
        pad[ax] = (k, k)
        p = np.pad(out, pad, mode="edge")
        n = out.shape[ax]
        out = sum(np.take(p, range(d, d + n), axis=ax) for d in range(2 * k + 1)) / (2 * k + 1)
    return out


def _target_rings(L, data) -> tuple[int, tuple]:
    """Colours that form closed annuli around the brightest spot (a "bullseye":
    the lamp glow / light ramp painted as the whole scene). Returns
    (rings, centre). Exact colours (solid rings) count one each; a second,
    dither-tolerant pass counts distinct circular L levels in a radial
    profile and replaces the count when it finds >= RINGS_LEVELS."""
    h, w = data.shape
    top = L >= np.percentile(L, 99.5)
    ys, xs = np.nonzero(top)
    cy, cx = float(ys.mean()), float(xs.mean())
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - cx, yy - cy)
    sector = ((np.arctan2(yy - cy, xx - cx) + np.pi) / (2 * np.pi) * 12).astype(int) % 12
    n = 0
    for col in np.unique(data):
        m = data == col
        if m.sum() < 0.005 * m.size:
            continue
        rr = r[m]
        if rr.mean() < 3 or rr.std() / rr.mean() > 0.3:
            continue
        if np.unique(sector[m]).size >= 8:
            n += 1
    # dither-tolerant pass: radial profile around the smoothed-L peak (the lamp,
    # not its reflection). Count the distinct L levels (RINGS_STEP) found on
    # 1px rings that are circularly consistent (sector means within RINGS_SD),
    # leaving out the level of the surroundings. A dither/checker rim only
    # shifts a ring's mean, so it cannot hide the level any more.
    Ls = _box(L, 3)
    cy, cx = (float(v) for v in np.unravel_index(np.argmax(Ls), Ls.shape))
    r = np.hypot(xx - cx, yy - cy)
    sector = ((np.arctan2(yy - cy, xx - cx) + np.pi) / (2 * np.pi) * 12).astype(int) % 12
    means, ok = [], []
    for ri in range(3, max(4, int(RINGS_WINDOW * min(h, w)))):
        m = (r >= ri) & (r < ri + 1)
        sm = [L[m & (sector == a)].mean() for a in range(12) if (m & (sector == a)).any()]
        means.append(np.mean(sm) if len(sm) >= 10 else np.nan)
        ok.append(len(sm) >= 10 and np.std(sm) <= RINGS_SD)
    if means and any(ok):
        means = np.array(means)
        bg = np.nanmedian(means[len(means) // 2:])
        lev = {int(np.floor(v / RINGS_STEP)) for v, o in zip(means, ok) if o and abs(v - bg) >= RINGS_STEP}
        if len(lev) >= RINGS_LEVELS and len(lev) > n:
            return len(lev), (round(cx), round(cy))
    return n, (round(cx), round(cy))


def _straight_bands(data, ex, L=None) -> list:
    """Thin runs of rows/columns that are one colour edge to edge while a
    neighbouring row/column is not (a ruler-straight stripe through a
    textured scene). Returns ``[('row'|'col', start, thickness)]``.

    With ``L`` it also finds *dithered* sheen stripes (rows only): >=3 rows
    in a row whose dominant smoothed-L bin is the same, covers >=60% of each
    row, and is a stripe (both neighbours darker, or both lighter), up to
    BAND_DITHER_THICK rows thick."""
    out = []
    for axis, d, e in (("row", data, ex), ("col", data.T, ex.T)):
        pure = np.zeros(d.shape[0], bool)
        for i in range(d.shape[0]):
            keep = ~e[i]
            v = d[i][keep]
            if v.size >= 0.5 * d.shape[1]:
                pure[i] = np.bincount(v).max() >= BAND_FULL * v.size
        i = 0
        while i < len(pure):
            if not pure[i]:
                i += 1
                continue
            j = i
            while j < len(pure) and pure[j]:
                j += 1
            nb = [k for k in (i - 1, j) if 0 <= k < len(pure)]
            if j - i <= BAND_THICK and nb and any(not pure[k] for k in nb) and len(nb) == 2:
                out.append((axis, i, j - i))
            i = j
    if L is not None:
        q = np.floor(_box(L, 1, axis=1) / RINGS_STEP + 1e-6).astype(int)
        n = q.shape[0]
        dom, fr = np.full(n, -1), np.zeros(n)
        for i in range(n):
            v = q[i][~ex[i]]
            if v.size >= 0.5 * q.shape[1]:
                bc = np.bincount(v - v.min())
                dom[i], fr[i] = bc.argmax() + v.min(), bc.max() / v.size
        i = 0
        while i < n:
            if dom[i] < 0:
                i += 1
                continue
            j = i
            while j < n and dom[j] == dom[i]:
                j += 1
            if (0 < i and j < n and BAND_THICK_MIN <= j - i <= BAND_DITHER_THICK and dom[i - 1] >= 0
                    and dom[j] >= 0 and (dom[i - 1] - dom[i]) * (dom[j] - dom[i]) > 0
                    and fr[i:j].mean() >= BAND_DITHER_FRAC and fr[i:j].min() >= 0.45
                    and not any(a == "row" and s < j and i < s + t for a, s, t in out)):
                out.append(("row", i, j - i))
            i = j
    return out


DEPTH_BANDS = (0.40, 0.75)    #: y split: back < 40% <= mid < 75% <= front
DEPTH_MIN_SPREAD = 0.05       #: max-min mean OKLab L over the 3 layers, warn below
DEPTH_HAZE = 0.005            #: back must be paler (C) / cooler than mid by this much
DEPTH_DARKER = 0.02           #: back darker than mid by more than this always warns


def _layer_mask(spec, shape):
    a = np.asarray(spec)
    if a.dtype == bool and a.shape == shape:
        return a
    x, y, w, h = (int(v) for v in spec)
    m = np.zeros(shape, bool)
    m[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = True
    return m


def _depth_check(rep, L, C, lab, acc, ex, layers=None):
    """``depth``: warn-only. Layers = ``layers`` (back, mid, front; masks or
    rects) or, by default, y bands (back top 40%, mid, front bottom 25%);
    lamp/accent px and masked FX px are left out of the means. Warns when the
    three mean L are within DEPTH_MIN_SPREAD (flat), the back is darker than
    the mid, or the back is neither lighter, less chromatic nor cooler."""
    h = L.shape[0]
    if layers is None:
        y = np.arange(h)[:, None] * np.ones_like(L)
        cuts = (0, int(h * DEPTH_BANDS[0]), int(h * DEPTH_BANDS[1]), h)
        ms_ = [(y >= cuts[i]) & (y < cuts[i + 1]) for i in range(3)]
    else:
        if len(layers) != 3:
            raise ValueError("layers must be (back, mid, front)")
        ms_ = [_layer_mask(s, L.shape) for s in layers]
    keep = ~acc & ~ex
    ms = []
    for m in ms_:
        m = m & keep
        if m.sum() < 0.02 * L.size:
            rep.checks.append(Check("depth", SKIP, None, "", "a layer has too few px"))
            return
        ms.append((float(L[m].mean()), float(C[m].mean()),
                   float((lab[..., 1][m] + lab[..., 2][m]).mean())))
    (lb, cb, wb), (lm, cm, wm), (lf, _, _) = ms
    spread = max(lb, lm, lf) - min(lb, lm, lf)
    darker = lb < lm - DEPTH_DARKER
    hazy = lb >= lm + DEPTH_HAZE or cb <= cm - DEPTH_HAZE or wb <= wm - DEPTH_HAZE
    bad = [s for s, f in (("flat: 3 layers near-equal L", spread < DEPTH_MIN_SPREAD),
                          ("back darker than mid", darker),
                          ("back not paler/cooler than mid", not hazy and not darker)) if f]
    rep.checks.append(Check("depth", WARN if bad else PASS, round(spread, 3),
                            f"mean L spread back/mid/front >={DEPTH_MIN_SPREAD}, back not darker than mid, paler or cooler",
                            "; ".join(bad) or f"L {lb:.2f}/{lm:.2f}/{lf:.2f}"))


FIG_SMALL_H = 48        #: figures up to this tall are "small": contrast must carry them
FIG_CONTRAST = 0.12     #: min p75 |dL| of figure px vs the ring around it (OKLab L)
FIG_FILL = 0.80         #: silhouette px / bbox area above this = a block, not a person
FIG_HEAD = 0.85         #: head-rows width (top 1/7) / shoulder-band width above this = no neck/head step
FIG_LEVELS = 3          #: distinct palette colours (>=2% of the figure) a body needs


def _dilate(m, r):
    out = m.copy()
    for _ in range(r):
        g = out.copy()
        for dy, dx in _N4:
            g |= _shift(out, dy, dx, False)
        out = g
    return out


def _figure_check(rep, c0, bg, figures):
    """``figure_readable`` (cinematic, warn-only): each declared person must have
    contrast against the ring around it (small figures), a non-boxy silhouette
    (fill ratio, head narrower than the shoulders) and >= 3 tones inside."""
    add = rep.checks.append
    if not figures:
        add(Check("figure_readable", SKIP, None, "", "no figures given"))
        return
    h, w = c0.data.shape
    rgb = _rgb_over(c0, bg)
    L = srgb_to_oklab(np.clip(rgb, 0, 255))[..., 0]
    problems, worst = [], 9.0
    for k, fg in enumerate(figures):
        if isinstance(fg, (tuple, list)) and len(fg) == 4 and not hasattr(fg[0], "__len__"):
            x, y, bw, bh = (int(v) for v in fg)
            box = np.zeros((h, w), bool)
            box[max(0, y):max(0, y + bh), max(0, x):max(0, x + bw)] = True
            ring = _dilate(box, 4) & ~box
            med = float(np.median(L[ring])) if ring.any() else float(np.median(L))
            m = box & (np.abs(L - med) > 0.03)
        else:
            m = np.asarray(fg, bool)
            ring = _dilate(m, 4) & ~m
            med = float(np.median(L[ring])) if ring.any() else float(np.median(L))
        if m.sum() < 8:
            problems.append(f"#{k}: no silhouette distinguishable from the ground")
            worst = 0.0
            continue
        fx, fy, fw, fh = _bbox(m)
        contrast = float(np.percentile(np.abs(L[m] - med), 75))
        worst = min(worst, contrast)
        tag = f"#{k} ({fw}x{fh})"
        if fh <= FIG_SMALL_H and contrast < FIG_CONTRAST:
            problems.append(f"{tag}: contrast {contrast:.2f} < {FIG_CONTRAST} vs ground (add rim light / value gap)")
        fill = float(m.sum()) / (fw * fh)
        sub = m[fy:fy + fh, fx:fx + fw]
        widths = sub.sum(1)
        hr = max(1, round(fh / 7))
        top = int(widths[:hr].max())
        sho = int(widths[hr:max(hr + 1, round(fh * 0.45))].max()) if fh >= 5 else top
        head = top / max(sho, 1)
        if fill > FIG_FILL or head > FIG_HEAD:
            problems.append(f"{tag}: boxy (fill {fill:.2f}, head/shoulder {head:.2f})")
        cols = c0.data[m]
        cnt = np.bincount(cols[cols != TRANSPARENT], minlength=256)
        ntone = int((cnt >= 0.02 * m.sum()).sum())
        if ntone < FIG_LEVELS:
            problems.append(f"{tag}: flat ({ntone} tones, want >={FIG_LEVELS})")
    add(Check("figure_readable", WARN if problems else PASS, round(worst, 3),
              f"p75 |dL| vs ring >={FIG_CONTRAST} (figures <={FIG_SMALL_H}px), fill <={FIG_FILL}, "
              f"head/shoulder <={FIG_HEAD}, >={FIG_LEVELS} tones",
              "; ".join(problems)))


def _scene_checks(rep, frames, bg, ex, text, layers=None):
    """Cinematic-only review checks added after the style targets:
    target_rings, straight_band, outshine, text_clutter, orphan_fx_mask."""
    add = rep.checks.append
    c0 = frames[0]
    h, w = c0.data.shape
    ex = np.zeros((h, w), bool) if ex is None else ex
    rgb = _rgb_over(c0, bg)
    lab = srgb_to_oklab(np.clip(rgb, 0, 255))
    L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
    n, ctr = _target_rings(L, c0.data)
    add(Check("target_rings", PASS if n < RINGS_MIN else WARN, n,
              f"concentric annuli around the brightest spot, warn>={RINGS_MIN}",
              f"bullseye around {ctr}: vary shapes, break the rings" if n >= RINGS_MIN else ""))
    bands = _straight_bands(c0.data, ex, L)
    add(Check("straight_band", PASS if not bands else WARN, len(bands),
              f"edge-to-edge 1-colour stripes <={BAND_THICK}px thick through content, warn>0",
              f"e.g. {bands[:3]}" if bands else ""))
    acc = (C >= ACCENT_C) & (L >= ACCENT_L)
    if acc.any():
        near = acc.copy()
        for _ in range(8):                                  # the source's own core/halo
            g = near.copy()
            for dy, dx in _N4:
                g |= _shift(near, dy, dx, False)
            near = g
        peak = float(np.percentile(L[acc], 95))
        rival = (L >= peak) & (C < ACCENT_C) & ~near
        share = float(rival.mean())
        add(Check("outshine", PASS if share <= OUTSHINE_AREA else WARN, round(share, 4),
                  f"neutral px as bright as the accent peak (L {peak:.2f}), warn>{OUTSHINE_AREA:.1%}",
                  "a non-source is as bright as the light" if share > OUTSHINE_AREA else ""))
    else:
        add(Check("outshine", SKIP, None, "", "no accent light"))
    _depth_check(rep, L, C, lab, acc, ex, layers)
    if text:
        worst, bright = 0, 0.0
        for (x, y, bw, bh) in text:
            x0, y0 = max(0, int(x)), max(0, int(y))
            box = c0.data[y0:int(y + bh), x0:int(x + bw)]
            if box.size == 0:
                continue
            cnt = np.bincount(box.ravel())
            worst = max(worst, int((cnt >= 0.02 * box.size).sum()))
            bright = max(bright, float((L[y0:int(y + bh), x0:int(x + bw)] > HIGH_L).mean()))
        ok = worst <= CLUTTER_COLORS and bright <= CLUTTER_BRIGHT
        add(Check("text_clutter", PASS if ok else WARN, worst,
                  f"colours >=2% of a text box <={CLUTTER_COLORS}, bright px <={CLUTTER_BRIGHT:.0%}",
                  f"bright {bright:.0%}"))
    else:
        add(Check("text_clutter", SKIP, None, "", "no text boxes given"))
    if ex.any():
        share = float(ex.mean())
        areal = ex.copy()
        for dy, dx in _N4:
            areal &= _shift(ex, dy, dx, False)               # interior of masked areas, not specks
        hidden = int((orphan_mask(c0.data) & areal).sum())
        ok = share <= MASK_SHARE and hidden == 0
        add(Check("orphan_fx_mask", PASS if ok else WARN, hidden,
                  f"mask <={MASK_SHARE:.0%} of frame and no orphans inside masked areas",
                  f"mask covers {share:.0%}" + (f", {hidden} orphans hidden" if hidden else "")))
    else:
        add(Check("orphan_fx_mask", SKIP, None, "", "no mask given"))


def _bbox(m: np.ndarray):
    ys, xs = np.nonzero(m)
    return int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


# ==========================================================================
# review sheet
# ==========================================================================
_SHEET_BG = (40, 40, 46)
_INK = (235, 235, 235)


def _checker(w, h, s=4):
    yy, xx = np.indices((h, w))
    v = np.where(((yy // s + xx // s) & 1) == 0, 200, 160).astype(np.uint8)
    return np.dstack([v, v, v])


def _art(c, scale) -> Image.Image:
    a = c.to_rgba()
    if scale > 1:
        a = np.repeat(np.repeat(a, scale, 0), scale, 1)
    base = Image.fromarray(_checker(a.shape[1], a.shape[0], max(2, scale * 2)))
    base.paste(Image.fromarray(a, "RGBA"), (0, 0), Image.fromarray(a, "RGBA"))
    return base


def _font(size=14):
    try:
        return ImageFont.load_default(size)
    except TypeError:                              # old Pillow
        return ImageFont.load_default()


def review_sheet(canvas: Canvas, path, *, report: Report | None = None, compare=None,
                 compare_label: str = "compare", source=None, height: int = 640) -> Path:
    """Save one PNG for visual review, panels side by side:

    source (if given) | 1x | upscaled | ``compare`` upscaled (e.g. the naive
    conversion) | phone thumbnail at 1:1 and enlarged | palette strip with
    usage, plus the report summary underneath.

    Args:
        canvas: the art at 1x.
        report: a :class:`Report` to print (computed if omitted).
        compare: another Canvas (same size preferred) or PIL image.
        source: the original image (PIL/path), shown scaled to ``height``.
        height: target panel height in px (art uses the largest integer
            scale that fits).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kind = "sprite" if (canvas.data == TRANSPARENT).any() else "scene"
    report = report or review(canvas, kind)
    s = max(1, height // canvas.h)
    font = _font(14)
    panels: list[tuple[str, Image.Image]] = []
    if source is not None:
        src = Image.open(source) if isinstance(source, (str, Path)) else source
        src = src.convert("RGBA")
        sw = max(1, round(src.width * (canvas.h * s) / src.height))
        bgp = Image.fromarray(_checker(sw, canvas.h * s, 8))
        im = src.resize((sw, canvas.h * s), Image.LANCZOS)
        bgp.paste(im, (0, 0), im)
        panels.append(("source", bgp))
    panels.append(("1x", _art(canvas, 1)))
    panels.append((f"x{s} ours", _art(canvas, s)))
    if compare is not None:
        if isinstance(compare, Canvas):
            cs = max(1, (canvas.h * s) // compare.h)
            panels.append((f"{compare_label}", _art(compare, cs)))
        else:
            im = compare.convert("RGBA")
            panels.append((compare_label, im.resize((round(im.width * canvas.h * s / im.height),
                                                     canvas.h * s), Image.NEAREST)))
    th = thumbnail(canvas, width=THUMB_POST_W if report.kind == "post" and canvas.w > THUMB_POST_W else None)
    t1 = Image.fromarray(th)
    tk = max(1, (canvas.h * s // 2) // max(1, th.shape[0]))
    tbig = t1.resize((th.shape[1] * tk, th.shape[0] * tk), Image.NEAREST)
    tp = Image.new("RGB", (max(tbig.width, t1.width), t1.height + 8 + tbig.height), _SHEET_BG)
    tp.paste(t1, (0, 0))
    tp.paste(tbig, (0, t1.height + 8))
    panels.append((f"thumb {th.shape[1]}x{th.shape[0]}", tp))
    # palette strip with usage
    op = canvas.data[canvas.data != TRANSPARENT]
    used, cnt = np.unique(op, return_counts=True)
    order = np.argsort(canvas.palette.lab[used, 0], kind="stable")
    sw_h = max(8, min(28, (canvas.h * s) // max(1, len(used))))
    strip = Image.new("RGB", (150, max(sw_h * len(used), 10)), _SHEET_BG)
    d = ImageDraw.Draw(strip)
    for j, k in enumerate(order):
        i = int(used[k])
        d.rectangle((0, j * sw_h, 40, (j + 1) * sw_h - 2), fill=tuple(int(v) for v in canvas.palette.rgb[i]))
        d.text((46, j * sw_h + max(0, sw_h // 2 - 8)),
               f"{canvas.palette.colors[i]} {cnt[k] / max(1, op.size):.0%}", fill=_INK, font=_font(11))
    panels.append((f"palette {len(used)}", strip))

    pad, label_h = 16, 22
    lines = report.summary().splitlines()
    text_h = 16 * len(lines) + pad
    W = pad + sum(p.width + pad for _, p in panels)
    H = pad + label_h + max(p.height for _, p in panels) + pad + text_h
    W = max(W, 620)
    sheet = Image.new("RGB", (W, H), _SHEET_BG)
    d = ImageDraw.Draw(sheet)
    x = pad
    for label, p in panels:
        d.text((x, pad), label, fill=_INK, font=font)
        sheet.paste(p.convert("RGB"), (x, pad + label_h))
        x += p.width + pad
    y = pad + label_h + max(p.height for _, p in panels) + pad
    colors = {PASS: (140, 220, 140), WARN: (240, 200, 90), FAIL: (240, 110, 100), SKIP: (150, 150, 150)}
    for i, ln in enumerate(lines):
        st = next((k for k in colors if f"[{k.upper():4}]" in ln), None)
        d.text((pad, y + 16 * i), ln, fill=colors.get(st, _INK), font=_font(13))
    sheet.save(path)
    return path
