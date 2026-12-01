status: v1 xong (final/ có); chưa chấm AD · next: art-director chấm v1, rồi quyết loop 30–60 s
# Rainy night desk (lofi background loop)
- **Ask:** a cozy rainy-night room loop with a desk lamp and rain on the window, in lofi-background style, with no text.
- **Format:** 180x320 art at x6, so 1080x1920. MP4 8 s, 96 frames at 12 fps, encoded 24 fps. No text.
- **Content:** an indigo striped wall, a window with night sky, stars, a town silhouette with warm windows and a tree line, red curtains, a plant and a candle on the sill, and a wooden desk holding an orange lamp, an open notebook and pencil, a mug and books. The lamp light is palette-mapped, using only warm colours plus a soft dithered falloff, with no alpha.
- **Motion:** 2-layer rain in the window (period 1 s), drops sliding down the glass (8 s and 4 s), a flickering candle flame (1 s, 4 poses) and mug steam (2 s). Seam score 0.0.
- **Files:** `final/final.png` and `final/rainy_desk.mp4` (~235 KB). Rebuild with `python3 works/2026-11-29-rainy-desk/scene.py`.
- **Review:** `studio.review` FAILs "values" (0.30 L range). That is deliberate for a low-key night mood, but it means the thumbnail is dark (std 0.10, borderline).
- **Weak spots:** the wall glow still reads slightly as a disc, the rain is low-contrast at phone size, and the desk front is plain (it sits in the UI zone anyway). For a 30–60 s post, repeat the loop (`save_mp4(repeat=n)`) and add our own lofi audio.
