# neon-alley: revision log

Rebuild: `python3 works/2026-11-30-neon-alley/scene.py` writes `final/`. Measure with `python3 works/2026-11-30-neon-alley/measure.py --write`, which writes `final/review.txt`. WIP stages are `scene.py thumb|block|detail`, saved to `wip/`.

## How the scene is built
- **Geometry.** The scene uses a small z-buffered rasteriser for axis-aligned world rectangles in one-point perspective (`Scene.xplane/zplane/hplane/seg`; f=140, VP (154,175), eye 1.6 m, alley 4 m wide). Textures are functions of world (z, h), which makes shutter ridges, slab joints, AC grilles, plants and the scooter profile perspective-correct for free. Every pixel has a z value and a normal.
- **Light.** Lighting is computed as world-space fields and applied only through `studio.fx.apply_field` with palette LUT ramps (`toward_lut`). The ambient gets darker with height and toward the frame (by z). Depth fog uses `1-exp(-k z)`. The cool lamp light at the mouth is a point field with normal falloff, plus a small halo and a downward `fx.cone`. The warm neon is a line light made of 5 points.
- **Wet ground.** Puddles mirror only the far content (z>12) about the horizon, because near objects would land at the wrong y. The lamp streak uses `fx.reflection(stretch=3, dashes)`. The neon streaks are custom: 2 long dashed streaks under the edge tubes, ripple glints from the letter columns, and a denser core at the true mirror y of the sign.
- **Motion is colour cycling only.** There are 17 near-rain ranges (8 slots, `[bg×5, +1, +2, +1]`, stride 2 px, period 8) and far-rain ranges (6 slots, period 6, only over z>6). Puddle splashes are rings phased +1 and +2. An AC drip falls along a far range. A TV window flickers on a 48-frame pattern. The "O" of the sign drops out at frames 37-38 and 70-73 (period 96).

## Round v1 (2026-11-30)
1. Value study at 80x80 (`wip/01_value_thumb.png`): the mouth glow is the brightest mass, the sign sits on the right third, and the near walls frame the view. This was approved as the composition.
2. Block-in (`wip/02_blockin.png`): the large-area dither was too strong, so I cut fog/dark `soft` from 0.7 to 0.12 to get hard, flat bands as in the reference. The plaster ramp sat one step too light, so I re-indexed it.
3. Detail (`wip/03_detail.png`), fixed over 3 render-and-look rounds:
   - Ground patches looked like blobs, so I replaced them with slab joints.
   - The plants were bright striped balls; they are now hash-textured and dark.
   - The neon reflection was a solid orange pillar. It became thin dashes, then edge streaks plus ripple glints.
   - The scooter started as a 22 px sprite that read as a box. It is now parked nose-to-wall: a world-space side profile with a step-through gap and a warm rim from the sign above and behind it.
   - The puddles reflected the sky as grey domes, so the source is now z>12 only, at 2 steps darker.
   - `fx.vignette` drew a visible circular dither ring, so I replaced it with a world-space "near = darker" field.
   - The lamp was a round glow disc. It is now a small halo plus a downward cone, with the post and the far window frames repainted after the light pass so they stay silhouettes.
   - p99 was too low (0.60). Lit flats across the street and a 2-px neon tube (hot inner line) brought it to 0.679.
   - The bowl glyph read as a smiley, so it is now a bowl with chopsticks.
4. I lifted the mid values (ground-floor walls +1 step, ground beyond 5 m +1 step), which brought dark share from 86% to 83%.

### Measured, 16:9 crop (reference-study §2 night target in brackets)
| | value | target |
|---|---|---|
| L<0.25 / L<0.40 | 82.9% / 94.3% | ≥60% / ≥85% |
| L>0.75 | 0.02% | ≤1% |
| p05 / median / p99 | 0.100 / 0.159 / 0.679 | ~0.09 / 0.19 / 0.65–0.80 |
| colours ≥0.2% (total used) | 19 (25 base + cycle slots) | 20–30 |
| dominant 90° arc | 0.93 (h 226) | ≥0.80 |
| accent area / C / L / ΔL | 0.55% / 0.165 / 0.678 / +0.52 | 0.2–1% / 0.14–0.20 / 0.6–0.9 / ≥0.35 |
| accent vs dominant hue | 179° | >100° |
| light sources | 1 | 1 |
| C>0.12 / shadow C | 0.55% / 0.036 | ≤15% / 0.04–0.06 |
| moving px per frame | 2.5% (9:16: 3.1%) | <6% |
| loop seam | 0.000 | exact |
| MP4 | 294 KB, 8 s, 1920x1080 | ≤3 MB |

`studio.review` craft warnings that remain:
- orphans 2.7% (FAIL). These come from ordered-dither seams in the light fields, 1-px wires and rain. All are FX, but the checker counts them.
- values p95-p5 = 0.32. This is the low-key mood, and the reference night is similar.
- thumbnail std 0.09.
- banding 10.
- 19 colours (needs 20).

The text band (crop x100-220, y78-102) has an edge density of 0.98× the frame (target ≤0.3×), mean L 0.34 and p90 0.50. A one-point alley has converging detail at its centre, so centred lyrics would need a plate or the dark upper-left area.

## Proposals for shared code (lead / toolsmith)
- `studio/fx/persp.py`: the one-point world-rectangle rasteriser (`P`, `Scene.xplane/zplane/hplane/seg`, z-buffer + normals + world coords) and `point_field` (Lambert × 1/(1+(d/d0)²) from world positions). It would serve every street, interior or corridor scene.
- `fx.streaks(canvas, source_mask, ground_mask, axis_y, ...)`: neon/lamp wet-asphalt streaks with dashed edge tubes, ripple glints and a mirror core. `fx.reflection(dashes=...)` makes rails, not streaks.
- `fx.cycle.rain_ranges(canvas, paths, n, stride)`: builds one range per background colour automatically under a slot budget, which is the pattern used here.
- `review`: let `orphans` take an `fx_mask` (cycle slots, wires), so rain and wires do not fail the check.
