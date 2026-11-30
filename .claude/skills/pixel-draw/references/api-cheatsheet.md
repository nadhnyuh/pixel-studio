# API cheat-sheet (studio/)

Full docs: `README.md`, module docstrings (`python3 -c "import studio.canvas as m; help(m)"`).
All APIs below exist; if in doubt check the real signature
with `help()` before use.

```python
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # works/<w>/scene.py -> repo root
from studio.palette import load_palette, ramp          # Palette: index by name/hex/int
from studio.canvas import Canvas, TRANSPARENT          # uint8 indices, 255 = transparent
from studio.font import draw_text, measure, missing, LINE_HEIGHT
from studio.animate import render_loop, wave, tri, saw, cycle, loop_seam_score
from studio.export import save_png, save_gif, save_mp4, compose_vertical, SAFE_BOX
from studio.ipguard import check, assert_postable
```

| Need | Call |
|---|---|
| palette | `pal = load_palette("house")`; names: ink night_1-3 sky_1-3 haze sun_1-2 orange red rose grass_0-4 wood_0-3 skin_0-2 cream; `pal.shade(i, -0.15)`, `pal.darkest()`, `ramp(hex, 5)` |
| canvas | `c = Canvas(180, 320, pal, fill="sky_2")`; `px rect line polyline ellipse circle polygon flood_fill` |
| gradients/texture | `c.dither_gradient((x,y,w,h), ["sky_1","sky_2"], "v"/"h"/"radial", width=0.5, only=[...])`; `c.noise_fill(rect, colors, seed, density, only=)` |
| sprite parts | draw on a small `Canvas`, `spr.outline("grass_0", selective=True)`, `c.blit(spr, x, y, flip_x=)` |
| colour swap | `c.replace(src, dst)`; `copy crop upscale(n) to_image(scale)` |
| text | `draw_text(c, "Hello", x, y, "cream", outline="ink", scale=1, align=, max_width=)`; `missing(text)` must be empty |
| loop | `frames = render_loop(scene, seconds, 12)`; `wave(t, period, phase)` −1..1, `tri`, `saw` 0..1, `cycle(t, period, n)`; periods must divide `seconds` (raises otherwise); `loop_seam_score(frames)` ≈ 0 |
| export | `save_png(c, path, scale=6)`; `save_gif(frames, path, fps=12, scale=4)`; `save_mp4(frames, path, fps=12, scale=6, repeat=2)` (24 fps container) |
| 9:16 | `compose_vertical(c, "caption" or None, valign="top")` → exact 1080×1920 Canvas, caption kept in `SAFE_BOX` (60,108)-(936,1440); save with `scale=1` |
| parts | `from studio.parts import clouds, sky, ...` — list: `python3 -c "import pkgutil,studio.parts as p;print([m.name for m in pkgutil.iter_modules(p.__path__)])"`. Pattern: `clouds.cumulus(c, x, y_base, w, h, seed=, t=, period=, colors={...})` |
| image → pixel | `convert(img, width, height=None, palette=None, k=16, outline=None, dither=False, seed=0, *, limit=None)` → Canvas draft (good for background masses; repaint focal subject by hand/parts). Video: `fit_palette(images, k)` once, pass as `palette=`. Baseline: `naive_convert`. ~3 s per 120×213 frame |
| review | `review(canvas_or_frames, kind='scene'\|'sprite'\|'post', *, palette, focal, text, mask, max_colors)` → Report (`.ok`, `.summary()`, `.warnings`, `.failures`); `review_sheet(canvas, path, *, report, compare, source)` → PNG; open it with Read. Thresholds uncalibrated: warnings are hints, judge by eye |
| IP | `check(text)` → `[Hit]`; `assert_postable(text)` raises `IPGuardError`; CLI `python3 -m studio.ipguard FILE` |

Skeleton:
```python
W, H, LOOP = 180, 320, 4
PAL = load_palette("house")
OUT = Path(__file__).parent / "out"
def scene(t):
    c = Canvas(W, H, PAL)
    c.dither_gradient((0, 0, W, 200), ["sky_1", "sky_2", "sky_3", "haze"], "v", width=0.5)
    # ... parts, focal subject, near layer, FX driven by wave/cycle(t, ...)
    return c
if __name__ == "__main__":
    frames = render_loop(scene, LOOP, 12)
    print("seam", loop_seam_score(frames))
    save_png(frames[0], OUT / "art_1x.png"); save_png(frames[0], OUT / "frame0_x6.png", scale=6)
    save_mp4(frames, OUT / "loop.mp4", scale=6)
```
