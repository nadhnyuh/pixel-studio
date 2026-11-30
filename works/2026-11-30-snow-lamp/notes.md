# snow-lamp: revision log

## Process (v1)
1. **Value study** (`wip/value_study.py`, `wip/values_*.png`): flat value masses at 320x320, with the crop guides and the 16:9 text box drawn on. Dark sky (L .13–.24), snow plane .33 → .20, pool rings .45/.58/.72. Result: 68% of 16:9 pixels at L < .25, but p99 was only .58, so the pool had to be brighter and larger.
2. **Block-in b1–b2:** own palette (27 base colours, 30 with the violet shadow ramp) and the three-light model. The ambient cool ramp holds every value. The air halo, ground pool and object spill are warm ramp maps (LUT ladders) driven by `fx.apply_field`, and the fog band uses `fx.fog_layer`. Fixed the leopard-blob drift texture (replaced with long wind ridges in ground-plane coordinates), the dotted pole spill, and the barcode-looking foreground stalks (replaced with dry shrubs).
3. **b3–b5:** broke up the pool ellipse with drift shading and noise. Lit snow keeps warm colours only (the brown `hh` air tints were removed from the ground ladder). Halo radius 31, quad falloff. Tried a 1-step light cone and dropped it, because it showed only as a dither checker. Replaced it with a **lit-flake layer**: 110 extra flakes that are visible only inside the lamp's cone and halo, so the light volume is drawn by the snow itself.
4. **d1–d6:** moved the lamp from x 208 to x 200 so the pool fits better in the 9:16 crop. Lit flakes went from orange to cream/white (they read as embers when orange). Added the violet lee-side ramp (v0–v3) for drift shadows and footprints, and toned its hue/chroma down after it read as purple stripes. Made w3 more saturated so the accent area reaches 0.39% (it was 0.11%). The near trunks get a cool rim on the lamp side. Kept the sky strata out of the lyric band. Fog dither is set to soft .35 so no full-width checker strip remains.

## Measurements v1 (16:9 crop; full list in final/review.txt)
L<.25 74.5% · L<.40 95.5% · L>.75 0.32% · p05/med/p99 .10/.18/.66 · darkest .100 · colours 20 (≥0.2% area) of 30 used ·
accent 0.39%, C .124, L .77, +.59 over the median · hue family 0.96 · C>.12 0.4% · shadow chroma .041 ·
motion 1.05% px/frame (budget <6%) · loop seam 0 · MP4 0.59 MB. Text-zone edge density 0.35x the frame mean (target ≤0.3x); focal 1.27x (target ≥1.5x).
studio.review fails `values` (p95–p5 = .27) because its scene preset expects a day range. This is a deliberate night key; reference night scenes sit about the same.

## Known weak points (for the critique round)
- The pool still reads somewhat as an oval decal with a dithered fringe. It needs a less symmetric shape, for example light blocked by the bench and drifts, plus a brighter rim on drift crests.
- Some near-frame branches are awkward. Pruning out of the centre leaves vertical stubs on the right tree, and the snow on the near limbs is sparse.
- Colour clusters are at 20 (reference night median 24), and the focal edge density is low. The mid ground between the figure and the pool is plain.
- Placing text in 9:16: the default 0.43 H position lands on the halo. Put 9:16 lyrics at about y 80–110 (master) instead.

## Proposals for parts/fx (not done here, for the lead)
- `parts.trees.bare_tree(segments, snow caps, forbid-zone pruning)`: `grow_tree` + `tree_masks` in scene.py.
- `parts.weather.snow_chains(layers)`: seamless particle snow (chains spaced v*NF, sway as a function of y), with depth occlusion and halo recolouring, plus a "lit-only" layer driven by a light field.
- `fx.lut.ladder_lut(palette, k, dL, ladder)`: light by L target on an explicit colour ladder (`lit_lut` here). It is more predictable than `toward_lut` for a warm-on-cool pool.
- A `review` preset `cinematic-night` with the §2 numbers (the `measure()` function here).
