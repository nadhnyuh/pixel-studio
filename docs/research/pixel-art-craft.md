# Pixel Art Craft: Field Guide for a Code-Drawing Agent

Researched 2026-11-29 (web sources listed at the end). Rules are written so code can apply them.
Tags: **[src]** = stated by a cited source; **[eng]** = our own engineering inference, not yet tested on real output.
Target: TikTok 180x320 canvas, 6x nearest -> 1080x1920; asset packs at 32/64 px.

---

## 1. Craft fundamentals

### 1.1 Palette size
- A scene works with **<=16 colors** total. Slynyrd's 192x144 landscapes use 15 and get there by reusing colors across layers (sky color reused for far mountains and their shadows). [src]
- Use 8 colors for tiny sprites, 16 for a character ramp + environment ramp + accent, and 32 at most for a full TikTok scene with characters. [src: palette-tool guidance; 32 cap = eng]
- Asset packs: ship each pack with one palette (16-32) and quantize every sprite to it, so the sprites match each other.

### 1.2 Hue-shifted ramps (generate in code)
- Use **3-5 shades per material ramp in a scene**. Slynyrd's 9-swatch master ramps are a library to pick from. [src + eng]
- Shift hue by **up to ~20 deg per step**, with light steps toward yellow/warm and dark steps toward blue/purple. A "straight ramp" (value-only) is the classic beginner mistake. [src]
- Brightness rises steadily, never starts at 0 unless black is wanted, and takes smaller steps near 100%. [src]
- Saturation peaks mid-ramp and never hits 0 or 100%. Dark shades can stay saturated. Avoid colors that are both highly saturated and very bright. [src]
- Never make ramp ends by mixing in pure black or white. [src: androidarts]
- Do not use long ramps of full-saturation color. Keep a saturated accent in proportion to how often it appears. [src]
- Generating ramps in OKLCh [eng]: base color (L0, C0, h0). For step i in -2..+2: `L = L0 + 0.12*i`, `C = C0*(1 - 0.15*|i|)`, and `h = h0 + 15deg*i`, rotating toward ~90deg (yellow) for lights and ~265deg (blue) for darks. Clamp to the sRGB gamut and check that adjacent shades differ by at least dL >= 0.06.
- Neutrals: duplicate the mid ramp and desaturate it. Outdoor shadow grays lean cool and light grays lean warm. [src]

### 1.3 Readability and silhouette
- The design has to read as a **solid black silhouette at 1x**. Simplify into chunky, symbolic shapes and drop details that cannot survive at the target size. [src]
- Limit high contrast to the points of interest. Contrast attracts the eye, so do not spend it on background. [src]
- Color-code tiny sprites (each part its own sub-ramp) so the parts stay distinguishable. [src]
- Any two touching colors must be distinguishable at 1x. If they merge, change one or separate them with a darker line. [src: Lospec]
- Pixel art exaggerates key features such as eyes and faces. PIA notes that facial features in good pixel portraits "are no longer proportional". [src]

### 1.4 Clusters, orphans, jaggies, lines
- Group detail into clusters and avoid stray single pixels ("orphans") except for deliberate texture such as stars, sparkles or grass tips. Make each pixel do double duty, for example as texture and shading at once. [src]
- **1-px lines**: connect diagonally only (no L-elbows; this is Aseprite's "pixel-perfect" rule). [src: Lospec]
- **Straight slopes**: all segments the same length (1:1, 2:1, 3:1 ...). Mixed lengths look bumpy. [src]
- **Curves**: segment lengths change monotonically, longest at the top/bottom/left/right tangents. Use 5,2,2,1,1 and not 5,2,1,2,1. Patterns like 1,1,2,3 or 2,1,2 are fine. [src]
- Jaggy = an unintended step that breaks the monotonic sequence. Fix it by re-running the segment sequence. [src]
- Break the diagonal rule only on purpose, at corners, to make a point. [src]

### 1.5 Outlines and selective outline (selout)
- An outline is **darker than both the object and the background behind it**. [src]
- Selout: shadow side uses the darkest shade or black. Lit side uses a lighter shade of the adjacent interior color that still separates the object from the background. Aim for even contrast all the way around. [src]
- Code rule [eng]: `outline_px = ramp[max(0, idx(interior_neighbor) - 2)]`, and use `ramp[0]` or black on the side away from the light. Switch to dark outlines when the background is dark.
- Omit the outline where the object touches the ground or a held item, otherwise it floats. Do not draw outlines around outlines (except FX). [src]
- Use internal lines only where contrast is weak, one shade darker than the region. Darker lines read as thicker. Fade line ends toward lighter colors at joints. [src]
- Black internal lines gray out neighbors and waste pixels, so prefer color contrast. [src]

### 1.6 Manual anti-aliasing (AA)
- Choose the AA pixel's **value** by how much of the cell the ideal line would cover (about half coverage -> halfway value). Do not average hues straight through, since complements go muddy; reuse an existing palette color. [src]
- The longer the segment, the longer the AA run. Usually 1 intermediate shade is enough, and long shallow segments may stack 2. [src]
- **Skip AA** on outer edges of sprites that will sit on unknown backgrounds (asset packs!), on small sprites (it reads as noise), and wherever the form reads without it. [src]
- Code rule [eng]: AA is only allowed at the ends of segments with length >= 3 and must use colors already in the palette.

### 1.7 Dithering
- Usually unnecessary in modern work. Do not use it to "add texture" (it adds noise), on small or animated sprites, on character outlines, or on surfaces that should look smooth. [src]
- It is good for big **sky/haze gradients** and for 1-bit or very low-color work. Never dither more than 2 colors at once. [src]
- A gradient goes in about 5 density stages: A solid -> sparse -> 50% checker -> dense -> B solid. Higher contrast between A and B needs more steps (or a middle color). [src]
- Bayer 4x4 (thresholds/16): `[[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]`. Pixel = B if `t > M[y%4][x%4]/16` else A. [src: Wikipedia ordered dithering]
- TikTok re-encodes H.264, and fine checkerboards shimmer or go mushy in the video. On video, limit dithering to static sky bands and use 6x blocks (even size, aligned to 4:2:0 chroma). [eng, verify]

### 1.8 Light, shading, banding
- Use **one light source** for the whole scene. Front-top-side light describes form best. Add cast shadows under objects for depth. [src]
- **Pillow shading** (shading that follows the outline concentrically, away from the light) flattens volume. Forbid it. [src]
- **Banding** happens when adjacent runs of two colors end at the same pixel offset, making parallel staircases. It draws the eye. Fix it by staggering run ends, putting the band edge at the shadow terminator, compressing the value change, or breaking it into clumps. [src]
- Use only a few highlight pixels on sweet spots. Long highlight ramps are reserved for metal/chrome. [src]
- Workflow: start from local (flat) colors, then shift hue toward the light color for lit areas and toward the sky/ambient color for shade. [src]

---

## 2. Vertical 9:16 landscape composition

### 2.1 Layers (back to front)
1. Sky gradient: 3-5 horizontal bands with a linear/streak texture or sparse dither on the band edges. [src]
2. Far clouds, merged into the sky with low contrast. [src]
3. Far mountains/hills: lighter, less saturated, hue shifted toward the sky color. Reuse a sky color. Add a haze band at their base. [src]
4. Mid hills/tree line, then near clouds (most contrast and detail of all clouds). [src]
5. Mid ground: fields, a house, a road. **Focal point goes here.**
6. Foreground: grass and flowers in the highest saturation and contrast, often cut by the frame edge to frame the view.
- Atmospheric perspective per receding plane [src]: saturation goes down, lightness goes up, hue moves toward the sky color, and the plane gets fewer colors and less detail. Objects nearer the horizon line read as farther.
- Grass detail by depth [src]: near plane has visible single-px vertical blades. The next plane has 1-2 px tall clusters max. Far planes have no individual blades.
- Depth needs at least 3 cues: overlap, size, atmospheric color, vertical position. [src: freegamesprites; eng]

### 2.2 Vertical framing on a 180x320 canvas
- Safe zones from TikTok UI estimates, converted /6 [src, unofficial]: top ~18 px, bottom 53-80 px (caption/sound), right ~20-24 px (buttons), left ~10 px. **Keep the focal point and all text inside x 10-156, y 18-240.**
- Horizon at roughly 55-65% height leaves a tall sky for clouds and motion, and the bottom band (UI-covered) is the foreground grass. [eng]
- One focal point (house, tree, character, train) sits near a third line and holds the highest value contrast and the only saturated accent. Everything else stays quieter. [src principle + eng placement]
- Use a vertical lead-in such as a road, river or power-line poles running from the bottom foreground toward the focal point.

### 2.3 "Cozy anime countryside" look (generic, no studio IP)
- Palette mood [src+eng]: summer-day blue sky (cyan-leaning, light at horizon), towering white cumulus with cool lavender-blue shadows, saturated yellow-greens for fields, warm cream for highlights. No pure black anywhere. The darkest values are deep blue-green.
- Big cumulus clouds: flat-bottomed and stacked, lit from the top. Use 3 values (light, mid, cool shadow) plus one rim/AA shade. Vary the cloud shapes. [src: Slynyrd 11/62]
- Props: wooden utility poles and wires, a small rural house or shrine-like gate silhouette, a bus stop, a bicycle, a vending machine, rice paddies reflecting the sky, sunflowers. These are motifs, not characters.
- Light: late afternoon warmth (golden hour) or bright noon with short cast shadows. Pick one per scene and keep it across the loop.
- Mood comes from lighting. Blue sky reads energetic/relaxed, dawn reads contemplative, sunset reads romantic. [src]

---

## 3. Animation loops

### 3.1 Timing
- Pixel animation commonly runs at **~8-12 fps** ("on twos"). Use per-frame holds rather than more frames. [src]
- An 8-frame cycle runs at 80 ms/frame and a 4-frame cycle at 160 ms/frame to keep the same energy. Six-frame runs suit most cases. [src: Slynyrd 8]
- The motion must already read from the key poses alone. Too many in-betweens look sluggish. One stray pixel is obvious in a loop, so check every frame. [src]
- Delivery fps [eng]: 12 art-fps -> encode at **24 fps** (each frame x2), or 10/15 art-fps -> **30 fps**. Do not put 12 art-fps into a 30 fps container (uneven 2.5 holds = judder).

### 3.2 Seamless loop math
- Loop length **L** (frames) must be divisible by every element's period. Choose an L with many divisors: **L = 96** (8 s @12) or **L = 120** (10 s @12, divisors 1-6,8,10,12,15,20,24,30,40,60). [src principle: Slynyrd 23]
- A horizontal scrolling layer of tile width W moves an integer number of px per step, with total shift over L = k*W. Slynyrd uses canvas width = loop frames and speeds from the divisors of W (1,2,3,4,6,8... px/frame). A layer at speed s px/frame repeats s times across the loop. [src]
- For slow layers, use integer steps held for N frames (N divides L) instead of fractional positions, which shimmer under rounding. Slynyrd warns that speeds below 1 px/frame can look jittery, so test early. [src + eng]
- Periodic motion: `offset = round(A * sin(2*pi*(k*t/L + phase)))` with **integer k**. Rounding a sine gives natural ease in/out (longer holds at the extremes). [eng]
- Verification: render frame L and assert it is pixel-identical to frame 0. Then also check that the |diff(frame L-1, frame 0)| change count is close to the median frame-to-frame change.
- Export GIFs only at integer scale with nearest-neighbor and loop=0 (forever). [src]

### 3.3 Ambient loop recipes [eng, from the principles above]
- **Clouds**: 1 px per 4-8 frames for the far layer, faster for nearer layers (parallax). Wrap the layer width = canvas width x m so shift over L = W. Alternatively, keep clouds still and animate only "breathing" edge pixels (color shift).
- **Water/paddies**: do not move the water. Cycle 2-3 highlight streak positions or palette-cycle 3 shades (period 6-12 frames). Use a reflection of the sky with a horizontal 1-px offset wobble on alternate rows.
- **Rain**: a tiling rain layer of height H with drops of 2-4 px diagonal streaks, speed v px/frame, where v*L is a multiple of H. Use 2 layers (far: slow, short, low contrast; near: fast, long). Add splash frames (3 frames) on the ground.
- **Grass/tree sway**: move only the tips (top 1-2 px) by 1 px, with a phase that depends on x (`phase = x/lambda`) to make a wind wave. Use period L/2 or L/4. Never move the roots.
- **Blinking**: 2-3 frames (half, closed, half) at ~80 ms each, every 2-4 s, placed at fixed frame indices inside L (not random) so the loop stays seamless.
- **Sub-pixel motion**: suggest movement smaller than 1 px by changing the color of edge pixels between frames instead of moving them. SNK called this the "0.5 pixel" technique (Metal Slug breathing idles). Use it for breathing, bobbing and cloud drift. [src]
- **Color cycling**: animate palette indices (water, fire, sparkle). It is cheap and perfectly loopable when the cycle length divides L. [src]

---

## 4. Image -> pixel art: algorithms and tools

### 4.1 Known approaches (all open source)
| Tool / paper | Core idea | Licence |
|---|---|---|
| **Pixelated Image Abstraction** (Gerstner, DeCarlo, Alexa, Finkelstein, Gingold, Nealen; NPAR 2012) | SLIC superpixels (one per output px, compactness m=45 vs SLIC's 10, 40% Laplacian smoothing of centers) + palette by mass-constrained deterministic annealing in **CIELAB**, solved jointly with the resolution. Final palette saturation boost **beta=1.1**. | paper |
| **PixelOE** (KohakuBlueleaf, 2024) | **Contrast-aware outline expansion** (erode/dilate weighted by local median and min/max, so thin dark lines survive), then contrast-aware downsample in Lab (L picks min/max/center per patch, a/b median), with optional k-means or "maxcover" palette and color matching. Modes: center, contrast, **k-centroid**, bicubic, nearest. | Apache-2.0 |
| **K-Centroid** (Astropulse) | Per output tile, run k-means on the tile's pixels and take the dominant cluster's centroid. This avoids averaging blur and noise. | MIT |
| **pyxelate** (sedthh) | 3x3 tiles collapse by gradient orientation (HOG-like), palette by Bayesian GMM, dither options none/naive/bayer/floyd/atkinson. Keep depth <= 3. | MIT |
| **unfake.js** (jenissimo) | For fake/AI pixel art: detect scale from Sobel edge-profile peak spacing, pick grid offset by max edge sum, Wu quantization, block downscale by **dominant color if it leads the runner-up by >5%, else mean**. | open source (check repo) |
| **proper-pixel-art** (KennethJAllen) | Canny + morphological closing + Hough lines -> grid mesh, verified by in-cell variance. Per-cell most common or dominant color. For video: one grid + one palette for all frames (prevents flicker). | MIT |
| **Pixel Snapper** (Hugo-Dz, Sprite Fusion) | Auto grid detection + strict quantized palette (default 16) + optional fixed palette. | MIT |
| **OKLab** (Ottosson 2020) | Perceptual space with better hue uniformity than CIELAB (especially blues). Do k-means and nearest-palette mapping here. | public domain / MIT |

### 4.2 Recommended pipeline for Pixel Studio (numpy only) [eng, synthesized from 4.1]
1. **Crop/compose first** to exact 9:16 (or sprite bbox), so the downscale factor f = src/dst is an integer (resize the source to dst*f with Lanczos first).
2. **Pre-smooth** at full res with an edge-preserving filter (median 3-5 px or bilateral), which removes photo texture that would become orphans.
3. **Outline expansion** (PixelOE idea): dilate dark features by about f/2 px where local contrast is high, so 1-px-at-target lines survive.
4. **Downscale per f x f block** with k-centroid (k=2-3, take the largest cluster's mean in OKLab) or dominant-vote (>5% margin else mean). **Never use plain box/bicubic averaging** for the final step, since it creates the muddy in-between colors of a "pixelated photo".
5. **Palette**: k-means in OKLab, k = 8-24, k-means++ init with a fixed seed (deterministic). Weight L x2 if values are collapsing. Then either keep it or snap each centroid to the nearest color of a house palette (ΔE_OK). Optional chroma boost of 1.1 (PIA beta).
6. **Map pixels** to the palette (nearest in OKLab). Dither only where a smooth gradient band covers more than about 5% of the image (sky), using Bayer 4x4 between 2 adjacent ramp colors.
7. **Cleanup**: (a) orphans: a pixel with no same-color 4-neighbor -> replace with the 3x3 majority color, unless it contrasts with the majority by more than about 0.25 ΔL (keeps eyes and highlights). (b) Merge connected components smaller than 3 px into their majority neighbor. (c) Pixel-perfect pass on dark lines (remove L-elbow pixels). (d) Re-add a 1-px selout outline around the subject mask (sprites). (e) Re-quantize so no new colors exist.
8. **Video/sequences**: fit the palette (and grid, if snapping) once over sampled frames, then apply it to all frames (proper-pixel-art), otherwise colors flicker.

### 4.3 Real pixel art vs "pixelated photo"
- A pixelated photo has too many colors, averaged muddy tones, noise orphans, no deliberate lines, photo lighting detail, and soft edges everywhere.
- Real pixel art has a small hue-shifted palette, flat clusters, deliberate 1-px lines with clean segment runs, readable silhouettes, exaggerated key features, one clear light direction, and selective outlines. [src: synthesized from PIA, PixelOE, androidarts]
- So auto-conversion is a **starting point**. The agent should then repaint the focal subject with parts and ramps (code-drawn) and keep the converted image for background masses.

---

## 5. Palettes, fonts, licences

### 5.1 Palettes
- Lospec has **no site-wide licence**, and palette pages (Sweetie 16 by GrafxKid, ENDESGA 32, DawnBringer 32, Lospec500) show **no licence statement**. Some creators publish CC0 palettes, and some forum posts mention non-commercial-only palettes. [src]
- US law: 37 CFR 202.1(a) excludes "mere variations of ... coloring" and "mere listing of ingredients or contents" from copyright. A list of hex values is very likely not protectable. **This is not legal advice.** Palette *names* may be brands, so don't use them in product titles. [src + eng]
- Policy [eng]: (1) Prefer **our own house palette**, generated by the ramp rules in 1.2. This is zero-risk and on-brand. (2) If we use a Lospec palette, save the page URL, author and date in `palettes/LICENSES.md` and credit the author in the pack readme. Skip any palette whose page restricts commercial use.
- Good references to study (not copy into the brand): Sweetie 16 (GrafxKid), ENDESGA 32, DawnBringer 16/32, Lospec500 (42 colors).

### 5.2 Pixel fonts with Vietnamese diacritics (tested 2026-11-29)
Tested: downloaded Google Fonts' `vietnamese` subset and rendered `ệởữặỳẫếỗựạ` with Pillow. All 10 glyphs were distinct and non-blank for all three fonts.
| Font | Licence | Notes |
|---|---|---|
| **Tiny5** (Stefan Schmidt) | SIL OFL 1.1 (Google Fonts) | **Crisp only at 8/16/24/32 px** (0% gray pixels in a Pillow AA render). 'ệ' is 9 px tall at size 8, so use line height >= 11 px. Best for 180x320 captions (~35 chars/line). |
| **VT323** (Peter Hull) | SIL OFL 1.1 | Terminal look. Not grid-aligned in AA render, so draw with `ImageDraw.fontmode = "1"` and check. |
| **Handjet** (Rosetta) | SIL OFL 1.1 | Variable dot/element font, very wide script coverage. More "LED" than pixel. |
| **GNU Unifont** | GPLv2+ w/ font embedding exception **or** SIL OFL 1.1 | 8x16/16x16 bitmap, covers nearly all of Unicode. Good fallback, but plain looking. |
- Not usable: Pixelify Sans, Press Start 2P and Silkscreen (no Vietnamese subset). Zpix is proprietary. Fusion/Ark Pixel are OFL/MIT, but Vietnamese coverage is unverified. Tonemark Pixel is paid.
- OFL allows commercial use and embedding in videos/images. Do not sell the font file itself, and keep the licence if we bundle the font.
- Pillow: render text on the 1x canvas (never on the upscaled frame), at the font's native size multiple, with `fontmode="1"`. Then upscale the whole frame.

---

## 6. Self-review checklist (code-runnable)
Run on the **1x** image (and every frame for videos). Thresholds are starting points [eng]: calibrate them on 5-10 approved pieces.
| # | Check | How (numpy) | Pass |
|---|---|---|---|
| 1 | Color count | `len(np.unique(img.reshape(-1,4),axis=0))` | <= palette size (scene <= 32, sprite <= 16) |
| 2 | Palette conformity | every pixel is in the palette set | 100% |
| 3 | Orphans | opaque px with 0 same-color 4-neighbors (excluding texture/FX layers by mask) | < 0.5% of opaque px, and 0 on sprite outlines |
| 4 | Tiny components | connected same-color regions of 1-2 px | report count, review hotspots |
| 5 | Line elbows | 1-px dark line px with both an H and a V neighbor that also touch diagonally (L-corner) | 0 on outlines |
| 6 | Silhouette contrast | WCAG relative-luminance contrast of sprite outline vs local background | >= 3:1 |
| 7 | Value structure | grayscale the image (OKLab L), quantize to 3-5 bins; the focal region holds the max local L contrast | focal region is top-1 |
| 8 | Thumbnail legibility | box-downscale the 1x image to 1/4 (45x80) and grayscale it; the focal object mask stays visible (mean L diff vs surroundings > 0.15) | pass |
| 9 | Safe zone | text/focal bbox inside x 10-156, y 18-240 (180x320) | pass |
| 10 | Pillow-shading | for each shaded region, the ring of the next-darker shade must not be uniform-width all around (std of distance-to-edge per shade > 0) | flag |
| 11 | Banding | adjacent color runs whose ends align on >= 3 consecutive rows/cols | flag hotspots |
| 12 | Loop seam | `render(L) == render(0)` exactly; last->first change count close to the median step | exact / within 1.5x median |
| 13 | Flicker | pixels that toggle every frame across >= 6 consecutive frames (outside intended FX) | 0 |
| 14 | Upscale integrity | output size = 6x the 1x size, every 6x6 block uniform | 100% |
| 15 | Encode check | after ffmpeg (`-vf scale=iw*6:ih*6:flags=neighbor -pix_fmt yuv420p -crf 16`), decode and compare to the PNG: PSNR > 38 dB | pass |
- Also do a human/LLM visual pass: look at a 1x contact sheet plus 1-2 frames at 6x. Ask "what is the focal point in 1 s?" and "any stray pixels?"

---

Sources:
- https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes
- https://www.slynyrd.com/blog/2018/11/16/pixelblog-11-landscape-pixeling
- https://www.slynyrd.com/blog/2019/11/12/pixelblog-23-parallax-scrolling
- https://www.slynyrd.com/blog/2026/5/27/pixelblog-62-landscape-backgrounds
- https://slynyrd.com/blog/2018/8/19/pixelblog-8-intro-to-animation
- https://www.androidarts.com/pixtut/pixelart.htm
- https://lospec.com/articles/pixel-art-outlines
- https://lospec.com/articles/pixel-art-outlines-part-2-using-color
- https://pixelparmesan.com/anti-aliasing-fundamentals-for-pixel-artists
- https://pixelparmesan.com/dithering-for-pixel-artists
- https://pixnote.net/en/learn/dithering
- https://en.wikipedia.org/wiki/Ordered_dithering
- https://www.gamedev.net/articles/visual-arts/color-palettes-r4964/
- https://ziva.sh/tools/pixel-art-palette-generator
- https://medium.com/pixel-grimoire/how-to-start-making-pixel-art-2-bcd705cb04d7
- https://tips.clip-studio.com/de-de/articles/5360?org=1
- https://freegamesprites.com/ar/news/pixel-art-scene-depth-composition-tricks
- https://tinywarriorgames.com/2019/01/04/game-development-pixel-art-sub-pixel-animation/
- https://someanimatorwannabe.substack.com/p/animator-techniques-sub-pixel-animation
- https://en.wikipedia.org/wiki/Color_cycling
- https://www.sprite-ai.art/blog/pixel-art-animation
- https://cragl.cs.gmu.edu/pixelate/pixelated_image_abstraction.pdf
- https://github.com/KohakuBlueleaf/PixelOE
- https://astropulse.itch.io/k-centroid
- https://github.com/sedthh/pyxelate
- https://dev.to/jenissimo/how-to-tame-your-ai-pixel-art-3pk5
- https://pypi.org/project/proper-pixel-art/
- https://github.com/Hugo-Dz/spritefusion-pixel-snapper
- https://docs.rs/crate/pixelization/0.1.1
- https://bottosson.github.io/posts/oklab/
- https://lospec.com/palette-list/sweetie-16
- https://lospec.com/palette-list/endesga-32
- https://lospec.com/palette-list/dawnbringer-32
- https://lospec.com/palette-list/lospec500
- https://itch.io/post/8583183
- https://www.law.cornell.edu/cfr/text/37/202.1
- https://fonts.google.com/metadata/fonts (subsets / isOpenSource for Tiny5, VT323, Handjet, Pixelify Sans, Press Start 2P, Silkscreen)
- https://fonts.google.com/specimen/Tiny5
- https://fonts.google.com/specimen/VT323
- https://fonts.google.com/specimen/Handjet
- https://unifoundry.com/unifont/index.html
- https://github.com/SolidZORO/zpix-pixel-font
- https://awesome.ecosyste.ms/projects/github.com%2Ftakwolf%2Ffusion-pixel-font
- https://www.revid.ai/tiktok-safe-zone
- https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide
- https://rightblogger.com/blog/tiktok-safe-zone-template
