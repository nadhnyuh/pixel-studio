"""Export: PNG, GIF, MP4 and the 1080x1920 vertical (TikTok) layout.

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
    color = pal.lightest() if color is None else color
    outline = pal.darkest() if outline == "auto" else outline
    x0, y0, x1, y1 = safe_box
    ts = _fit_caption(caption, x1 - x0, y1 - y0, text_scale or s)
    box_w = (x1 - x0) - 3 * ts
    _, th = font.measure(caption, ts, max_width=box_w)
    # snap text origin to the art's pixel grid, staying inside the box
    snap = lambda v: ox + -(-(v - ox) // s) * s  # noqa: E731  (ceil to grid)
    tx = snap(x0 + ts)
    box_w = min(box_w, x1 - 2 * ts - tx)
    if valign == "top":
        ty = snap(y0 + ts)
    elif valign == "center":
        ty = snap((y0 + y1 - th) // 2)
    elif valign == "bottom":
        ty = snap(y1 - 2 * ts - th) - s
    else:
        raise ValueError("valign must be top, center or bottom")
    font.draw_text(out, caption, tx, ty, color, outline=outline, shadow=shadow,
                   align=align, max_width=box_w, scale=ts)
    return out
