# DESCRIPTION.md template + pricing

Prices and platform facts: `docs/research/market-and-rules.md` §4 (itch.io top-sellers checked
2026-11-29; prices are [A] suggestions, adjust after the first sales).

| Pack type | Suggested price | Where |
|---|---|---|
| Sprite or tileset pack | $3–8 | itch.io (game devs), tag No AI |
| Loop background (MP4/GIF + sprite sheet) | $4–10 | itch.io, Gumroad |
| Phone wallpaper set | $2–5 | Gumroad / Etsy (general buyers) |
| Lead magnet (small sample) | Pay $0 or more | itch.io, link from TikTok bio |
Big bundles $15–60 only after several packs exist. itch.io: undisclosed AI status = not indexed, so
always set the AI disclosure to "No AI". Gumroad takes ~10% + $0.50 direct, 30% via Discover.

```markdown
# <Pack name> — <N> cozy pixel <sprites/loops/wallpapers>

<One sentence: what it is + mood + who it is for (game devs / streamers / phone wallpapers).>

## What's inside
- <N> sprites, <size> px, transparent PNG at 1x and 4x
- <N> sprite sheets (+ JSON: frame size, count, 12 fps)
- <N> seamless loops, MP4 1080x1920 / GIF
- <N> wallpapers: phone 1080x1920, desktop 1920x1080
- One <N>-colour palette shared by every file

## Licence (short)
Use in unlimited personal & commercial projects. Don't resell or redistribute the raw assets.
Full terms in LICENSE.txt.

## How it was made
Made by hand-written code, no AI image generation. Every pixel comes from a script we wrote and
reviewed by hand. Tag: No AI.

Tags: pixel-art, cozy, <genre>, 16x16/32x32, <tileset/background/wallpaper>
```
Run `python3 -m studio.ipguard shop/<pack>/DESCRIPTION.md` after writing it; product titles and tags
must never name a franchise, studio or style-brand ("Ghibli-style" is out; "cozy countryside" is in).
