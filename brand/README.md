# Brand: mascot candidates

Three original mascot candidates for the channel. Pick one by eye; the
others can still appear as side characters. All are 32x32 sprites in the
house palette (`studio/palettes/house.json`), drawn by code in
`studio/parts/mascots.py` (original designs, no AI, no third-party IP).
Regenerate everything here with `python3 brand/make_brand.py`.

| File | What |
|---|---|
| `candidates_x6.png` | all three side by side: rest pose + emotion pose |
| `<name>/<name>_sheet_32px.png` | 1x sprite sheet, transparent: idle x4 + emotion (160x32) |
| `<name>/<name>_sheet_x8.png` | same, x8 on a backdrop, for viewing |
| `<name>/<name>_idle_x8.gif` | idle loop at 4 fps (250 ms/frame, frame 4 blinks) |

## Bao: the steamed-bun spirit (emotion: teary)
Bao is a soft, slightly squishy bánh bao who woke up one morning with a face
and decided to keep it. It is warm-hearted and easily moved, and it cries at
ads, at sunsets and at its bank balance, then cheers up the moment someone
mentions snacks. It is a bit lazy, a bit dramatic and always means well: the
friend who says "same" to every relatable post. Its steam curl shows its
mood (lazy wisp when calm, big puffs when excited), which is a free animation
hook for every loop. **Best for:** "how it feels" memes and everyday-life
humour. The design is the simplest of the three, so it reads instantly at
thumbnail size.

## Nha: the snail who carries a tiny house (emotion: shy)
Nha ("nhà" means *home*) is a slow, gentle snail whose shell is a little
house with a red tile roof, a round lit window and a smoking chimney. Nha
is a homebody who would rather stay in than go out, takes everything at its
own pace and hides indoors when people get too loud. Nha is proud of the
cosy place it carries and keeps the window light on for friends. **Best
for:** cozy and lofi loops, "staying in" humour, rainy days. The house
shell links straight to the channel's cozy scenes and could become a
recurring "inside Nha's house" set. Watch-out: the busiest of the three (16
colours, thin eye stalks), so it is the least readable at thumbnail size and the
hardest to animate.

## Dom: the firefly spirit (emotion: flustered)
Dom (from "đom đóm", firefly) is a round little night spirit with big eyes
and a lantern tail that glows brighter when it is happy, nervous or
embarrassed, so it can never hide its feelings. Dom is curious, a little
anxious, awake when everyone else is asleep, and keeps people company
through late-night study sessions. **Best for:** night, lofi and study
content, and the "can't hide my feelings" kind of joke. The glow is a built-in
visual effect for loops. Watch-out: the round body with antennae and wings
reads as "bug/bee" first, so the lantern glow has to carry the identity.

## Notes
- House palette only. Each sprite uses ≤16 colours, uses selective outlines
  in its own dark colour, and has no outline where it touches the ground.
- Naming on images: use plain ASCII (BAO, NHA, DOM). On-image text for the
  channel is English, and the Vietnamese meanings go into captions and lore.
- `studio.review` (uncalibrated) flags orphan pixels on antenna/stalk tips and
  idle "flicker". Both are intended: they are single-pixel tips and
  4-frame wing/steam cycles.
