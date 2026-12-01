"""Export: PNG, GIF, MP4, the 1080x1920 vertical (TikTok) layout and the
1920x1080 cinematic master (``compose_landscape``) with its derived 9:16
(``derive_vertical``).

All enlargement is integer nearest-neighbour, so pixels stay square and
sharp. MP4 goes through an ``ffmpeg`` pipe: H.264, yuv420p, BT.709
matrix/primaries/transfer tags, CRF 16, even dimensions. Use an *even*
scale so pixel blocks line up with the 2x2 chroma blocks of 4:2:0.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from .canvas import TRANSPARENT, Canvas
from . import font

OUT_W, OUT_H = 1080, 1920
#: text/focal safe box on the 1080x1920 frame as (x0, y0, x1, y1), exclusive
#: right/bottom. Keeps clear of TikTok's top bar, right-hand buttons and
#: bottom caption/sound area (= x 10-156, y 18-240 on a 180x320 canvas).
SAFE_BOX = (60, 108, 936, 1440)
LAND_W, LAND_H = 1920, 1080
#: title-safe box on the 1920x1080 frame (5% margins, broadcast title-safe):
#: x 16-304, y 9-171 on a 320x180 canvas. Lyric text goes top (y 10-44) or
#: lower third (y 138-170) - docs/research/cinematic-techniques.md §11.
SAFE_BOX_LANDSCAPE = (96, 54, 1824, 1026)
#: integer scales that divide both 1080 and 1920 (full-bleed 9:16 crops)
_FILL_SCALES = tuple(k for k in range(1, 121) if 1080 % k == 0 and 1920 % k == 0)


def _frames_rgb(frames, scale, bg):
    """Yield (h, w, 3) uint8 arrays, transparent -> bg colour."""
    for f in frames:
        lut = f.lut_rgba()
        bgc = f.palette.rgb[f._c(bg)] if bg is not None else np.zeros(3, np.uint8)
        lut[TRANSPARENT, :3] = bgc
        a = lut[f.data][..., :3]
        if scale > 1:
            a = np.repeat(np.repeat(a, scale, 0), scale, 1)
        yield a


def save_png(canvas: Canvas, path, scale: int = 1) -> Path:
    """Save an RGBA PNG enlarged by integer ``scale``."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.to_image(scale).save(path, optimize=True)
    return path


def save_gif(frames, path, fps: int = 12, scale: int = 1, loop: int = 0) -> Path:
    """Save an animated GIF using the palette directly (no requantising);
    transparent pixels stay transparent. GIF delays are multiples of 10 ms,
    so per-frame delays are rounded with error carry to keep the total
    duration exact."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pal = frames[0].palette
    flat = np.zeros((256, 3), dtype=np.uint8)
    flat[:len(pal)] = pal.rgb
    imgs, durs, acc = [], [], 0.0
    for i, f in enumerate(frames):
        d = f.data
        if scale > 1:
            d = np.repeat(np.repeat(d, scale, 0), scale, 1)
        im = Image.fromarray(d, "P")
        im.putpalette(flat.tobytes())
        imgs.append(im)
        target = (i + 1) * 1000.0 / fps
        ms = int(round((target - acc) / 10.0)) * 10
        acc += ms
        durs.append(ms)
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=durs,
                 loop=loop, transparency=TRANSPARENT, disposal=2, optimize=False)
    return path


def save_mp4(frames, path, fps: int = 12, scale: int = 1, video_fps: int = 24,
             crf: int = 16, bg=None, repeat: int = 1) -> Path:
    """Encode frames to H.264 MP4 via ffmpeg.

    Args:
        frames: list of Canvas (same size).
        fps: art frame rate of ``frames`` (default 12).
        video_fps: container frame rate; must be a multiple of ``fps``
            (each art frame is held ``video_fps // fps`` video frames, so
            timing never judders).
        scale: integer enlargement; odd results are padded to even size.
        crf: x264 quality (lower = better; 16 is visually lossless-ish).
        bg: colour ref shown where pixels are transparent (default black).
        repeat: play the loop this many times in the file.
    Duration = ``len(frames) * repeat / fps`` seconds.
    """
    if video_fps % fps:
        raise ValueError(f"video_fps {video_fps} must be a multiple of fps {fps}")
    hold = video_fps // fps
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = frames[0].w * scale, frames[0].h * scale
    W, H = w + (w & 1), h + (h & 1)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-framerate", str(video_fps), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-tune", "animation", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv",
           "-movflags", "+faststart", str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(repeat):
            for rgb in _frames_rgb(frames, scale, bg):
                if (W, H) != (w, h):
                    rgb = np.pad(rgb, ((0, H - h), (0, W - w), (0, 0)), mode="edge")
                buf = np.ascontiguousarray(rgb).tobytes()
                for _ in range(hold):
                    proc.stdin.write(buf)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="replace")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed: {err}")
    return path


def _fit_caption(caption, max_w, max_h, scale):
    """Largest text scale <= ``scale`` whose wrapped block fits."""
    for s in range(scale, 0, -1):
        # leave room for the 1-font-px outline (both sides) + shadow
        w, h = font.measure(caption, s, max_width=max_w - 3 * s)
        if w <= max_w - 3 * s and h + 3 * s <= max_h:
            return s
    raise ValueError("caption does not fit in the safe area")


def compose_vertical(canvas: Canvas, caption: str | None = None, *, bg=None,
                     color=None, outline="auto", shadow=None,
                     text_scale: int | None = None, align: str = "center",
                     valign: str = "top", safe_box=SAFE_BOX) -> Canvas:
    """Lay a canvas out on an exact 1080x1920 frame, optionally with a caption.

    The art is enlarged by the largest integer factor that fits and centred;
    leftover space is filled with ``bg`` (default: darkest palette colour).
    The caption uses the pixel font at an integer scale (default: the art
    scale, so text pixels match art pixels), is snapped to the art's pixel
    grid, and is kept inside ``safe_box`` (clear of TikTok's UI: top bar,
    right-hand buttons and bottom ~25%). It shrinks if it would not fit.

    Args:
        color: text colour (default lightest palette colour).
        outline: outline colour, ``'auto'`` = darkest colour, None = none.
        shadow: optional drop-shadow colour.
        align: ``'left'``, ``'center'``, ``'right'`` inside the safe box.
        valign: ``'top'``, ``'center'`` or ``'bottom'`` of the safe box.
    Returns:
        a new 1080x1920 Canvas (same palette); save it with ``scale=1``.
    """
    pal = canvas.palette
    s = min(OUT_W // canvas.w, OUT_H // canvas.h)
    if s < 1:
        raise ValueError(f"canvas {canvas.w}x{canvas.h} is larger than {OUT_W}x{OUT_H}")
    bg = pal.darkest() if bg is None else bg
    out = Canvas(OUT_W, OUT_H, pal, fill=bg)
    ox, oy = (OUT_W - canvas.w * s) // 2, (OUT_H - canvas.h * s) // 2
    out.blit(canvas.upscale(s), ox, oy)
    if not caption:
        return out
    return _draw_caption(out, caption, ox, oy, s, safe_box, color, outline, shadow,
                         text_scale, align, valign)


def _draw_caption(out, caption, ox, oy, s, safe_box, color, outline, shadow,
                  text_scale, align, valign):
    """Pixel-font caption inside ``safe_box``, snapped to the art grid
    (origin ``ox, oy``, art scale ``s``)."""
    pal = out.palette
    color = pal.lightest() if color is None else color
    outline = pal.darkest() if outline == "auto" else outline
    x0, y0, x1, y1 = safe_box
    ts = _fit_caption(caption, x1 - x0, y1 - y0, text_scale or s)
    box_w = (x1 - x0) - 3 * ts
    _, th = font.measure(caption, ts, max_width=box_w)
    # snap text origin to the art's pixel grid, staying inside the box
    snap = lambda v, o=ox: o + -(-(v - o) // s) * s  # noqa: E731  (ceil to grid)
    sy = lambda v: snap(v, oy)  # noqa: E731
    tx = snap(x0 + ts)
    box_w = min(box_w, x1 - 2 * ts - tx)
    if valign == "top":
        ty = sy(y0 + ts)
    elif valign == "center":
        ty = sy((y0 + y1 - th) // 2)
    elif valign == "bottom":
        ty = sy(y1 - 2 * ts - th) - s
    else:
        raise ValueError("valign must be top, center or bottom")
    font.draw_text(out, caption, tx, ty, color, outline=outline, shadow=shadow,
                   align=align, max_width=box_w, scale=ts)
    return out


# --------------------------------------------------------------------------
# 16:9 cinematic master and its derived 9:16
# --------------------------------------------------------------------------
#: master format: a square world, 320x320 at 1x [reference-study §8]
MASTER_SIZE = 320
#: the two crops of a square master at 1x: (w, h)
MASTER_CROPS = {"16x9": (320, 180), "9x16": (180, 320)}


def crop_master(master: Canvas, aspect: str = "16x9", focal=None) -> Canvas:
    """Crop a square master (320x320) to the 16:9 strip (320x180, rows
    70-250) or the 9:16 column (180x320, cols 70-250) at 1x.

    Args:
        aspect: ``'16x9'`` or ``'9x16'``.
        focal: optional ``(x, y)`` (or an int: y for 16x9, x for 9x16) to
            centre the crop on instead of the middle; clamped inside. Keep
            the focal light and text in the central 180x180 so both crops
            work without it.
    Returns a new Canvas; ``x6`` gives exactly 1920x1080 / 1080x1920.
    """
    if aspect not in MASTER_CROPS:
        raise ValueError("aspect must be '16x9' or '9x16'")
    cw, ch = MASTER_CROPS[aspect]
    W, H = master.w, master.h
    if aspect == "16x9":
        # scale the strip to the master width when it is not 320 wide
        cw, ch = W, min(H, round(W * 9 / 16))
    else:
        cw, ch = min(W, round(H * 9 / 16)), H
    cx, cy = (W // 2, H // 2)
    if focal is not None:
        if isinstance(focal, (int, np.integer)):
            cx, cy = (cx, int(focal)) if aspect == "16x9" else (int(focal), cy)
        else:
            cx, cy = int(focal[0]), int(focal[1])
    x = int(min(max(cx - cw // 2, 0), W - cw))
    y = int(min(max(cy - ch // 2, 0), H - ch))
    return master.crop(x, y, cw, ch)


def _is_square(c: Canvas) -> bool:
    return abs(c.w - c.h) <= max(c.w, c.h) * 0.05


def compose_landscape(canvas: Canvas, caption: str | None = None, *, bg=None,
                      color=None, outline="auto", shadow=None,
                      text_scale: int | None = None, align: str = "center",
                      valign: str = "bottom", safe_box=SAFE_BOX_LANDSCAPE) -> Canvas:
    """Lay a canvas out on an exact 1920x1080 frame (320x180 -> x6, full
    bleed), optionally with a pixel-font caption inside ``safe_box``
    (default title-safe; ``valign='bottom'`` = lower-third lyric line).
    Other sizes are enlarged by the largest integer factor and centred on
    ``bg`` (default darkest colour). Same caption options as
    :func:`compose_vertical`. A square master is first cut with
    :func:`crop_master` (``'16x9'``). Returns a new Canvas; save with
    ``scale=1``."""
    if _is_square(canvas):
        canvas = crop_master(canvas, "16x9")
    pal = canvas.palette
    s = min(LAND_W // canvas.w, LAND_H // canvas.h)
    if s < 1:
        raise ValueError(f"canvas {canvas.w}x{canvas.h} is larger than {LAND_W}x{LAND_H}")
    out = Canvas(LAND_W, LAND_H, pal, fill=pal.darkest() if bg is None else bg)
    ox, oy = (LAND_W - canvas.w * s) // 2, (LAND_H - canvas.h * s) // 2
    out.blit(canvas.upscale(s), ox, oy)
    if not caption:
        return out
    return _draw_caption(out, caption, ox, oy, s, safe_box, color, outline, shadow,
                         text_scale, align, valign)


def bright_focus(canvas: Canvas, share: float = 0.01) -> tuple[int, int]:
    """``(x, y)`` centroid of the brightest ``share`` of opaque pixels - the
    accent light in a moody frame. Used as the default reframe focus."""
    op = canvas.data != TRANSPARENT
    if not op.any():
        return canvas.w // 2, canvas.h // 2
    L = canvas.palette.lab[:, 0]
    Lp = np.where(op, L[np.minimum(canvas.data, len(L) - 1)], -1.0)
    thr = np.quantile(Lp[op], 1 - share)
    sel = Lp > thr                      # strictly brighter than the bulk ...
    if not sel.any():
        sel = Lp >= thr                 # ... unless the top share is one flat colour
    ys, xs = np.nonzero(sel & op)
    return int(round(xs.mean())), int(round(ys.mean()))


def _dim_lut(pal, amount: float) -> np.ndarray:
    """Every index -> a darker, desaturated *base* colour (cycling slots are
    never produced). For the 'extend' background."""
    from .palette import oklab_to_srgb, srgb_to_oklab
    cyc = set()
    for lo, hi in (pal.meta.get("cycle_slots") or {}).values():
        cyc.update(range(int(lo), int(hi) + 1))
    base = np.array([i for i in range(len(pal)) if i not in cyc])
    dark = pal.lab[pal.darkest()]
    lab = pal.lab.copy()
    lab[:, 0] = dark[0] + (lab[:, 0] - dark[0]) * (1 - amount)
    lab[:, 1:] *= 1 - amount / 2
    lab = srgb_to_oklab(np.clip(np.round(oklab_to_srgb(lab)), 0, 255))
    d = ((lab[:, None, :] - pal.lab[base][None, :, :]) ** 2).sum(-1)
    lut = np.arange(256, dtype=np.uint8)
    lut[:len(pal)] = base[np.argmin(d, 1)]
    return lut


def _edge_colour(data, pal):
    """Most common opaque colour of a strip (ties -> lowest index)."""
    v = data[data != TRANSPARENT]
    if not v.size:
        return pal.darkest()
    return int(np.bincount(v, minlength=256).argmax())


def _extend_bars(out, canvas, ox, oy, s, dim, edge_rows: int = 8, levels: int = 4):
    """Fill the bars above/below a letterboxed frame with the scene's edge
    colour (most common colour of its top/bottom ``edge_rows`` rows: sky,
    ground) darkening outward in ``levels`` ordered-dithered bands, drawn in
    art-sized pixels (``s``) so it reads as part of the piece."""
    from .canvas import MATRICES
    pal = canvas.palette
    m = MATRICES["bayer4"]
    luts = [_dim_lut(pal, dim * k / levels) for k in range(levels + 1)]
    top = _edge_colour(canvas.data[:edge_rows], pal)
    bot = _edge_colour(canvas.data[-edge_rows:], pal)
    nx = -(-OUT_W // s)
    for c0, y_from, y_to, sign in ((top, oy, 0, -1), (bot, oy + canvas.h * s, OUT_H, 1)):
        rows = abs(y_to - y_from) // s + 1
        for r in range(rows):
            y = y_from + sign * (r + (1 if sign < 0 else 0)) * s
            ya, yb = (y, y + s) if sign > 0 else (y, y + s)
            ya, yb = max(ya, 0), min(yb, OUT_H)
            if ya >= yb:
                continue
            f = r / max(rows - 1, 1) * levels
            for i in range(nx):
                k = int(min(levels, np.floor(f + m[r % 4, i % 4])))
                out.data[ya:yb, i * s:(i + 1) * s] = luts[k][c0]
    # side gutters beside the art: continue each row's edge pixel
    big = canvas.upscale(s).data
    out.data[oy:oy + big.shape[0], :ox] = big[:, :1]
    out.data[oy:oy + big.shape[0], ox + big.shape[1]:] = big[:, -1:]


def _crop(canvas, cw, ch, fx, fy):
    x = int(min(max(fx - cw // 2, 0), canvas.w - cw))
    y = int(min(max(fy - ch // 2, 0), canvas.h - ch))
    return canvas.crop(x, y, cw, ch), (x, y)


def derive_vertical(canvas: Canvas, mode: str = "reframe", focal_x: int | None = None,
                    caption: str | None = None, *, focal_y: int | None = None,
                    fill: bool = True, dim: float = 0.6, bg=None, color=None,
                    outline="auto", shadow=None, text_scale: int | None = None,
                    align: str = "center", valign: str | None = None,
                    safe_box=SAFE_BOX, return_rect: bool = False):
    """Derive an exact 1080x1920 frame from a 16:9 frame (e.g. 320x180) or
    a square master (320x320: cut with :func:`crop_master` ``'9x16'`` and
    enlarged x6, full bleed; ``mode`` is then ignored, ``focal_x`` moves the
    column).

    Modes:
        ``'reframe'``   crop a 9:16 window around the focus and enlarge it.
                        ``fill=True``: 90x160 at x12, full bleed (drops 20
                        rows, placed by ``focal_y``); ``fill=False``: 108x180
                        at x10 with 60 px bars top/bottom.
        ``'letterbox'`` the whole frame at x3 (960x540) centred on ``bg``.
        ``'extend'``    letterbox, with the bars continuing the scene: its
                        edge colours (sky above, ground below) darkening
                        outward by up to ``dim`` (0..1) in dithered bands, so
                        the 9:16 frame is not ~70% flat black.

    Args:
        focal_x, focal_y: focus at 1x (default: :func:`bright_focus`, i.e.
            the accent light). The crop is clamped inside the frame.
        caption: pixel-font text kept inside ``safe_box`` (TikTok UI safe
            zone); for letterbox/extend it goes in the band above the art
            when it fits there (``valign`` default 'bottom' of that band),
            for reframe at the top of the safe box.
        return_rect: also return the art rectangle ``(x, y, w, h)`` on the
            1080x1920 frame (what :mod:`studio.sequence` accepts).
    Returns:
        Canvas (1080x1920, same palette), or ``(Canvas, rect)``.
    """
    pal = canvas.palette
    bgc = pal.darkest() if bg is None else bg
    if _is_square(canvas):
        col = crop_master(canvas, "9x16", focal_x)
        s = min(OUT_W // col.w, OUT_H // col.h)
        out = Canvas(OUT_W, OUT_H, pal, fill=bgc)
        ox, oy = (OUT_W - col.w * s) // 2, (OUT_H - col.h * s) // 2
        out.blit(col.upscale(s), ox, oy)
        if caption:
            _draw_caption(out, caption, ox, oy, s, safe_box, color, outline, shadow,
                          text_scale, align, valign or "center")
        rect = (ox, oy, col.w * s, col.h * s)
        return (out, rect) if return_rect else out
    fx, fy = bright_focus(canvas)
    fx = fx if focal_x is None else int(focal_x)
    fy = fy if focal_y is None else int(focal_y)
    out = Canvas(OUT_W, OUT_H, pal, fill=bgc)

    def reframe(full: bool):
        if full:
            for s in _FILL_SCALES:
                if OUT_H // s <= canvas.h and OUT_W // s <= canvas.w:
                    cw, ch = OUT_W // s, OUT_H // s
                    break
            else:
                full = False
        if not full:
            s = max(1, min(OUT_H // canvas.h, OUT_W // 1))
            while s > 1 and -(-OUT_W // s) > canvas.w:
                s -= 1
            cw, ch = min(canvas.w, -(-OUT_W // s)), min(canvas.h, OUT_H // s)
        crop, _ = _crop(canvas, cw, ch, fx, fy)
        big = crop.upscale(s)
        ox, oy = (OUT_W - cw * s) // 2, (OUT_H - ch * s) // 2
        return big, ox, oy, s

    if mode == "reframe":
        big, ox, oy, s = reframe(fill)
        out.blit(big, ox, oy)
        rect = (max(ox, 0), max(oy, 0), min(big.w, OUT_W), min(big.h, OUT_H))
        box, va = safe_box, valign or "top"
    elif mode in ("letterbox", "extend"):
        s = min(OUT_W // canvas.w, OUT_H // canvas.h)
        if s < 1:
            raise ValueError(f"canvas {canvas.w}x{canvas.h} is larger than {OUT_W}x{OUT_H}")
        ox, oy = (OUT_W - canvas.w * s) // 2, (OUT_H - canvas.h * s) // 2
        oy -= oy % 2                                    # even offset for 4:2:0
        if mode == "extend":
            _extend_bars(out, canvas, ox, oy, s, dim)
        out.blit(canvas.upscale(s), ox, oy)
        rect = (ox, oy, canvas.w * s, canvas.h * s)
        x0, y0, x1, y1 = safe_box
        band = (x0, y0, x1, min(y1, oy - s * 2))
        box, va = (band, valign or "bottom") if band[3] - band[1] >= 60 else (safe_box,
                                                                              valign or "top")
    else:
        raise ValueError("mode must be 'reframe', 'letterbox' or 'extend'")
    if caption:
        try:
            _draw_caption(out, caption, ox, oy, s, box, color, outline, shadow,
                          text_scale, align, va)
        except ValueError:
            _draw_caption(out, caption, ox, oy, s, safe_box, color, outline, shadow,
                          text_scale, align, "top")
    return (out, rect) if return_rect else out


def phone_sheet(canvas: Canvas, path, crops=None, *, bg=(20, 20, 24)) -> Path:
    """Phone-size check sheet. ``crops`` = ``{'16x9': Canvas, '9x16': Canvas}``
    (default: ``crop_master`` of ``canvas``). Left: the 16:9 crop at ~360 px
    wide, right: the 9:16 crop 1:1 (~180 px), below each a squint thumbnail
    (1/4). Saves a PNG, returns its path."""
    crops = crops or {"16x9": crop_master(canvas, "16x9"), "9x16": crop_master(canvas, "9x16")}
    a, b = crops["16x9"].to_image(1), crops["9x16"].to_image(1)
    ah = round(a.height * 360 / a.width)
    sheet = Image.new("RGB", (360 + 20 + max(b.width, 180), max(360, ah + 130)), bg)
    sheet.paste(a.resize((360, ah), Image.LANCZOS), (0, 0))
    sheet.paste(b, (380, 20))
    sheet.paste(a.resize((80, round(a.height * 80 / a.width)), Image.LANCZOS), (0, ah + 20))
    sheet.paste(b.resize((max(1, b.width // 4), max(1, b.height // 4)), Image.LANCZOS),
                (100, ah + 20))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path
