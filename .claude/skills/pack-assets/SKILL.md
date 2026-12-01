---
name: pack-assets
description: Bundle finished works and studio parts into a sellable asset pack in shop/<pack>/ (1x + upscaled PNGs, sprite sheets, loop MP4/GIF, phone and desktop wallpapers, preview image, LICENSE, itch.io/Gumroad product description with price), gated by ipguard. Use when the user says đóng gói asset / làm pack bán / đăng itch.io / Gumroad / bán wallpaper / pack assets / make a shop pack / "sell this as an asset pack".
---

# pack-assets

Output `shop/<pack-slug>/`. Description and file names in **English** (VN only if asked).
Templates: [references/license-template.md](references/license-template.md) ·
[references/product-template.md](references/product-template.md) (prices from market-and-rules.md §4).

## Steps
1. **Select** works/parts with the user; each must be original (no `fan_art` in brief.md) and reviewed.
   Works are square 320×320 masters; the shop ships the master plus both crops, never a stretched one.
   One palette per pack (re-quantise strays: `Canvas.blit` remaps to the target palette).
2. **IP gate (must pass)** on every brief + the pack text you will publish:
   `python3 -m studio.ipguard works/<w>/brief.md ... shop/<pack>/DESCRIPTION.md` → exit 0.
   Also eyeball the art for look-alikes (hair, outfits, logos, famous scenes). Any doubt → leave it out.
3. **Export** with `shop/<pack>/build.py` (re-runnable, imports each work's `scene`):
   ```
   shop/<pack>/
     png/1x/<name>.png            # exact pixels, transparent sprites
     png/4x/<name>.png            # save_png(c, p, scale=4) (also 8x for 16 px sprites)
     sheets/<name>_sheet.png      # frames side by side: Canvas(w*n, h) + blit(f, i*w, 0); + _sheet.json
     loops/<name>.mp4 / .gif      # 16:9 from crop_master(f,"16x9") and 9:16 from crop_master(f,"9x16"),
                                  # save_mp4(frames, p, scale=6, repeat=…); save_gif(frames, p, scale=4)
                                  # lyric-edit cuts: studio.sequence render(), not hand-built
     wallpapers/phone_1080x1920/  # crop_master(master, "9x16") ×6 (save_png scale=6) — no caption
     wallpapers/desktop_1920x1080/# crop_master(master, "16x9") ×6 = exact 1920×1080; never stretch a 9:16
     preview.png                  # 1 image grid of the best pieces, integer scale, pack name
     LICENSE.txt  DESCRIPTION.md  README.txt (contents, sizes, fps, palette credit)
   ```
   `_sheet.json`: `{"frame_w":…, "frame_h":…, "frames":N, "fps":12, "loop":true}`.
4. **Check**: every PNG integer-scaled (6×6 / 4×4 blocks uniform), colours ≤ pack palette, GIF/MP4 loop
   seamless, wallpapers exact size (`python3 -c "from PIL import Image; print(Image.open(p).size)"`).
   Open preview.png and one wallpaper with Read.
5. **LICENSE + DESCRIPTION** from the templates: commercial use allowed for the buyer's games/videos/
   designs; no resale or redistribution of the raw assets; "Made by hand-written code, no AI image
   generation" + tag **No AI** on itch.io. Price per the table in product-template.md.
6. **Authorship evidence**: commit `build.py`, LICENSE, DESCRIPTION, README, preview and 1x PNGs
   (keep git history; never squash/rewrite it). Large binaries (MP4/4x/wallpapers) can be rebuilt by
   `build.py` — commit them only if small. Zip for upload: `cd shop && zip -r <pack>.zip <pack> -x '*/build.py'`.
7. **Deliver**: pack path, file count, suggested price + platform, the 3 listing tags, and anything
   the user must do by hand (upload, cover image, payout setup, AI disclosure field = "No AI").
