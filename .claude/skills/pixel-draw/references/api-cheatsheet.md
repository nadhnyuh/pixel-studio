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
| bare tree | `trees.bare_tree(c, x, ground_y, h=48, seed=0, snow_cap=False, colors=, depth=5, spread=34, trunk=3.0)` leafless recursive; `snow_cap` caps flat branches (never over wood) |
| 1-pt perspective | `p = perspective.Perspective(vp, focal=100, cam_h=1.6)` (`project(X,Y,Z)`, `scale(Z)`, `ground_z(sy)`); `zb = perspective.ZBuffer(c, p)`: `polygon(pts3, col)`, `floor(x0,x1,z0,z1,col,y=0)`, `wall(x0,x1,y0,y1,z,col)`, `side(x,y0,y1,z0,z1,col)`, `box(x0,x1,y0,y1,z0,z1,(front,top,side))`; draw order irrelevant |
| props | `props.scooter(c, x, ground_y, facing=1, colors=, scale=1)`, `props.bench(c, x, ground_y, w=18, h=9)`, `props.chair(c, x, ground_y, h=12, w=6)`, `props.lamp_post(c, x, ground_y, h=32, arm=0, lit=True)`; `ground_y` = lowest row, verticals exactly vertical |
| image → pixel | `convert(img, width, height=None, palette=None, k=16, outline=None, dither=False, seed=0, *, limit=None)` → Canvas draft (good for background masses; repaint focal subject by hand/parts). Video: `fit_palette(images, k)` once, pass as `palette=`. Baseline: `naive_convert`. ~3 s per 120×213 frame |
| review | `review(canvas_or_frames, kind='scene'\|'sprite'\|'post', *, palette, focal, text, mask, max_colors)` → Report (`.ok`, `.summary()`, `.warnings`, `.failures`); `review_sheet(canvas, path, *, report, compare, source)` → PNG; open it with Read. Thresholds uncalibrated: warnings are hints, judge by eye |
| cinematic checks | `review(frames, 'cinematic', focal=, text=[(x,y,w,h)], mask=)` adds (all warn-only): `target_rings` (bullseye; also catches dithered/checker-rimmed glow: >=5 circular L levels around the light), `straight_band` (thin edge-to-edge stripe, incl. dithered sheen stripes 3-28 rows where both neighbours are darker or lighter; pass FX stripes via `mask`), `outshine` (neutral px as bright as the accent), `motion` (warn <2% or >6%), `text_clutter` (needs `text`), `orphan_fx_mask` (needs `mask`; warns if mask >12% or hides orphans), `depth` (layers back/mid/front = y bands 0-40/40-75/75-100% or `layers=(back,mid,front)` of masks/rects for one-point perspective; accent+mask px ignored; warns if mean-L spread <0.05, back darker than mid, or back not lighter/less chromatic/cooler) |
| pier / boats | `pier.pier(c,x0,x1,y,post_gap=12,depth=10,deck=3,seed=,colors=)` (vertical posts), `pier.post_xs(x0,x1,post_gap)` (align lamps), `pier.rowboat(c,cx,water_y,w=22,facing=1,t=,period=2,bob=1)`, `pier.sailboat(c,cx,water_y,w=24,mast_h=22,...)` |
| reeds | `reeds.reeds(c,x0,x1,base_y,seed=,density=.35,h=(10,22),lean=2,t=,period=3,heads=.3,only=)` wind-swayed, loops |
| moths / fireflies | `weather.moths(c,(cx,cy),radius=14,n=8,seed=,t=,period=4)` orbit a lamp; `weather.fireflies(c,(x,y,w,h),n=10,seed=,t=,period=4)` |
| stars / lamp (exist) | `sky.stars(c,rect,seed,density,t=,period=)` twinkle loops; `props.lamp_post(c,x,ground_y,h,arm,lit)` |
| irregular glow | `light_pool(..., shape='irregular', seed=, irregularity=.3)` (anti bullseye); `fx.radial_irregular(w,h,cx,cy,r,falloff,squash,seed,irregularity)` |
| lamp-only reflection | `reflection(..., lights=[(x,y)], light_radius=8)` reflects only bright px near each light (default `bright_only` .6) |
| review FX specks | `review.fx_speck_mask(canvas)`: lone px >=0.18 L brighter than all neighbours are auto-exempt from `orphans` (non-sprite), no `mask=` needed |
| review from file | `review("x.png\|gif\|mp4", kind, scale=None, palette=None)` and `review.load_review_input(path, scale=None, palette=None)` → Canvas (PNG) or list (GIF/MP4): reduces an upscaled export to 1x (auto-detects integer scale, samples block centres); PNG keeps exact colours, MP4 (lossy) snaps to `palette` or a merged palette. Needs ffmpeg for video. MP4 frames repeated by a uniform factor (12 fps art in 24 fps video) are collapsed so motion matches the source frames |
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

## Cinematic toolkit (16:9 / square masters) — see README + docs/briefs/2026-11-30-cinematic-round1.md
| Need | API |
|---|---|
| Mood palette (24–32 colours, ramps amb_/key_/acc_/fog_/mat_) | `load_palette('mood-night-blue-snow')` … `list_palettes()` |
| Light LUTs | `studio.fx`: `light_ramp(pal,n,key='key')`, `dark_ramp`, `fog_ramp`, `palette_lut`, `ramp_lut` |
| Light & atmosphere | `light_pool(c,cx,cy,r,ramp,steps,soft,squash)`, `cone`, `god_rays`, `rim_light`, `vignette`, `fog_layer`, `depth_fog`, `reflection(c,region,axis_y,ripple,...)` |
| Colour cycling | `add_cycle_slots(pal,{name:[cols]})` → `(pal2,slots)`; `CycleSpec`, `paint_phase`, `paint_path`, `render_cycled`, `check_loop`. Blend LUTs never touch cycle slots |
| Crops | `export.crop_master(m,'16x9'\|'9x16',focal)`; `compose_landscape` (1920×1080); `derive_vertical(c,mode='reframe'\|'letterbox'\|'extend')` |
| Review | `review(frames,'cinematic',mood=None\|'night'\|'day')`, `cinematic_stats()` — reference-study §2 targets |
| Lyric edit | `studio.sequence`: `Scene`, `Sequence(..., preset='lyric-edit')`, `render(seq, out_16x9, out_9x16, beat_times)`, `beat_grid(bpm,...)`, `beats_from_audio` |
| `palette.lch_hex(L,C,h)` | OKLCh -> '#rrggbb', gamut-fitted (was copied in neon-alley/snow-lamp/cloud-sea) |
| `palette.palette_from_lch(name,[(n,L,C,h)...],ramps=None,meta=None)` | Palette from an OKLCh recipe |
| `parts.land.ridge_profile(x0,x1,[(x,y)..],rough,seed)` | jagged ridge top-y per column (midpoint displacement); `hill_profile` is the smooth one |
| `fx.quantise_rows(field,levels,sharp=2.6)` | level field -> palette indices with 1px horizontal-stripe band edges (no checker) |
| `fx.halo_bands(c,cx,cy,[(r,col)..],scale=1,warp=1,seed,mask)` | solid angle-warped concentric glow, only lights; `scale` = flicker |
| `fx.edge_rim(c,xs,y,light_x,[(max_dist,col)..])` | 1px top-edge rim graded by distance to the lamp |
| `fx.light_streak(c,x,y0,colors,length,t=,period=,width=,...)` | hand-built lamp reflection column on water, loops with t |
| `export.phone_sheet(c,path,crops=None)` | phone-size check PNG: 16:9 + 9:16 crops + squint thumbs |
| `parts.props.contact_shadow(c,x,y,w)` / `floor_boards(c,y,x0,x1,step,length,rows)` | floor shadow line / sparse plank dashes |
| `parts.props.winged_coin(c,x,y,r,wing_up)` / `wallet(c,x,y)` | flying gold coin with wings / empty open wallet |
| person | `figure.person(c, x, ground_y, h=28, pose='stand'\|'walk'\|'sit'\|'fish', facing=1, light_dir=1, colors=, coat=True, hat='beanie'\|'cap'\|'hood'\|None, tool=None\|'rod'\|'umbrella', seat_h=None, shadow=True, line_to=None, out=d)`: head 1/7, rounded shoulders, flared coat, 3-tone shading + 1px warm rim on the `light_dir` side (+1 = light on the right) + cast shadow away from it; `x` = centre col, `ground_y` = sole row, h 14-80 incl. hat; `out['rect']` = (x,y,w,h) for `review(figures=)`; `seat_h` makes `sit`/`fish` seated |
| figure_readable | `review(frames, 'cinematic', figures=[(x,y,w,h) or bool mask])` (warn-only): small figure (<=48px) needs p75 abs dL >= 0.12 vs the ring around it, silhouette not boxy (fill <= .8, head rows narrower than shoulders), >= 3 tones inside |
