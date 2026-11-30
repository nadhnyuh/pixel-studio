# cloud-sea: revision log (Artist B)

## Targets used (sunset = reference-study §2 day column + cinematic-techniques §0/§5 sunset rows)
| Metric | Target | v1 16:9 | v1 9:16 |
|---|---|---|---|
| colours (≥0.2% area) | day 32-48 | 34 used / 30 | 35 / 30 |
| % L<0.25 | day 3-10% (T4 says the treeline is 15-20%: conflict, so I aimed at ~10) | 10.5 | 7.4 |
| L p05 / median / p99 | day .31/.62/.94; Ferrari sunset ≈ L .42 median, .86 p99 | .13 / .48 / .87 | .13 / .42 / .87 |
| floor | ≥ .10 (≥ .13 for big flats) | .131 | .131 |
| hue family (90° arc) | ≥ .80 | .91 (centre 318°) | .92 |
| accent area / C / L | .2-1% / .14-.20 / .6-.9 | .50% / .142 / .79 | same |
| accent − median L | ≥ +.35 | +.31 | +.37 |
| accent vs family | > 100° (near-complement) | 98° | 98° |
| % C>.12 | ≤ 15% | 0.5% | 0.5% |
| top-1% luma inside focal | ≥ 60% | 93% | 93% |
| motion per frame | < 6% | mean .67%, max 2.2% | mean .72%, max 1.7% |
| loop seam | exact | 0.000 | 0.000 |
| edge density: focal / text zone | ≥1.5x / ≤0.3x | 1.46x / 0.64x | 1.65x / 0.73x |
The accent is measured as pixels with h 20-110°, C ≥ .12 and L ≥ .6.

## Rounds
0. **Value thumbnail** (wip/01): 80x80 in 6 greys. Dark diagonal spur bottom-left, sun on the right third, big peak on the left. Moved the foreground clouds *in front of* the spur base so the 9:16 bottom is not ~25% black.
1. **Block-in** (wip/02 v1): reads, but the peak shading made vertical rectangles (Voronoi spines), the cloud sea was uniform fish-scales, the warm sun column ran to the bottom (accent 2.0%), and ridges had diagonal hatching. Fix: cone-owner faces (1-D distance transform from the ridge), flattened ellipse puffs with billow/stratus modulation, warm rims only on far rows near the sun (accent → 0.49%), hatching removed.
2. Peaks were too smooth/pyramidal, so I added `crags` (rock teeth/notches) plus `ribs` (fall-line couloirs). Snow caps showed comb teeth, so `snow_line` now uses a smoothed depth. The summit sat above the 16:9 crop, so I compressed the far range by 0.8. Tiny pines next to the traveller read as people and were removed. Added 3 cumulus towers with brighter rims, a rocky right ridge with pines, and high cirrus for the empty 9:16 top.
3. Colours went from 31 to 35 (2 sky bands, w0 rim, fp_rim alpenglow crest). Raised sun_rim L to .79 (accent−median from +.24 to +.31). Wisps first rendered as a vertical comb, so phase is now 1 px along x+3y with long runs.
4. studio.review failed orphans at 3.1%. Most of it was an artefact: cycle slots are distinct indices with the same colour, so frames are now folded back to base indices after cycling. Added `despeckle` on cloud strips and peaks: 0.26%, and review is OK (0 fail). Motion was 0.39% mean (reads as a still), so I raised the row ping-pong amplitudes to 1-6 px (far→near) and set wisp_far to period 48: 0.67%.

## Weak points still open (v1)
- The cloud sea mid-ground is still a fairly even texture of lozenges. The towers help, but there is no big, clearly designed cloud mass leading to the sun.
- Text zone: the sky band is quiet (edge 0.64x of the mean, not ≤0.3x) and mid-value (L .60). White lyrics need the sequence shadow. The frame centre (y .5) sits on the bright horizon, so centred lyrics would overlap the sun glow.
- Motion is subtle (0.7%/frame) and it is a ping-pong drift (the clouds sway back and forth over 8 s), not a one-way drift.
- The near spur is a large flat n0 mass with little internal structure, and the traveller is only 10 px.

## Proposals for studio (for the lead / toolsmith, not edited by me)
- `studio.review(kind='cinematic', preset='night'|'day'|'sunset')`: measure.py here implements the reference-study §2 numbers (hue-family arc, accent mask, plane L, text/focal edge ratio, motion %).
- review/orphan checks should fold cycle slots to base colours first (same hex = same colour). Otherwise every cycled pixel counts as an orphan.
- parts candidates: `cone_owner` + `peak_shading` (faces from a ridge line), `crags`, `ribs`, `snow_line`, `cloud_row` (flattened billow/stratus row with back-light rims), `quant_rows` (hard bands + 1 px stripes), `despeckle`.
- `export.derive_vertical` assumes a 16:9 master. Add a `square` mode (crop cols 70-249 of 320x320).

## v2: fix round after AD 5.5 / PX 6 critiques (studio.review kind='cinematic', mood='day')
- **Clouds as volumes:** the rim now covers only the ~120° top cap (ny<-0.5) and is 2 px on the sun-facing half. Added a ragged 3-4 px mid-tone band under the rim. Stratus puffs have no rim. Rim/glint runs without ≥2 px of body below are deleted (floating dashes). Far rows get rim + mid only. Orange glints exist only as rims on tops within ~24 px of the sun column.
- **Sun:** the outline ring is gone. Cream core, gold body, then a solid amber halo band (h 68, C .16, L .80). The sky glow is capped at L .79, so every ring is darker than the one inside it. Only one tapered streak crosses the lower disk. Accent: 0.56% / C .157 / +.354 / 110° from the family (v1: 87°, +.27).
- **Peaks:** lit faces down 2 steps (fp_lit .66→.56, snow .76→.62, shadow .46), 1 px peach rim (fp_rim) only on right-descending crest pixels. The whole range sits ~22 px lower (summit ~y 100). Faces now follow diagonal fall lines (lit = lit_col[x - 0.6*depth]), so there are no vertical blocks. Mid peaks are 2-3 colours (L .32-.42) and the wisps no longer cut through them; haze is only at the feet.
- **Sky:** the calm dark band runs to y 115 (L .30-.41) and warm bands start at y ≥118. Band edges are ragged (3-9 px runs, ±2 rows) with no stripe pattern. Cirrus is 2 streaks of tapered clumps with random gaps (no Morse dashes).
- **Text zone** master (110-250, 76-112): L .37, edge density 0.21x (v1 0.64x). The traveller stands on a raised pinnacle (feet at y 204) with a peach rim. The 9:16 has a dark anchor of pine tips at the bottom edge. Birds moved out of the text zone.
- **Motion:** triangle (constant-speed) ping-pong with phases staggered by 96/7 frames: pulse 2.6 (was 3.24). Periods 96 / 48 / 24.
- **review (16:9):** OK, 23 pass / 4 warn / 0 fail. The warnings that remain, with my reasons:
  - dark_share 11% (the raised pinnacle the AD asked for).
  - p99 .81 vs day .85: more bright area would compete with the sun, which was AD issue #1.
  - mood_colors 29 vs 32: monochrome dusk; adding hues would break the 0.95 family.
  - silhouette 2.98.
