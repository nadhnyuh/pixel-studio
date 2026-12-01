---
name: trend-scout
description: Weekly trend scouting → ideas/YYYY-Www.md with 10 post ideas for the pixel-art channel (hook, on-image text, format, why now with dated source, IP risk). Use when the user asks for ý tưởng tuần này / tìm trend / trend scout / lên ý tưởng đăng bài / "what should we post", "weekly ideas", "find trends", "content ideas this week".
---

# trend-scout

Audience is **international**: on-image text and captions in **English** by default (add a Vietnamese
line only if the user asked for VN posts). Research global/English trends first.
Template: [references/idea-template.md](references/idea-template.md).
**Do not read research files in full.** Only the section you need, located first:
`grep -n "^## " docs/research/viral-formats.md` then read that range only (e.g. §1 formats,
lines ~31–52; §2 hooks only if writing hooks). For rules: `docs/research/market-and-rules.md` §2 and §5
via the same grep-then-range method. Skip the rest.

## Steps
1. **Week**: `date +%G-W%V` → `ideas/<YYYY-Www>.md`. If it exists, append a dated "Update" section.
2. **Search** (load `WebSearch`/`WebFetch` via ToolSearch if deferred), ~6–10 queries, note the
   publish/update date of every source you use:
   - TikTok Creative Center Trends (hashtags/songs, regions **Global/US/UK** first, then VN; 7-day window):
     `ads.tiktok.com/business/creativecenter` — read what is public, never scrape.
   - Know Your Meme (newest/trending memes, template explanations).
   - Google Trends (e.g. "pixel art wallpaper", "cozy", "lofi", seasonal terms; worldwide + US).
   - News/calendar: holidays, exams season, weather, game/film releases in the next 7–14 days.
   - Optional: r/PixelArt top-of-week, itch.io top-sellers (for pack ideas), Later/Buffer monthly trend posts.
   - Trends seen on the web lag TikTok by days: write `lag: ~N days` and prefer evergreen hooks
     (relatable feelings, seasons) over a meme that will be dead in a week.
3. **Ideas (exactly 10)**, each using one of the top-5 formats from viral-formats.md:
   `#1 "how it feels…" meme loop` · `#3 cozy/lofi loop` · `#7 "your X as pixel art" series` ·
   `#9 4–6 panel carousel story` · `#12 "drawn with code" behind-the-scenes`.
   Mix: ≥5 loops, ≥2 carousels, ≥1 still; ≥6 starring the channel mascot (`brand/`); ≥2 evergreen.
4. **IP pass**: a trend about a franchise becomes an *original* version (own mascot, no names,
   no signature hair/outfits/logos). Then check every idea's postable text:
   ```python
   from studio.ipguard import check
   print(check(hook + " " + on_image + " " + caption_draft))   # must be []
   ```
   Fill `IP risk` with `low` / `medium (why)`; a non-empty `check()` result means rewrite the idea.
   Sources/why-now notes may name franchises; postable text may not.
5. **Rank** top 3 at the top of the file (best effort-to-reach ratio), save, and tell the user the
   top 3 in ≤5 lines with the file path. Commit `ideas/<week>.md`.
