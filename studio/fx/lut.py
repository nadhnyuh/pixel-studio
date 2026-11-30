"""Palette remap LUTs: the only way fx change colours (no alpha blending).

A LUT is a ``(256,)`` uint8 array mapping palette index -> palette index;
entry 255 (TRANSPARENT) always maps to itself. Applying one is
``canvas.data = lut[canvas.data]``, so every result stays on the palette.

A :class:`RampMap` is an ordered stack of LUTs, level 1 (weakest) to
level n (strongest). Lighting/fog/vignette functions compute an intensity
field, quantise it into ``steps`` bands (optionally ordered-dithered at the
band edges) and apply ``ramp_map.level(k)`` to the pixels of band ``k``.

Ramps are lists of palette indices ordered dark -> light. Mood palettes
store named ramps in their JSON (``"ramps": {"ambient": [...], ...}``);
:func:`ramps_of` reads them.
"""
from __future__ import annotations

from typing import Iterable, Mapping, Sequence

import numpy as np

from ..canvas import TRANSPARENT
from ..palette import Palette, oklab_to_srgb, srgb_to_oklab

#: OKLab lightness step used when a colour is in no ramp (fallback shading).
FALLBACK_STEP = 0.08


def identity_lut() -> np.ndarray:
    """The do-nothing LUT."""
    return np.arange(256, dtype=np.uint8)


def compose(*luts) -> np.ndarray:
    """``compose(a, b)`` applies ``a`` then ``b``."""
    out = identity_lut()
    for lut in luts:
        out = np.asarray(lut, dtype=np.uint8)[out]
    return out


def palette_lut(palette: Palette, mapping) -> np.ndarray:
    """LUT from an explicit mapping.

    Args:
        mapping: ``{src_ref: dst_ref}`` (names, hex or indices), or a
            callable ``index -> colour ref``. Unlisted colours map to
            themselves.
    """
    lut = identity_lut()
    if callable(mapping):
        for i in range(len(palette)):
            lut[i] = palette.index(mapping(i))
        return lut
    for s, d in dict(mapping).items():
        lut[palette.index(s)] = palette.index(d)
    return lut


def cycle_indices(palette: Palette) -> set[int]:
    """Indices reserved for colour cycling (``meta['cycle_slots']`` =
    ``{name: [lo, hi]}``, inclusive). Lead rule 2026-11-30: no blend op may
    *produce* a cycling slot, and slot pixels are never remapped (that would
    freeze or break their cycle)."""
    out = set()
    for lo, hi in (palette.meta.get("cycle_slots") or {}).values():
        out.update(range(int(lo), int(hi) + 1))
    return out


def base_indices(palette: Palette) -> np.ndarray:
    """Palette indices that are not cycling slots."""
    cyc = cycle_indices(palette)
    return np.array([i for i in range(len(palette)) if i not in cyc], dtype=np.int64)


def _shade(palette, i, delta, allowed):
    """:meth:`Palette.shade` restricted to ``allowed`` indices."""
    L = palette.lab[:, 0]
    cand = allowed[(L[allowed] < L[i] - 0.02) if delta < 0 else (L[allowed] > L[i] + 0.02)]
    if cand.size == 0:
        return i
    target = palette.lab[i] + np.array([delta, 0.0, 0.0])
    return int(cand[np.argmin(((palette.lab[cand] - target) ** 2).sum(-1))])


def ramps_of(palette: Palette) -> dict[str, list[int]]:
    """Named ramps stored in the palette JSON (``meta['ramps']``), as index
    lists dark -> light. Empty dict when the palette has none."""
    raw = palette.meta.get("ramps", {}) or {}
    return {k: [palette.index(c) for c in v] for k, v in raw.items()}


def _ramp_lists(palette, ramps) -> list[list[int]]:
    if ramps is None:
        ramps = ramps_of(palette)
    if isinstance(ramps, Mapping):
        ramps = list(ramps.values())
    out = []
    for r in ramps:
        if isinstance(r, str):            # ramp name
            r = ramps_of(palette)[r]
        out.append([palette.index(c) for c in r])
    return out


def ramp_lut(palette: Palette, steps: int, ramps=None) -> np.ndarray:
    """Shift every colour ``steps`` places along the ramp it belongs to
    (+ = lighter, - = darker), clamped at the ramp ends. A colour in several
    ramps uses the first. Colours in no ramp move to the nearest-hue colour
    about ``steps * FALLBACK_STEP`` lighter/darker (:meth:`Palette.shade`).

    Args:
        ramps: list of ramps (index/colour-ref lists or ramp names), a dict
            of them, or None = the palette's own named ramps.
    """
    lut = identity_lut()
    cyc = cycle_indices(palette)
    seen = set(cyc)                       # cycling slots stay themselves
    allowed = base_indices(palette)
    for r in _ramp_lists(palette, ramps):
        n = len(r)
        for pos, i in enumerate(r):
            if i in seen:
                continue
            seen.add(i)
            lut[i] = r[min(n - 1, max(0, pos + steps))]
    for i in range(len(palette)):
        if i in seen or steps == 0:
            continue
        j = i
        for _ in range(abs(steps)):
            j = _shade(palette, j, FALLBACK_STEP if steps > 0 else -FALLBACK_STEP, allowed)
        lut[i] = j
    return lut


def toward_lut(palette: Palette, target, amount: float, lift: float = 0.0,
               candidates=None, monotone: bool | None = None,
               exclude: Iterable = ()) -> np.ndarray:
    """Mix every colour ``amount`` (0..1) toward ``target`` in OKLab, add
    ``lift`` to lightness, and map back to the nearest palette colour.

    Args:
        target: colour ref, or an RGB triple.
        candidates: colour refs the result may use (each colour may always
            stay itself) - e.g. a warm key ramp + the ambient ramp, so a blue
            wall under an amber lamp never turns grey.
        monotone: if True a colour never gets darker (lights) / never
            lighter when ``lift < 0`` (shadows). Default: True when
            ``lift != 0``, False for pure tints such as fog.
        exclude: colours that map to themselves.

    Cycling slots (:func:`cycle_indices`) are never candidates and always
    map to themselves.
    """
    if monotone is None:
        monotone = lift != 0
    n = len(palette)
    if isinstance(target, (tuple, list, np.ndarray)) and len(target) == 3 \
            and np.asarray(target).dtype.kind in "iuf":
        tl = srgb_to_oklab(np.asarray(target, float))
    else:
        tl = palette.lab[palette.index(target)]
    lab = (1 - amount) * palette.lab + amount * tl
    lab[:, 0] = np.clip(lab[:, 0] + lift, 0, 1)
    lab = srgb_to_oklab(np.clip(np.round(oklab_to_srgb(lab)), 0, 255))
    cyc = cycle_indices(palette)
    base = base_indices(palette)
    cand = (base if candidates is None
            else np.array(sorted({palette.index(c) for c in candidates} - cyc), dtype=np.int64))
    lut = identity_lut()
    L = palette.lab[:, 0]
    for i in range(n):
        if i in cyc:
            continue
        ids = np.union1d(cand, [i])
        if monotone:
            ok = L[ids] >= L[i] - 1e-6 if lift >= 0 else L[ids] <= L[i] + 1e-6
            ids = ids[ok]
        d = ((palette.lab[ids] - lab[i]) ** 2).sum(-1)
        lut[i] = int(ids[np.argmin(d)])
    for e in exclude:
        k = palette.index(e)
        lut[k] = k
    return lut


class RampMap:
    """Stack of LUTs, ``level(1)`` weakest .. ``level(n)`` strongest.
    ``level(0)`` is the identity; levels above ``n`` clamp to ``n``."""

    def __init__(self, luts: Sequence[np.ndarray], name: str = ""):
        if not len(luts):
            raise ValueError("RampMap needs at least one LUT")
        self.luts = [np.asarray(l, dtype=np.uint8).copy() for l in luts]
        for l in self.luts:
            if l.shape != (256,):
                raise ValueError("each LUT must have shape (256,)")
            l[TRANSPARENT] = TRANSPARENT
        self.name = name

    def __len__(self):
        return len(self.luts)

    def __repr__(self):
        return f"RampMap({self.name!r}, {len(self)} levels)"

    def level(self, k: int) -> np.ndarray:
        if k <= 0:
            return identity_lut()
        return self.luts[min(k, len(self.luts)) - 1]

    def apply(self, canvas, k: int = 1, mask=None):
        """Remap the canvas (or the ``mask`` pixels) through level ``k``."""
        lut = self.level(k)
        if mask is None:
            canvas.data = lut[canvas.data]
        else:
            canvas.data[mask] = lut[canvas.data[mask]]
        return canvas

    @classmethod
    def power(cls, lut, n: int, name: str = "") -> "RampMap":
        """Levels = ``lut`` applied 1..n times."""
        out, cur = [], identity_lut()
        for _ in range(n):
            cur = np.asarray(lut, np.uint8)[cur]
            out.append(cur.copy())
        return cls(out, name)


def as_ramp_map(x) -> RampMap:
    """Accept a RampMap, a single LUT (levels = repeated application, up to
    8) or a list of LUTs."""
    if isinstance(x, RampMap):
        return x
    a = np.asarray(x) if not isinstance(x, (list, tuple)) else None
    if a is not None and a.shape == (256,):
        return RampMap.power(a, 8)
    return RampMap(list(x))


# --------------------------------------------------------------------------
# ready-made ramp maps
# --------------------------------------------------------------------------
def shift_ramp(palette: Palette, n: int = 3, ramps=None, direction: int = 1,
               name: str = "") -> RampMap:
    """Level k = every colour ``k`` steps lighter (direction +1) or darker
    (-1) along its own ramp: neutral light / shadow that keeps hue families."""
    return RampMap([ramp_lut(palette, direction * k, ramps) for k in range(1, n + 1)],
                   name or ("light" if direction > 0 else "dark"))


def light_ramp(palette: Palette, n: int = 3, key=None, amount: float = 0.6,
               lift: float = 0.06, ramps=None, candidates=None,
               protect: Iterable = (), name: str = "light") -> RampMap:
    """Coloured light: level k mixes ``amount*k/n`` toward the key colour and
    lifts lightness by ``lift*k``; results never get darker.

    Args:
        key: the light colour - a colour ref, or a ramp name/list of refs
            (then the most saturated colour of its upper half is the target
            and the colours of all the palette's named ramps are the
            candidates). None = neutral light
            (:func:`shift_ramp` along ``ramps``).
        candidates: override which colours lit pixels may become.
    """
    if key is None:
        return shift_ramp(palette, n, ramps, 1, name)
    named = ramps_of(palette)
    if isinstance(key, str) and key in named:
        key = named[key]
    if isinstance(key, (list, tuple)):              # a ramp of colour refs
        kr = [palette.index(c) for c in key]
        if candidates is None:
            candidates = kr + [i for r in named.values() for i in r]
        # target the most saturated colour of the ramp's upper half: lit
        # surfaces take the lamp's hue; the near-white core is only the bulb
        top = kr[len(kr) // 2:]
        C = np.hypot(palette.lab[top, 1], palette.lab[top, 2])
        key = top[int(np.argmax(C))]
    luts = [toward_lut(palette, key, amount * k / n, lift * k, candidates,
                       monotone=True, exclude=protect) for k in range(1, n + 1)]
    return RampMap(luts, name)


def dark_ramp(palette: Palette, n: int = 3, toward=None, amount: float = 0.35,
              drop: float = 0.07, ramps=None, protect: Iterable = (),
              name: str = "dark") -> RampMap:
    """Shadow / vignette: with ``toward`` (e.g. the darkest ambient colour)
    level k mixes ``amount*k/n`` toward it and drops lightness ``drop*k``
    (never lighter); without it, shifts ``k`` steps down the ramps."""
    if toward is None:
        rm = shift_ramp(palette, n, ramps, -1, name)
        for l in rm.luts:
            for p in protect:
                l[palette.index(p)] = palette.index(p)
        return rm
    return RampMap([toward_lut(palette, toward, amount * k / n, -drop * k,
                               monotone=True, exclude=protect)
                    for k in range(1, n + 1)], name)


def fog_ramp(palette: Palette, color, n: int = 3, amount: float = 0.6,
             candidates=None, protect: Iterable = (), name: str = "fog") -> RampMap:
    """Fog / haze: level k mixes ``amount*k/n`` toward the fog colour (dark
    colours rise, bright ones sink: contrast drops with depth)."""
    return RampMap([toward_lut(palette, color, amount * k / n, 0.0, candidates,
                               monotone=False, exclude=protect)
                    for k in range(1, n + 1)], name)
