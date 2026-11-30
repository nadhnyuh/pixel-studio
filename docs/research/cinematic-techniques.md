# Cinematic Pixel Scenes: code-ready techniques

Researched 2026-11-30. Master format: **16:9, 320x180 native, x6 = 1920x1080**; 9:16 (180x320) is a derived export (section 12).
Builds on `recipes.md` (glow rings, god-ray basics, rain/snow sprites, reflections) and `pixel-art-craft.md` (ramps, dither, loop math, review table). Do not repeat those here.
Tags: **[F]** stated by a cited source. **[M]** measured by us from Mark Ferrari's colour-cycling scenes (Canvas Cycle data, 12 scenes at 640x480, 256 colours; we read cycle metadata and statistics only, no art was copied). **[S]** our starting default, to be tuned by eye.
Learn technique only. Never recreate a named artist's composition, motif set or palette.

## 0. What the masters' scenes measure like [M]
| Scene type (Ferrari) | Dominant-hue share (±45°, chroma-weighted) | Mean luma | Median luma | p99 luma | Brightest 1% px |
|---|---|---|---|---|---|
| Night x5 (harbour, jungle, castle, stream, marsh) | **0.92-0.96** | 0.02-0.06 | 0.00-0.04 | 0.13-0.44 | same blue/violet family, S 0.4-0.66 |
| Rain day / fog | 0.97 / 0.99 | 0.21 / 0.30 | 0.19 / 0.26 | 0.64 / 0.66 | desaturated (S 0.18-0.25), so contrast is compressed |
| Sunset sea | 0.61 (violet, 285°) | 0.30 | 0.30 | 0.82 | **warm 43°, S 0.55**: the accent lives only in the brightest pixels |
| Clear day sea / waterfall | 0.88 / 0.46 | 0.47 / 0.24 | | 0.94 | near-white highlights |
(luma = 0.2126R+0.7152G+0.0722B on sRGB 0..1)
- Takeaways: (1) a moody scene is **one hue family for ~90%+ of chroma**. (2) Night is darker than you think: half the frame sits under luma 0.04. (3) The accent is a *small* set of the brightest pixels in a contrasting hue. (4) Fog and rain compress the whole value range into the middle (p99 ≈ 0.65).
- Ferrari used 183-249 colours per scene, and 60-119 of the 256 entries belonged to cycling ranges. Toyoi (1041uuu) moved from a 32-colour cap to 128 colours for depth [F]. Our "16-32 colours" rule (craft §1.1) fits clean cozy pieces. For cinematic scenes we propose **32-64 base colours plus cycle slots** [S]. The lead should decide this.
- Video caveat [S]: H.264 crushes near-black into blocks. Keep the scene floor at luma ≥ 0.03, put large flat areas at ≥ 0.05, and check the decoded MP4.

## 1. Three-light model (ambient / key / accent)
Paint *material + ramp level*, then light by **adding ramp steps**, never alpha [S, generalises recipes §8]:
```
level = base_level[material]                     # 0 = darkest in that material's ramp
      + key_steps   * lit_by_key(px)             # 0/1 by facing (top/side faces toward moon/sun)
      + sum(ring_steps(dist(px, lamp_i)))        # accent: 3,2,1 steps at r<=0.3R, <=0.6R, <=R
idx = ramp[material][clamp(level)]               # then dither 2px at ring seams (light.glow soft=2)
```
- **Ambient** = the dominant hue. Shadow ramps of every material are hue-shifted toward it, and it owns ≥85% of chroma [M, section 0]. Night ambient: indigo/blue 220-260°. Sunset ambient: violet-magenta 280-320°. Fog: desaturated teal-grey.
- **Key** = one directional source (moon, low sun, sky glow). It gives a 1-step lift on the faces that point at it and nothing else. At night the key is weak: the lit/unlit difference is ≤ 1 step.
- **Accent** = 1 local source (lamp, window, neon) in the complementary-ish hue, ≥ 90° from ambient (warm amber 35-50° against blue). It holds the scene's brightest 0.5-2% of pixels [M: p99 → p100 band]. Two accents are allowed only in neon scenes (magenta + cyan), and one of the two must cover less than 1/3 of the other's area [S].
- Colour constancy [F]: the same hex can read as different object colours depending on the light. Pick absolute colours from light colour + local colour, not by symbol ("snow = white"). Under a warm key the shadows read cooler, and the reverse holds too. Grey reads as the complement of its surroundings.
- Weight split [F]: one main colour carries the largest area, a secondary colour the rest, and high-contrast accents roughly 10-20% at most. Our measured "accent" (top 1% luma) is far smaller. Use 10-20% for the whole accent *family*, including its halo rings.
- Light sources are the only soft things [F, Toyoi]: draw bulbs and street lamps *with* AA (round, glowing), even when the rest of the piece has no AA.
- City at night [F, Slynyrd 42]: light comes from street level. Building faces get a vertical gradient: warm and lit near the street, cooler and darker going up, merging into the sky. Downward-facing surfaces (eaves, balconies) catch the warm street ambient in a desaturated warm.

## 2. Light pools, god rays, volumetric fog
- **Lamp pool** [S]: lamp head at height H above ground. Floor pool = flat ellipse at the pole base, rx = 0.9-1.2*H, ry = rx/4 to rx/5 (eye-level view), 3 rings (+3/+2/+1 steps). Snow and wet ground take +1 extra step in the inner ring. Pole: 1-2 px, with a rim of the lamp colour on the lamp-facing side for the top 30% of the pole.
- **Halo in air**: in clear air the halo radius is 4-6x the bulb. In fog or snow it is 8-12x, and the outer ring is 1 step above the fog colour only [S]. Snowflakes and rain inside the halo take the accent hue (bright); outside it they take the ambient hue (dim). Recolour particles by a halo mask.
- **God rays / light shafts** [S, extends recipes §8]: angular mask from the source at (sx, sy): `a = atan2(y-sy, x-sx)`, `ray = noise1d(a*K + phase) > thr` with K = 12-20 shafts per π and thr = 0.55-0.7. Intensity is 1 step only and fades with distance by ordered dither 75→50→25% over the last 30%. Shafts are only visible *inside a volume* (a fog band, dust, an interior with a window) and only where an occluder breaks the light (window bars, leaves, a cliff edge), so cut them with the occluder's shadow mask. Animate the shafts by moving `phase` through one full period per loop, or keep them static and move 6-15 dust motes (1 px, accent hue, lissajous paths, section 9).
- **Volumetric fog**: per depth plane d in 0..1, `f = 1 - exp(-k*d)` with k = 1.5-3, quantised to 3-4 levels; mix toward the fog colour, then map to the palette. Add 1-3 horizontal fog *bands* between planes: height 6-14 px, top edge a sine of amplitude 1-2 px and wavelength 40-80 px, edges dithered over 2 rows. Scroll them 1 px every 8-16 frames (ping-pong or wrap). Lights embedded in fog brighten the band locally (section 1 rings, applied to the fog colour).
- Fog can hold more colours than the rest of the scene [F, Shadowglass interview]. Give fog its own 4-6 step ramp.

## 3. Rim light and silhouettes
- Back-lit object (against the sunset, the moon or a lamp behind it): body = darkest ambient ramp step (1 or 2 colours), rim = 1 px on the edges facing the light, in the accent or sky-glow colour [F: rim = bright edge from a dimmer back light].
- Code [S]: `m` = object mask, `(dx, dy)` = unit step toward the light. `rim = m & ~shift(m, dx, dy)` (and `& ~shift(m, 2dx, 2dy)` for a 2 px rim on large forms). Restrict it to edges where the background behind is brighter than the body. Skip it on the ground-contact edge.
- Silhouette stacks read as depth only if each layer is a separate value: the nearest layer is darkest at night (luma ≤ 0.03) and each farther layer is +0.02-0.04 lighter and closer to the sky colour [M+S].

## 4. Reflections on wet ground and water
- Mirror line `yg`. The reflected row `yg + k` samples the source row `yg - k` (k ≥ 1). Wobble: `dx = round(A*sin(2π(k/λ + t/T)))` with A = 1, λ = 6-10 rows, and T dividing the loop. Darken by 1-2 steps and pull 30-50% toward the ground colour [S, extends recipes §4].
- **Wet asphalt is not a mirror** [S]: only sources in the top 10-15% of luma reflect. Their reflections stretch *vertically* into streaks 2-4x the source height, with width = source width, broken into dashes (2 rows on, 1 off, gaps longer further from the source). Everything else is ground colour plus a faint 1-step sky sheen on the far half.
- Puddles = masks (flattened ellipses with ry ≈ rx/5) where the full mirror applies. A rim of 1 px brighter ground colour on the far edge.
- Rain on puddles [F, BudgetPixel]: shift alternate reflection rows ±1 px on frames 2 and 4 of a 4-frame cycle. Splash: a 2 px line, then a hollow ring 4x1, then 2 dots, then gone.
- Water shimmer by colour cycling (section 8). Ferrari's night harbour water is an 8-entry *symmetric* ramp (dark→+2 steps→dark, an RGB swing of about ±16), so it shimmers without flashing [M].

## 5. Depth by value and saturation at 320x180
Target mean luma and saturation per plane [S, calibrated to section 0]. Each farther plane = Slynyrd's "saturation -20, contrast -15, brightness +15" step [F, Slynyrd 63].
| Plane (y band at 320x180) | Night (blue) | Sunset | Fog / rain |
|---|---|---|---|
| Sky top / horizon glow | 0.04 / 0.12-0.20 | 0.35 / 0.75-0.85 | 0.45 / 0.60 |
| Far range (1-2 colours, almost flat) | 0.10 | 0.45, violet | 0.55 |
| Mid (2-3 colours) | 0.06 | 0.28 | 0.42 |
| Near (3-4 colours, detail) | 0.04 | 0.14 | 0.30 |
| Foreground frame (silhouette) | 0.02-0.03 | 0.05 | 0.18 |
| Accent light core | 0.85-1.0 | 0.95 (sun) | 0.80 |
- Require ≥ 4 planes whose mean luma differs by ≥ 0.02 at night or ≥ 0.06 by day, with saturation rising toward the viewer. Exception: the accent light, whose saturation peaks at its halo, not its core.
- Detail density follows depth: far = shape only, mid = 1-2 px texture, near = full clusters (grass rule, craft §2.1).

## 6. Dense but readable detail
- Paint quiet → busy: big value masses first (squint test at 1/4 size), texture last and only inside a mass's own ramp (texture may differ by ±1 step, never ±2) [S].
- Cluster stamps [S]: foliage = 3x3-5x4 blobs, 2 shades, stamped with a seed and flips, about 60% coverage of the crown. Brick = 6x3 or 4x2 courses offset by half; draw mortar only on the lit side and only 1 step darker. Leave 30-50% of a wall untextured. Clouds = overlapping circles r = 4-16 (recipes §1).
- Busy/quiet ratio [S]: edge density (fraction of px whose colour differs from the right or bottom neighbour) should be ≥ 1.5x the frame mean in the focal region and ≤ 0.3x in the text zone.
- Mark Ferrari's "clown colours" [F]: a 1 px edge line of 2 special palette entries on leaves or reflections, filled from a moving gradient of leaf-matching and background-matching colours, makes the edge sway with no redrawing. Offset the phases so parts never sway in unison.

## 7. Cloud seas, mountains, city and neon
- **Cloud sea** [S]: 4-6 rows of cumulus *tops* (half-discs r = 6-20, larger and lower toward the viewer, row spacing growing 1.3x). Per row: top rim 1 px = key colour (warm at sunset), body = mid, and a 2-3 px shade band at the base that overlaps the next row's top, which gives the separation. Far rows: 2 colours, low contrast, tinted toward the sky. Peaks pierce the sea: the ridge line splits the lit and dark faces, with 2-colour snow caps. Add a 1-2 px haze line where the peaks meet the clouds. Motion: each row scrolls at 1 px per 24/16/12/8 frames (far→near) or ping-pongs ±2-4 px.
- **Mountain ranges**: midpoint-displacement ridge (roughness 0.5-0.6) per layer, 3-5 layers following the section 5 table. Ridges need one dominant peak and asymmetric slopes. The nearest range is the only one with rock texture.
- **City at low res**: windows 1x1 or 2x1 on a 3-4 px grid, 15-35% lit, warm:cool (TV-blue) ≈ 3:1, lit fraction falling with height. Skyline: dense overlapping blocks or a few towers over a blocky mass [F, Slynyrd 14], with clouds behind for organic contrast [F]. Build modular storey blocks and stack them [F, Slynyrd 42].
- **Neon sign** [S]: tube = 1 px of the hue's top step, or 2 px (core near-white + hue) for big signs. The wall halo is 1 ring at +2 steps and 1 at +1, tinted to the hue. Its wet-ground reflection follows section 4. Glyphs 3-7 px tall, made-up words or abstract shapes, no brands (ipguard). Flicker: one sign per scene goes off for 2-3 frames at 2 fixed frame indices per loop. Never let the whole sign pulse.

## 8. Colour cycling (palette-index animation)
Principle [F, Ferrari Q&A]: pixels never move, only the colours rotate along a run of palette entries. Mix cycle lengths and speeds, because identical lengths and speeds produce a "pulsing flash". Ordered dither suits smooth cycling gradients. Error diffusion suits foam only. Random dither is too chaotic. Rain and snow trails are paths of colours *matched to the background*, carrying one contrasting dot.
Measured cycle designs [M] (Canvas Cycle engine: steps/s = rate/280; ranges are 5-16 entries; 6-16 ranges per scene; 7-31% of pixels cycle):
| Effect | Entries | Profile inside the range | Speed |
|---|---|---|---|
| Snow | 10 | 9 x background colour + 1 x flake colour; **one range per background value band** (6 bands), all with the same length and rate | 17.5 steps/s |
| Rain streak | 5 | `[bg, bg, bg+1, bg+2, bg]`: a dim comet, only 1-2 steps above the background; 3-4 ranges for different backgrounds | 16.6-17.5 steps/s |
| Waterfall | 7 per band, 6 bands from dark to light | uneven ramp `[mid, darkest, dark, mid, light, lightest, light]` | 10 steps/s (period 0.7 s); spray 5.5-8 |
| Calm night water | 8 | symmetric dark → +2 → dark | 11-17.5 |
| Sea (day) | 16 | noisy light ramp with 2 white entries | 4.4-6 steps/s (period 2.4-3.7 s) |
At 12 art-fps our ceiling is 12 steps/s (1 step per frame). Map Ferrari's fast cycles (rain, snow) to 1 step per frame, and medium/slow ones to 1 step per 2-3 frames.
**Loop rule**: with loop length L frames and 1 step every q frames, the range length n must divide L/q. For L = 96: q = 1 → n in {4, 6, 8, 12, 16}; q = 2 → n in {4, 6, 8, 12, 16}; q = 3 → n in {4, 8, 16}. For L = 120: q = 1 → n in {5, 6, 8, 10, 12, 15}; q = 2 → n in {5, 6, 10, 12, 15}. Choose L = 120 when you need ranges of 5 and 10 (rain, snow).
**Implementation for our Canvas** (tested against `studio/` 2026-11-30: 96 frames, seam exact, no new colours):
```python
def add_cycles(pal, ramps):          # ramps: {"fall": [hex, ...]}; duplicate hexes are OK
    colors, names, slots = list(pal.colors), list(pal.names), {}
    for key, hexes in ramps.items():
        lo = len(colors); colors += hexes
        names += [f"{key}_c{i}" for i in range(len(hexes))]
        slots[key] = (lo, len(colors) - 1)
    assert len(colors) <= 255                       # 255 = TRANSPARENT
    return Palette(pal.name + "+cyc", colors, names, pal.meta), slots

def cycle_lut(slots, frame, speed):                 # speed: {"fall": (q_frames_per_step, +1|-1)}
    lut = np.arange(256, dtype=np.uint8)
    for key, (lo, hi) in slots.items():
        n = hi - lo + 1; q, d = speed[key]
        k = (frame // q) * d % n; i = np.arange(n)
        lut[lo + i] = lo + (i - k) % n              # pixel at slot i shows colour of slot i-k
    return lut

# paint: each cycling pixel stores its PHASE as a slot index, e.g. waterfall scrolls down:
c.data[ys, xs] = lo + (ys + jitter[xs]) % n         # jitter 0..2 per column breaks banding
# render: out = c.copy(); out.data = cycle_lut(slots, round(t*12), speed)[c.data]
```
- Slots go **after** the base palette, so base indices never change. Do every nearest-colour remap (glow, grade, fog) with the *base* palette's `nearest`, or pass `candidates` without slots. Otherwise a mixed colour can land in a slot and start cycling by accident.
- Phase painting: a rain streak is a diagonal path whose pixel s gets slot `s % n`. Snow is a vertical path with x-wobble. Water uses `(x*3 + y*5 + noise) % n`. Stars use 3-4 ranges of different n (e.g. 6, 8, 12) so they twinkle out of sync.
- Time of day by **palette swap** [F, Ferrari: one index map shown through different palettes; 1 image → 9 palettes]: keep `c.data`, build `Palette(name, colors_dusk/colors_night, same names)`. This gives three posts from one scene. Fade by mapping in OKLab per frame to the *target* palette, never with off-palette blends (Huckaby's BlendShift interpolates RGB, which breaks our palette rule).
- Reserve slot rows for effects that never co-occur (stars vs rain) [F].

## 9. Particles and ambient loops (beyond recipes §9)
- Many small independent movers spread over the whole canvas make "time passing" [F, Toyoi]. Move the background and keep the foreground still (cinemagraph) [F]. Mix periods that are multiples of 3 and of 4 so the loop is hard to spot [F]. For L = 120 use periods {24, 30, 40, 60}. Never give all elements the same period.
- Fireflies [S]: 8-20 dots on lissajous paths `x = x0 + Ax*sin(2π(a*t/L + φ))`, `y = y0 + Ay*sin(2π(b*t/L + ψ))` with integer a, b in {1, 2, 3} (closes the loop), Ax 6-20, Ay 3-8. Blink: on for 12-30 frames, then a 2-frame fade (core → halo colour). Core 1 px accent, 4-neighbour halo +1 step. Keep 30-60% lit at any time.
- Snow at depth [S]: 3 layers. Far: 1 px, 1 px per 2-3 frames. Mid: 1 px, 1 px/frame. Near: 2x2, 2 px/frame, ±1 px sway, period 8-12 frames. Count ≈ 60/40/12 per 320x180. Near flakes may blur through the lamp halo in the accent colour.
- Stars [S]: 300-600 per 320x180 sky in 3 tiers (70% 1 px dim, 25% 1 px bright, 5% cross 3x3). A milky-way band = diagonal noise mask, 25-40 px wide, +1 step with dust clusters. Twinkle via section 8 ranges.
- Motion budget [M]: 5-30% of pixels change per frame. Under 3% reads as a still image, and over 40% reads as noise.

## 10. Parallax camera drift
- Subtle drift for lyric edits [S]: ping-pong `offset_i = round(A_i * sin(2π t / L))` (eases at the ends, seamless), with A = 0 (sky), 1 (far range), 2-3 (mid), 5-8 px (near) over L = 96-120. Paint each layer 2*A_i px wider than the frame.
- Continuous pan: per-layer speeds like Slynyrd's 4/3/2/1/0.5/0 px per frame, near to sky [F, Slynyrd 63]. A tile width W must satisfy speed*L = k*W. Drop in a landmark every 1-2 screen widths [F]. For moody clips keep the near layer ≤ 1 px/frame [S].
- Never move the focal light relative to its own pool or reflection: they belong to one layer.

## 11. Composition templates, 16:9 (320x180) first
All templates: text band either top (y 10-44) or lower third (y 138-170). It must be the quietest zone (section 6 ratio). The focal accent sits on a third line: x ≈ 107 or 213, y ≈ 60 or 120.
1. **Lamp in a snowy park (night)**: horizon y = 112-120. Lamp at x = 213, head y = 52, pool ellipse at (213, 150), rx 44, ry 9. Bench or a small figure silhouette inside the pool edge. Bare-tree silhouettes frame x 0-50 and x 290-320, nearest = darkest. Snow 3 layers, flakes in the accent colour inside the halo. Sky: 2 bands plus sparse stars in the top 25%.
2. **Neon rain alley**: one-point perspective, VP (176, 92), slightly off centre. Walls converge, sign sizes fall with depth (12 → 4 px), the deepest point is the brightest fog glow. Wet ground y 128-180 with section 4 streaks. One magenta and one cyan family, dominant ambient indigo.
3. **Sunset over a cloud sea**: horizon y = 78 (43%). Sun r = 9-12 at x = 200, lower rim touching the cloud sea. Peaks pierce at x ≈ 60 (tall) and 250 (low). Cloud-sea rows y 84-180. Sky bands violet → rose → amber toward the sun. The warm accent appears only in the sun, the cloud rims and the peak edges facing the sun.
4. **Cozy interior at night**: window = frame-in-frame on the right third (x 200-280, y 30-110) with moon and cool city or snow. Warm lamp at x ≈ 80, pool on desk and wall. Room ambient = the warm family. The window's cool light is the accent: a 1-step blue patch on the floor. The foreground desk edge is cut by the bottom frame.
5. **Starry field**: horizon y = 136 (75%). Milky way diagonal from bottom-left to top-right through (213, 40). One tree or figure silhouette at x = 107 rising above the horizon by 30-40 px with a rim from sky glow. Fireflies in the grass y 140-180.
- **Derived 9:16** [S]: (a) Preferred: scenes are code, so re-run the layout at 180x320 from anchors written as fractions (horizon %, focal at 1/3). (b) Fast: centre-crop a 101x180 column (x 110-210) and upscale. This only works if templates keep the focal and its pool inside that column. Template 1 fails this (lamp at x 213), so use (a) for it. (c) "Band" layout: the 320x180 frame at x3 = 960x540 centred in 1080x1920, with lyrics above and below, as in many lyric edits. Must stay inside `SAFE_BOX`.

## 12. Level ladder: amateur → good → master (with automatable checks)
| Aspect | Amateur | Good | Master | Check (1x frame, numpy) |
|---|---|---|---|---|
| Mood / hue | many saturated hues, "colouring book" | one ambient family | ≥ 90% chroma in one family, accent ≥ 90° away, confined to lights | chroma-weighted hue histogram: share(±45°) ≥ 0.85 (night ≥ 0.90); top-1% luma pixels' hue ≥ 90° from dominant (lit scenes) |
| Value key | mid-grey everything | dark night / bright day | the key matches the mood (night median ≤ 0.08), with 1 bright focal | median/p99 luma inside section 5 ranges; ≥ 60% of the top-1% luma px inside the focal bbox |
| Depth | flat, same contrast everywhere | 3 planes | 4-6 planes, contrast and saturation rise toward the viewer, fog between planes | per-plane mask means: luma monotonic, Δ ≥ 0.02 (night); saturation monotonic |
| Light logic | glow = white blob | rings, pool | pool + halo + rim + reflection all agree in hue and position | rim px only on the light side (dot(normal, light) > 0); the reflection streak's x matches its source ±1 px |
| Detail | noise or emptiness | clusters | dense focal, quiet text zone, textures inside ramps | edge density focal ≥ 1.5x mean, text zone ≤ 0.3x; orphans < 0.5% outside FX masks |
| Motion | everything pulses together, or nothing moves | 1-2 loops | many small movers, mixed periods (3s and 4s), background moves, foreground still | changed px per frame 5-30%; ≥ 3 distinct periods; no frame where > 50% of animated px change together; `loop_seam_score` exact |
| Video-safety | crushed blacks, shimmering dither | | floor ≥ 0.03, dither only static | decoded-MP4 PSNR > 38 dB (craft §6 #15); dark-area block check |
- Use the table as a review gate: a piece must be "good" on every row and "master" on mood, value key and light logic before it is posted [S].

## 13. Gaps and blocked hosts
- No text interviews were found that describe technique for Waneella, Kirokaze, Valenberg or Octavi Navarro. Their process lives in timelapses and Patreon or video posts, which we did not watch. medium.com (the Retronator profile of Waneella) returned 403. The GitHub API was not enabled for the canvascycle repo, so we read the same LGPL source from effectgames.com instead. We did not watch Ferrari's GDC 2016 video or read its slides. The GDC facts here come from the session listing and secondhand notes only.

Sources:
- https://gdcvault.com/play/1023586/8-Bit-8-Bitish-Graphics (Ferrari GDC 2016 listing; video https://www.youtube.com/watch?v=aMcJ1Jvtef0, not watched)
- http://www.effectgames.com/effect/article-Q_A_with_Mark_J_Ferrari.html
- https://www.effectgames.com/effect/article-Old_School_Color_Cycling_with_HTML5.html
- https://www.effectgames.com/demos/canvascycle/ (palette.js engine LGPL-3.0; scenes V08AM, V08PM, V08RAIN, V15, V16RAIN, V19AURA, V26SNOW, V28, V29, V29PM, V02, V05HAUNT measured for section 0 and section 8)
- https://www.cgmagonline.com/articles/an-interview-with-pixel-artist-extraordinaire-mark-ferrari
- https://www.scitepress.org/Papers/2024/124325/124325.pdf (automated palette cycling, cites Ferrari's fixed index map + palette swaps)
- https://www.pixivision.net/en/a/2686 (Yuuta Toyoi / 1041uuu interview)
- https://www.slynyrd.com/blog/2023/1/30/pixelblog-42-cyberpunk-pixel-art
- https://www.slynyrd.com/blog/2019/2/23/pixelblog-14-cityscapes
- https://www.slynyrd.com/blog/2026/7/26/pixelblog-63-horizontal-shmup
- https://www.slynyrd.com/blog/2018/6/15/pixelblog-6-light-and-shadow
- https://www.slynyrd.com/blog/2019/6/18/pixelblog-18-age-of-flight
- https://pixelparmesan.com/color-theory-for-pixel-artists-its-all-relative/
- https://80.lv/articles/interview-how-project-shadowglass-creates-its-impossible-fully-3d-pixel-art-look
- https://budgetpixel.com/blog/how-to-animate-pixel-art-rain-and-reflections-in-4-frames
- https://theinspirationgrid.com/animated-pixel-art-creations-by-kirokaze (profile only)
- https://boingboing.net/2020/10/20/waneellas-fantasy-tokyo-street-scenes.html (profile only)
- https://dribbble.com/stories/2016/05/03/timeout-with-octavi-navarro (profile only)
- https://medium.com/retronator-magazine/the-mysterious-world-of-waneella-281d5b52a68 (403, not read)

## Quyết định của trưởng nhóm (2026-11-30)
- Cảnh `cinematic` (16:9, 320×180): **32–64 màu nền + ô colour-cycling** được phép; luật "≤16 màu/cảnh" trong `pixel-art-craft.md` chỉ áp cho sprite, icon và cảnh `scene` thường.
- Mọi phép pha màu (glow/grade/fog) phải `nearest` trên bảng màu gốc **trừ các ô cycling**.
