"""Reusable drawing parts built on studio.canvas (recipes: docs/research/recipes.md).

Every part draws onto a Canvas you pass in (or returns a sprite Canvas),
takes position/size, overridable palette colour names (``colors={...}``,
defaults are house-palette names) and a ``seed``; animated parts take ``t``
and a ``period`` that must divide the loop. Number tags in the code:
``[recipe]`` = from recipes.md, ``[tuned]`` = picked by eye on sample works.

    sky.py        sky(day|sunset|night), stars (twinkle), sun (halo rings), moon
    clouds.py     cumulus / make_cumulus (breathing puffs), cloud_bank (far, flat)
    land.py       hill + hill_profile (atmospheric depth presets), grass_texture,
                  flowers, grass_tufts (wind sway), path (lead-in)
    trees.py      round_tree, pine_tree, blossom_tree (falling petals), treeline,
                  bare_tree (leafless, snow_cap=)
    perspective.py Perspective (1 vanishing point) + ZBuffer (floor/wall/side/box)
    props.py      scooter (side view), bench, chair, lamp_post: upright, grounded
    mountains.py  mountain_range (lit/shadow faces, snow, 3 depth presets), haze_band
    pier.py       pier + post_xs, rowboat, sailboat (bob with t)
    reeds.py      reeds (wind-swayed clump, cattail heads)
    water.py      lake (reflection + ripples + streaks), waterfall
    house.py      house (front view, lit windows + spill, chimney), smoke
    weather.py    rain (2 layers, splashes), snow, moths (orbit a light), fireflies
    light.py      glow (palette-mapped rings, WARM candidates), light_cone, grade
    chibi.py      Chibi spec + chibi / chibi_frames / sheet (24 or 32 px)
    mascots.py    bao, nha, dom mascot candidates + frames()
"""
