status: v1 (AD 6/10, PX 6/10); bản v2 dở ở v2-partial.patch · next: sửa 3 lỗi nặng trong critique/v1-AD.md (tuyết dẹt, quầng đèn tròn, 9:16 bỏ 1/4 dưới)
# Snow lamp (cinematic round 1)
- **Ask:** a deep-blue snowy night on a small park corner. One warm street lamp is the only accent light, and it pools on fresh snow. Bare trees hold snow on their branches, there is an empty bench, and snow falls in 3 depth layers. A tiny figure with an umbrella walks away past the light. Original composition, not based on any reference artwork.
- **Spec:** `docs/briefs/2026-11-30-cinematic-round1.md`. Master is 320x320. The 16:9 version is rows 70-250 and the 9:16 version is cols 70-250, both at x6. The loop is 96 frames at 12 fps.
- **Palette:** own night-snow recipe (reference-study §4 #2 generalised): cool ramp of 14 (h 275→240), warm lit-snow 4, lamp accent 4, warm air halo 3, bench wood 2. Glints on lit snow are done by colour cycling on duplicate slots.
- **Layout (master px):** horizon at y 188. The lamp glass sits at (208, 128) on a pole down to y 228, and the light pool is centred at (208, 229). The bench spans x 160-196. The figure stands at x 150 with its feet at y 208. Frame trees run off both edges, and their branches arch over the top 70 rows.
- **Text zone:** for 16:9, x 110-210 and y 148-170 in the master (centre of the crop). For 9:16, put the text above the lamp at y 80-110, because the default 0.43 H position would sit on the lamp halo.
- **IP:** original. No characters, logos or text in the art. `fan_art: none`.
