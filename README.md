# Pixel Studio

A small, deterministic Python engine for pixel art: indexed canvases, palettes,
an original pixel font with full Vietnamese, seamless loops, and PNG/GIF/MP4 export
including a 1080x1920 TikTok layout. Design: `docs/superpowers/specs/2026-11-29-pixel-studio-design.md`.

## Install
Python 3.10+, `pip install pillow numpy pytest`, and `ffmpeg`/`ffprobe` on PATH (libx264).
No other dependencies.

## API overview (`studio/`)
```python
from studio.palette import load_palette, ramp       # Palette(name, colors, names, meta)
from studio.canvas import Canvas, TRANSPARENT       # uint8 indices, 255 = transparent
from studio.font import draw_text, measure
from studio.animate import render_loop, wave, tri, saw, cycle, loop_seam_score
from studio.export import save_png, save_gif, save_mp4, compose_vertical, SAFE_BOX

pal = load_palette("house")                 # also: paleto-fantasy-rpg, paleto-deep-sea, paleto-retro-8-bit
c = Canvas(180, 320, pal)                   # colours: index, name ("grass_2") or hex
c.dither_gradient((0, 0, 180, 200), ["sky_1", "sky_2", "haze"], "v", width=0.5)
c.circle(120, 160, 12, "sun_1", fill=True)
draw_text(c, "Xin chào", 10, 20, "cream", outline="ink", scale=2)
frames = render_loop(lambda t: c, seconds=8, fps=12)       # 96 frames
save_mp4([compose_vertical(f, "how it feels…") for f in frames], "out.mp4", fps=12)
```
- **palette**: `nearest(rgb)` (vectorised OKLab, alpha<128 -> 255), `ramp(hex, n, hue_shift)`,
  `shade(idx, delta)`, `darkest()/lightest()`; JSON files in `studio/palettes/` with licence + source.
- **canvas**: `px get rect line polyline ellipse circle polygon flood_fill dither_gradient
  noise_fill outline(selective=) blit(flip) replace copy crop upscale to_rgba to_image`.
  Lines use even pixel runs and never have doubled L-corners. Ellipses are mirror-symmetric.
- **font**: 5px-wide/7px-cap bitmap font, `ASCENT`=6 rows reserved for stacked marks,
  `LINE_HEIGHT`=15. `(x, y)` is the top of the line box. Also `missing(text)` and `wrap()`.
- **animate**: art at 12 fps; periodic helpers raise if a period doesn't divide the loop.
- **export**: MP4 via ffmpeg (H.264 yuv420p, BT.709, CRF 16; `video_fps` 24 holds each 12 fps
  frame twice). `compose_vertical` gives an exact 1080x1920 Canvas with integer scaling and keeps
  the caption inside `SAFE_BOX` (x 60–936, y 108–1440).

## Run
```
python3 -m pytest -q            # tests
python3 examples/hello.py       # -> examples/out/hello.png, hello.mp4
```
