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

## Cinematic toolkit (`studio/fx`, mood palettes, 16:9)
```python
from studio import fx
from studio.export import compose_landscape, derive_vertical, crop_master
pal = load_palette("mood-night-blue-snow")      # 10 mood-*.json, ramps: ambient key accent fog material
c = Canvas(320, 180, pal, fill="amb_2")          # or a 320x320 master -> crop_master(m, "16x9"|"9x16")
fx.light_pool(c, 213, 150, 44, fx.light_ramp(pal, 3, key="key"), "smooth", 3, squash=0.2)
fx.fog_layer(c, (100, 118), fx.fog_ramp(pal, "fog_1", 3), 0.7, wisps=0.5, offset=0)
fx.reflection(c, (0, 124, 320, 56), 124, (1, 7), fx.dark_ramp(pal, 2), t=t, period=2.0)
fx.vignette(c, fx.dark_ramp(pal, 2), 1.0, center=(213, 90))
pal2, slots = fx.add_cycle_slots(pal, {"water": ["amb_3", "amb_4", "amb_5", "amb_4"]})
frames = fx.render_cycled(scene, [fx.CycleSpec.slots(slots["water"], 24)], 8)  # 96 frames
review(frames, "cinematic")                      # reference-study §2 targets, night/day auto
save_mp4([compose_landscape(f) for f in frames], "out.mp4")      # exact 1920x1080
derive_vertical(frame, "reframe" | "letterbox" | "extend")        # exact 1080x1920
```
- **fx**: every effect = intensity field -> `steps` bands -> palette LUT per band (`RampMap`);
  `dither` + `soft` (0 hard bands .. 1 full ordered dither). Cycling slots are never produced
  or remapped by blend LUTs. Demo: `python3 examples/cinematic_demo.py` (rain, water, flicker).

## Lyric-edit sequences (`studio.sequence`)
```python
from studio.sequence import Scene, Sequence, render, beat_grid, beats_from_audio
seq = Sequence([Scene(frames_a, text="if only"), Scene(frames_b), ...],   # 8-11 scenes, ~2 s each
               preset="lyric-edit", end_card="fin.")
render(seq, "out/edit_16x9.mp4", "out/edit_9x16.mp4", beat_times=beat_grid(96, seconds=20))
```
Hard cuts, fade from/to black, serif text drawn at output resolution (Cormorant Garamond, OFL,
Vietnamese ok), 16:9 + 9:16 from one master (a 320x320 master goes through `crop_master`).
`beat_grid(bpm, offset, seconds)` or `beats_from_audio(path)` snap cuts and text to the music;
output is silent unless you pass `audio=` an original track. Tests: `tests/test_sequence.py`.

## More parts (`studio/parts`)
`trees.bare_tree(snow_cap=)`, `perspective` (`Perspective` one-point camera + `ZBuffer`),
`props` (`scooter`, `bench`, `chair`, `lamp_post`, upright and grounded) join `sky clouds land trees
mountains water house weather light chibi mascots`. `review(..., 'cinematic')` also checks
`target_rings straight_band outshine motion text_clutter orphan_fx_mask`.
Cheat-sheet with every signature: `.claude/skills/pixel-draw/references/api-cheatsheet.md`.

## Rules: original IP, no AI
Everything posted or sold is original: no other people's names, characters or logos
(`python3 -m studio.ipguard <files>` must pass before publishing). **No AI image generation at any
stage** (no diffusion/image models, no img2img); art is code, by hand, from our own palettes, so the
"No AI" claim stays true. Never strip C2PA/provenance metadata to dodge labels.

## Run
```
python3 -m pytest -q            # tests
python3 examples/hello.py       # -> examples/out/hello.png, hello.mp4
```
