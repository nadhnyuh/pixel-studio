---
name: pixel-draw
description: Draw pixel art (still PNG or seamless loop MP4/GIF) with the studio/ engine from a text prompt or a user image. Use when the user asks to vẽ / vẽ pixel / vẽ tranh / làm cảnh / pixel hóa ảnh này / làm sprite / làm loop, or "draw", "pixel art of…", "turn this photo into pixel art", "make a sprite / scene / looping background". Not for packaging posts (make-post) or shop packs (pack-assets).
---

# pixel-draw

Output: `works/<YYYY-MM-DD>-<slug>/` with `brief.md`, `scene.py`, `out/` (git-ignored) and the
delivered PNG/MP4. Never rewrite the engine: compose `studio.*` + `studio.parts`.
API: [references/api-cheatsheet.md](references/api-cheatsheet.md) · Craft: [references/recipes-cheatsheet.md](references/recipes-cheatsheet.md)

## 0. Chế độ tiết kiệm token (MẶC ĐỊNH)
- Làm **trong phiên chính, không gọi subagent/đội**, không mở `docs/research/` (dùng cheat-sheet).
- Cảnh điện ảnh (mặc định khi người dùng muốn "đẹp như clip mẫu"): đọc
  [references/cinematic-cheatsheet.md](references/cinematic-cheatsheet.md) + [references/lessons.md](references/lessons.md);
  **copy scene.py mẫu gần nhất** rồi sửa.
- Lặp bằng **số** (`review(frames,'cinematic').summary()`, chạy mỗi lần render) — rẻ. **Chỉ mở ảnh 2 lần**:
  một lần giữa chừng, một lần cuối, ở cỡ nhỏ (16:9 ×2 ≈ 640×360) + 1 ảnh crop phóng to vùng tâm điểm.
- Tự soát bằng `lessons.md`, rồi **1 người phê bình rẻ** trước khi giao: subagent `general-purpose`, `model: "sonnet"`,
  prompt = "Follow docs/briefs/critic-lean.md for works/<slug>, round v<N>". Sửa theo phê bình. Tối đa **2 vòng sửa**.
- Giao cho người dùng xem bằng mắt — lỗi họ chỉ ra → thêm 1 dòng vào `lessons.md`.
- Chỉ dùng đội/subagent khi người dùng yêu cầu rõ.

## 1. Classify (write it at the top of brief.md)
- **Kind**: `scene` (180×320 vertical, ×6 → 1080×1920) · `sprite` (16/24/32/64 px, transparent) ·
  `post` (scene + space for a caption; the caption itself is added later by make-post).
- **Input**: `text` (draw with parts + recipes) or `image` (convert, then repaint by hand).
- **Motion**: `still` or `loop` (pick seconds so every period divides it; 3/4/6/8/10 s at 12 fps).
- On-image text, if any: **English by default**; Vietnamese only if the user asks.

## 2. IP gate (before drawing)
`python3 -c "from studio.ipguard import check; print(check('''<the prompt>'''))"`
- Hit on a style word only ("kiểu Ghibli", "Pokémon vibe") → drop the name, draw the generic look
  (cozy countryside, cumulus, warm windows); no characters/scenes copied from the film.
- A named copyrighted character (Goku, Totoro, Doraemon…) → allowed **only as personal fan art**:
  put `fan_art: personal — NOT for posting or selling` in brief.md, say so when delivering, and
  never hand it to make-post or pack-assets (they run ipguard and will refuse).
- Original mascot/brand from `brand/` is always fine.

## 3. Palette & size
- Default `load_palette("house")` (brand look). Mood packs: `paleto-fantasy-rpg`, `paleto-deep-sea`,
  `paleto-retro-8-bit`. Budget: sprite ≤ 8–16 colours, scene ≤ 16–32.
- Scene 180×320; desktop variant 320×180; sprites 32×32 (64 for hero). Keep focal point + any
  text inside x 10–156, y 18–240 (TikTok UI); leave a calm 60–90 px band in the top third for the caption.

## 4. Write `scene.py`
- Pattern: `def scene(t) -> Canvas`, layers back→front: sky → far → mid (focal) → near → FX.
  Use `studio.parts` for clouds/sky/trees/houses/water/characters; recipe numbers from the cheat-sheet.
- Image input: `studio.convert` makes the draft (crop to exact ratio first) → keep it for background
  masses only → repaint the focal subject with parts/shapes, merge stray colours, redraw outlines.
- Seeds fixed; all motion via `wave/tri/saw/cycle` with periods that divide the loop.
- `main()` writes `out/` 1x PNG, `out/frame0_x6.png`, and for loops `out/loop.mp4` (+ `.gif` for sprites).
- Run: `python3 works/<w>/scene.py`.

## 5. Review → fix (max 2 rounds; cinematic: kind='cinematic')
1. `studio.review` on the 1x art/frames → read its warnings (colour count, palette, orphans, safe
   zone, loop seam, thumbnail legibility) and **open the review sheet PNG with Read and look at it**.
2. Ask: focal point readable in 1 s at thumbnail size? stray pixels? pillow shading/banding?
   one light direction? loop seam invisible (`loop_seam_score` ≈ 0)? text has all diacritics?
3. Fix the worst issue, re-render, repeat. Stop after round 3 even if not perfect.

## 6. Deliver
- Files: 1x PNG, ×6 PNG, MP4 (loops) — absolute paths.
- One line: `Known weaknesses: …` (honest, from the last review).
- Fan art: repeat the "personal only" label. Commit `brief.md` + `scene.py` (+ final PNG) early.
