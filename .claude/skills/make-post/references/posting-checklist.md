# Posting checklist + caption template

Sources: `docs/research/market-and-rules.md` §2 (AI labels, originality, music),
`docs/research/viral-formats.md` §2–3 (hooks, safe zones, CTA, SEO, sound).

## final/caption.md template
```markdown
# <work slug> — post
On-image text: "<≤10 words>"
Caption: <1–2 lines, English, conversational; 1 searchable keyword e.g. "pixel art", "cozy", "lofi">
(VN line, only if asked: <…>)
Hashtags: #pixelart #<niche> #<niche> (3–5 total, niche over generic; no franchise/brand tags)
CTA (optional, max 1, a question): "which one are you?"
Sound: original chiptune/lofi | Commercial Music Library: <track> | none
Format: loop <N> s ×<R> | carousel <N> slides | still
ipguard: clean (<date>)
```

## Checklist (tick in the delivery message)
- [ ] ipguard clean on brief + caption + on-image text + slug; no franchise look-alikes in the art.
- [ ] Original asset, new caption, our mascot/world: not a re-post of an earlier loop (FYF "unoriginal" rule).
- [ ] Hook readable in frame 0 (no fade-in, no logo intro); frame 0 also works as the grid cover.
- [ ] Text and focal point inside SAFE_BOX x 60–936, y 108–1440 (checked on preview_safezone.png).
- [ ] Text: all glyphs present (`missing()` empty), big (≥ ~64 px tall at 1080), 1–2 lines.
- [ ] Loop seamless; MP4 1080×1920, H.264, 24 fps container (12 fps art), 6–15 s.
- [ ] Reads with sound off; sound is original or from the Commercial Music Library (Business accounts
      only see CML); no commercial tracks outside CML.
- [ ] **AI label not needed**: code-drawn stylised pixel art is not realistic AI content. Do not run the
      files through AI editors/effects (they add C2PA Content Credentials → TikTok auto-labels, not removable).
      If any gen-AI step was used, label it; never strip C2PA metadata to dodge a label.
- [ ] Branded content toggle ON if this is a paid/brand deal.
- [ ] No-text version saved (for re-captioning, Shorts/Reels, or the shop).
