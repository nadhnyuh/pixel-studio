---
name: make-post
description: Turn a finished work in works/<date>-<slug>/ into a ready-to-post TikTok package in works/.../final/ (9:16 MP4 loop or carousel PNGs, no-text version, caption, hashtags, posting checklist), gated by ipguard. Use when the user says làm bài đăng / đóng gói bài đăng / xuất bài TikTok / làm caption / make post / package this for TikTok / "ready to post".
---

# make-post

Input: a work that passed pixel-draw review. Output: `works/<w>/final/`. Text is **English by
default**; add Vietnamese only if the user asked for a VN post. Checklist and caption rules:
[references/posting-checklist.md](references/posting-checklist.md).

## Steps
1. **Gate**: open `works/<w>/brief.md`. If it says `fan_art: personal` or names a franchise → stop and
   tell the user it cannot be posted for money; offer an original-mascot version.
2. **Text**: write on-image text (≤10 words, 1–2 lines, hook in frame 0) and `final/caption.md`
   (template in the reference): caption 1–2 lines EN, 3–5 niche hashtags, alt line (VN) only if asked.
3. **IP check (must pass)**:
   `python3 -m studio.ipguard works/<w>/brief.md works/<w>/final/caption.md` → exit 0.
   Also check the on-image text and the folder slug. Fix and re-run until clean; never use `--allow`
   for a real franchise/brand name, only for a proven plain-word collision (note it in caption.md).
4. **Render** with a short `final/make_post.py` that imports `scene` from `../scene.py`:
   ```python
   frames = render_loop(scene, LOOP, 12)                       # or [scene(0)] for a still
   tall = [compose_vertical(f, TEXT) for f in frames]
   save_mp4(tall, FINAL / "post.mp4", fps=12, repeat=R)        # R loops → 6–15 s total
   save_mp4([compose_vertical(f) for f in frames], FINAL / "post_notext.mp4", fps=12, repeat=R)
   save_png(tall[0], FINAL / "cover.png")                      # frame 0 = cover + hook
   ```
   Carousel: one 180×320 canvas per slide → `compose_vertical(slide, text_i)` →
   `slide_01.png…slide_0N.png` (+ `slide_01_notext.png`…); slide 1 hook, slide 2 must stand alone,
   punchline last. Still: `post.png` + `post_notext.png`.
5. **Safe-zone preview**: draw `SAFE_BOX` as a 1-px outline on a copy of frame 0
   (`p = tall[0].copy(); p.rect(60, 108, 876, 1332, "#ff0000", fill=False)`; hex works with any palette), save `final/preview_safezone.png`, open it with
   Read and confirm text + focal point sit inside and nothing important is under the right-hand
   buttons or bottom caption area.
6. **Verify**: `ffprobe -v error -show_entries stream=width,height,r_frame_rate,duration -of csv=p=0 final/post.mp4`
   → 1080,1920,24/1; watch the seam (loop_seam_score ≈ 0); every diacritic present (`font.missing(TEXT)` empty).
7. **Deliver**: list the final/ files (absolute paths), paste caption + hashtags, and the checklist with
   ticks. Commit `final/caption.md`, `final/make_post.py`, cover/PNG files (MP4 too if < ~5 MB). Don't push.
