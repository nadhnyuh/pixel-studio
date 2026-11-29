# Recipes cheat-sheet

Compressed from `docs/research/recipes.md` (§ numbers) and `docs/research/pixel-art-craft.md`
(checklist §6, loops §3, image pipeline §4). Open the source section when a subject needs detail.

**Always**: 1 light source (top-left default) · 3–5 shades per material, hue-shifted (lights → warm/yellow,
darks → blue/violet), no pure black/white · ≤16–32 colours per scene · no orphans except stars/sparkles/
highlights · lines connect diagonally, even step runs, monotonic curves · no pillow shading, stagger band
edges · dither only sky bands/fog edges, never on sprites · mix colours → map back to palette, never off-palette.

| Subject | Key numbers (recipes §) |
|---|---|
| Layers | sky bands → far clouds → far hills (lighter, bluer, reuse sky colour, haze band) → mid (focal) → near (most saturated/contrast) → FX (§1, craft §2.1) |
| Day sky | 5–7 bands thinning toward horizon (80/60/45/35/25/18 px); 2-row dither seams (§1) |
| Sunset | indigo → pink-violet → orange → pale yellow; sun r 8–14 near horizon, 2–3 halo rings +3–5 px (§1) |
| Night | top ≈ #0b1026 → #1d2a5a; stars 70% dim 1px / 25% bright / 5% 3×3 cross, ~1 per 80 px² (§1) |
| Cumulus | circles r 4–12, flat base, 3–4 tones, cool shadow 2–3 px at base, no outline (§1; `parts.clouds`) |
| Hills | ellipse arcs rx 40–120 ry 10–30; 3–4 layers, far = 1 ramp step lighter/bluer; grass tufts every 3–6 px (§2) |
| Grass | near: 1-px vertical blades; next: 1–2 px clusters; far: none (§2, craft §2.1) |
| Broadleaf tree | 3–6 circles r 6–14, 4 leaf + 3 trunk shades, 45% shadow / 35% base / 20% light, 1–3 sky holes (§3) |
| Pine | 3–6 stacked triangles, lower +20% wider, jagged 1–2 px, cooler green (§3) |
| Water | mirror the scene above, compress 0.8–1.0, 1 step darker; ±1 px row shifts every 2–4 rows; 1-px highlight streaks 2–8 px (§4) |
| Rock/mountain | 3–4 planar tones, 45°/90° edges; far range 1–2 tones + haze band (§5) |
| House | one projection (front or 3/4 at 2:1); roof 3 tones + rim; tiles every 2–3 px; wall foot 1 step darker (§6) |
| Warm window | glass 2 tones yellow-orange, 1-px cross bars, 1-px halo ring, light trapezoid on ground 1.5–2× window height (§6) |
| Desk lamp/interior | light cone = each surface +1–2 ramp steps warm, NOT white alpha; outside cone cool, −2–3 steps (§7) |
| Glow | core 1–3 px → ring 1 warm (1–2 px) → ring 2 bg+2 (2–4 px) → ring 3 bg+1 dithered; radius 4–8× core (§8) |
| Rain | 1-px streaks fixed slope (2:1), 2–3 layers far slow/near fast, 3–4 frame splashes; whole scene −1 sat/−1 value (§9) |
| Snow | 1 px far / 2×2 or + near; fall 1 px/frame near, 1 px/2 frames far; sway ±1 px period 8–12 (§9) |
| Chibi 16/24/32 | head 7–8 / 10–12 / 14–16 px; eyes in lower half of head; outline = own dark colour, none at ground contact; 1–2 px ellipse shadow (§10) |
| Small animal | head ≥40%, 2–3 px triangle ears, tail = silhouette signature; tail wag 2 frames (§10) |
| Item icon 16/32 | silhouette first, ≤6 colours, 3/4 top view, 3 tones + 1–2 px highlight, dark outline (§11) |
| Caption space | calm 60–90 px band in top third; horizon at 55–70% height; focal near a third line (§12) |

**Loops** (craft §3): 12 fps; idle 2–4 frames held 300–500 ms; blink 1 closed frame every 2–4 s at fixed
frames; sway only tips by 1 px with x-dependent phase; slow layers = integer steps held N frames; colour
cycling for water/fire/sparkle; seeds fixed.

**Image → pixel** (craft §4.2): crop to exact ratio → pre-smooth → downscale by block k-centroid, never
plain averaging → palette k-means in OKLab (8–24) or snap to house → cleanup orphans/tiny components/L-elbows →
re-add selective outline → repaint focal subject by hand. One palette for all frames of a sequence.

**Top 10 amateur errors** (§13): pillow shading · banding · orphans/noise · jaggies · AA/dither overuse ·
pure black outlines everywhere · straight/oversaturated ramps · mixed light sources · too much detail/colour ·
floating objects or non-integer scaling.
