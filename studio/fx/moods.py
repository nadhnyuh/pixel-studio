"""Mood palettes for cinematic scenes (``studio/palettes/mood-*.json``).

Built from the nine generalised recipes of docs/research/reference-study.md
§4 (OKLCh-measured, no single artwork's colours) plus a neon alley from
cinematic-techniques.md §11 template 2. Each recipe gives a base (ambient)
ramp and an accent ramp; this module expands them to 24-40 base colours:

    ambient   recipe base ramp + OKLab midpoints between steps (depth layers)
    key       "lit" bridge colours (ambient pulled toward the light's hue,
              reference-study §3: lit surfaces take the lamp's hue) + accent,
              dark -> light: pass ``key='key'`` to :func:`fx.light_ramp`
    accent    the recipe's accent ramp (0.2-1% of the frame)
    fog       desaturated ambient-hue haze ramp (cinematic §2: own 4-step ramp)
    material  one secondary material ramp (wood, foliage, stone...)
    (+ extra named ramps per recipe: grass, counter, accent2)

Regenerate the JSON files with ``python3 -m studio.fx.moods`` (deterministic;
a test checks the files match). Licence CC0 (original to this repository).
"""
from __future__ import annotations

import json

import numpy as np

from ..palette import PALETTE_DIR, hex_to_rgb, oklab_to_srgb, ramp, rgb_to_hex, srgb_to_oklab

#: name -> recipe. ``base``/``accent`` hexes from reference-study §4 [M->S];
#: ``material`` mid-tone and extras are ours [S].
MOODS = {
    "indigo-window": dict(
        recipe=1, mood="night", use="night houses and streets, one warm window",
        base=["#02030c", "#06091e", "#0e132f", "#192241", "#28365a", "#405677"],
        accent=["#ae5528", "#e68c2c", "#fadb90"], material="#4a3a3e"),
    "night-blue-snow": dict(
        recipe=2, mood="night", use="snowy night, street lamp; snow is blue, not white",
        base=["#000418", "#001339", "#062b5f", "#244f7c", "#50799b", "#83a3bb"],
        accent=["#b47825", "#e5bf6d", "#f7efd1"], material="#3b3a4a"),
    "starry-field": dict(
        recipe=3, mood="night", use="saturated night sky, stars, field silhouette",
        base=["#030309", "#010418", "#010f51", "#022187", "#013abd"],
        accent=["#4cd1ee", "#e6f4fe"], material="#0f2a3a"),
    "red-noir": dict(
        recipe=4, mood="night", use="near-black neutral + one red (noir)",
        base=["#040305", "#08060c", "#110a13", "#28171f", "#442a30"],
        accent=["#79191b", "#c2181d", "#ef5b36"], material="#3a3436"),
    "sunset-cloudsea": dict(
        recipe=5, mood="day", use="sunset over a cloud sea, mountains; warm only on rims",
        base=["#0c0b1a", "#1b1c36", "#2b3259", "#474980", "#7b63a3"],
        accent=["#dd7767", "#f5a06f", "#fcd08b", "#fcf2cd"], material="#5e4a6e"),
    "cozy-amber-interior": dict(
        recipe=6, mood="night", use="room at night, desk lamp; window is the cool counterweight",
        base=["#040301", "#0b0703", "#1b1207", "#302011", "#4c3521"],
        accent=["#ad5622", "#db8833", "#f2c275", "#f9ebbe"], material="#5a4636",
        extra={"counter": ["#1e3840", "#355f6a", "#5c8a92"]}),
    "emerald-night": dict(
        recipe=7, mood="night", use="night forest / lotus pond, fireflies",
        base=["#000406", "#000c0e", "#001b1b", "#032d29", "#144738", "#2e663c"],
        accent=["#419547", "#b7df6b", "#efe9c3"], material="#3d3a2c"),
    "pastel-day": dict(
        recipe=8, mood="day", use="big pastel sky, cream clouds, grass; keep ~5% dark anchor",
        base=["#103243", "#00656a", "#1b8fa5", "#5db2cc", "#a6d3df", "#f3efdc"],
        accent=["#c9a522", "#f2cf3b", "#fbeaa0"], material="#8a6a52",
        extra={"grass": ["#1f4a33", "#337344", "#60a750", "#a2ce72", "#d3eaa0"]}),
    "dusk-teal": dict(
        recipe=9, mood="night", use="rainy street at dusk, sodium lamps (teal vs orange)",
        base=["#010408", "#05101c", "#0d2436", "#1c4351", "#376c79", "#5a909d"],
        accent=["#d55c13", "#f5a33a", "#fbd79a"], material="#2f3438",
        extra={"accent2": ["#7a1c22", "#c92f33"]}),
    "neon-rain-alley": dict(
        recipe=None, mood="night", use="neon alley in rain: indigo ambient, magenta + small cyan",
        base=["#03030d", "#0a0a22", "#15143a", "#231f52", "#36306c", "#4f4889"],
        accent=["#8a1f6e", "#d63ca8", "#ff9fe0"], material="#2c2a3a",
        extra={"accent2": ["#1d6f86", "#35c2d6", "#b8f6f2"]}),
}

KEY_BRIDGE = ((0.30, 0.25), (0.45, 0.40), (0.62, 0.55), (0.80, 0.70))  #: (ambient pos, mix) [S]
FOG_L = (0.30, 0.40, 0.50, 0.60)        #: fog ramp lightness, night [S]
FOG_L_DAY = (0.55, 0.65, 0.75, 0.85)    #: fog ramp lightness, day [S]
FOG_CHROMA = 0.45                       #: fog keeps this share of ambient chroma [S]


def _lab(h):
    return srgb_to_oklab(np.array(hex_to_rgb(h), float))


def _hex(lab):
    return rgb_to_hex(np.clip(np.round(oklab_to_srgb(lab)), 0, 255))


def _densify(ramp_hex):
    """Insert an OKLab midpoint between consecutive steps (n -> 2n-1)."""
    out = []
    for a, b in zip(ramp_hex, ramp_hex[1:]):
        out += [a, _hex((_lab(a) + _lab(b)) / 2)]
    return out + [ramp_hex[-1]]


def _uniq(seq):
    seen, out = set(), []
    for c in seq:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def build_mood(name: str) -> dict:
    """Palette-file dict for mood ``name`` (see :data:`MOODS`)."""
    r = MOODS[name]
    amb = _densify(r["base"])
    acc = list(r["accent"])
    mid = _lab(acc[len(acc) // 2])
    bridge = []
    for pos, amt in KEY_BRIDGE:
        a = _lab(amb[min(len(amb) - 1, int(round(pos * (len(amb) - 1))))])
        bridge.append(_hex((1 - amt) * a + amt * mid))
    key = sorted(_uniq(bridge + acc), key=lambda h: _lab(h)[0])
    amb_lab = np.array([_lab(h) for h in amb])
    C = np.hypot(amb_lab[:, 1], amb_lab[:, 2])
    hue = np.arctan2((amb_lab[:, 2] * C).sum(), (amb_lab[:, 1] * C).sum())
    cf = float(np.median(C)) * FOG_CHROMA
    fog = [_hex(np.array([L, cf * np.cos(hue), cf * np.sin(hue)]))
           for L in (FOG_L if r["mood"] == "night" else FOG_L_DAY)]
    mat = ramp(r["material"], 5, hue_shift=18, spread=0.4)
    ramps = {"ambient": amb, "key": key, "accent": acc, "fog": fog, "material": mat}
    for k, v in (r.get("extra") or {}).items():
        ramps[k] = list(v)
    # name each colour after the first ramp it appears in, accent before key
    # (so the lamp colours are acc_0.. and the bridges key_0..)
    order = ["ambient", "accent"] + [k for k in ramps if k not in ("ambient", "accent", "key")] \
        + ["key"]
    colors = _uniq([c for k in order for c in ramps[k]])
    names, seen = [], {}
    short = {"ambient": "amb", "key": "key", "accent": "acc", "fog": "fog", "material": "mat"}
    for k in order:
        i = 0
        for c in ramps[k]:
            if c not in seen:
                seen[c] = f"{short.get(k, k)}_{i}"
                names.append(seen[c])
                i += 1
    ramps = {k: ramps[k] for k in ["ambient", "key", "accent", "fog", "material"]
             + [k for k in ramps if k not in ("ambient", "key", "accent", "fog", "material")]}
    named = {k: [seen[c] for c in v] for k, v in ramps.items()}
    return {
        "name": f"mood-{name}",
        "author": "Pixel Studio (original)",
        "license": "CC0-1.0 (original work of this repository; free to use)",
        "source": (f"studio/fx/moods.py from docs/research/reference-study.md §4 recipe "
                   f"{r['recipe']}" if r["recipe"] else
                   "studio/fx/moods.py, cinematic-techniques.md §11 template 2"),
        "mood": r["mood"],
        "use": r["use"],
        "notes": "ramps dark->light; ambient owns >=80% of chroma, accent 0.2-1% of the frame",
        "ramps": named,
        "colors": colors,
        "names": names,
    }


def write_moods() -> list:
    """(Re)write every ``studio/palettes/mood-*.json``; returns the paths."""
    out = []
    for n in MOODS:
        p = PALETTE_DIR / f"mood-{n}.json"
        p.write_text(json.dumps(build_mood(n), indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
        out.append(p)
    return out


if __name__ == "__main__":
    for p in write_moods():
        print(p)
