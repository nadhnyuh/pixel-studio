"""Palettes: index-based colour lists, OKLab nearest-colour matching, ramps.

A :class:`Palette` is an ordered list of up to 255 opaque sRGB colours.
Canvases store *indices* into it; index 255 is reserved for transparency
(see :data:`studio.canvas.TRANSPARENT`).

Colour distance is measured in OKLab (Björn Ottosson, 2020), a perceptual
space where Euclidean distance tracks how different two colours look much
better than RGB distance does.

Palette files live in ``studio/palettes/<name>.json``::

    {"name": "house", "author": "...", "license": "...", "source": "...",
     "colors": ["#1b1421", ...],
     "names":  ["ink", ...]}          # optional, parallel to colors
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

PALETTE_DIR = Path(__file__).parent / "palettes"
MAX_COLORS = 255  # index 255 is TRANSPARENT

# Hue angles (degrees, OKLCh) that hue-shifted ramps lean towards.
WARM_HUE = 95.0    # yellow-ish: highlights
COOL_HUE = 280.0   # blue-violet: shadows


# --------------------------------------------------------------------------
# colour conversions
# --------------------------------------------------------------------------
def hex_to_rgb(h: str) -> tuple[int, int, int]:
    """``'#ffcc00'`` or ``'ffcc00'`` -> ``(255, 204, 0)``."""
    h = h.strip().lstrip("#")
    if len(h) != 6:
        raise ValueError(f"bad hex colour {h!r}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    """``(255, 204, 0)`` -> ``'#ffcc00'``."""
    r, g, b = (int(round(float(v))) for v in rgb[:3])
    return f"#{r:02x}{g:02x}{b:02x}"


def srgb_to_oklab(rgb) -> np.ndarray:
    """sRGB array ``(..., 3)`` in 0..255 -> OKLab array ``(..., 3)`` float64."""
    c = np.asarray(rgb, dtype=np.float64)[..., :3] / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    ], axis=-1)


def oklab_to_linear(lab) -> np.ndarray:
    """OKLab ``(..., 3)`` -> *linear* sRGB ``(..., 3)`` (may leave 0..1)."""
    lab = np.asarray(lab, dtype=np.float64)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return np.stack([
        +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    ], axis=-1)


def oklab_to_srgb(lab) -> np.ndarray:
    """OKLab ``(..., 3)`` -> sRGB float ``(..., 3)`` in 0..255 (clipped)."""
    lin = np.clip(oklab_to_linear(lab), 0.0, 1.0)
    c = np.where(lin <= 0.0031308, lin * 12.92,
                 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    return c * 255.0


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
class Palette:
    """Ordered list of opaque colours addressed by index.

    Args:
        name: palette identifier.
        colors: list of hex strings (``'#rrggbb'``), at most 255.
        names: optional list of colour names parallel to ``colors``
            (lets you write ``pal['grass_2']`` instead of a raw index).
        meta: free-form dict (author, license, source...).

    Attributes:
        rgb: ``(n, 3)`` uint8 array.  lab: ``(n, 3)`` OKLab float array.
    """

    def __init__(self, name: str, colors, names=None, meta=None):
        colors = [rgb_to_hex(hex_to_rgb(c)) for c in colors]
        if not 1 <= len(colors) <= MAX_COLORS:
            raise ValueError(f"palette needs 1..{MAX_COLORS} colours")
        if names is not None and len(names) != len(colors):
            raise ValueError("names must be parallel to colors")
        self.name = name
        self.colors = colors
        self.names = list(names) if names else []
        self.meta = dict(meta or {})
        self.rgb = np.array([hex_to_rgb(c) for c in colors], dtype=np.uint8)
        self.lab = srgb_to_oklab(self.rgb)
        self._by_name = {n: i for i, n in enumerate(self.names)}

    def __len__(self):
        return len(self.colors)

    def __repr__(self):
        return f"Palette({self.name!r}, {len(self)} colours)"

    def __getitem__(self, key) -> int:
        """Resolve a colour reference to an index: int, name or hex."""
        return self.index(key)

    def index(self, key) -> int:
        """Return the index for ``key``: an int, a colour name, or a hex
        string (exact match first, otherwise the nearest colour)."""
        if isinstance(key, (int, np.integer)):
            k = int(key)
            if not 0 <= k < len(self):
                raise IndexError(f"colour index {k} out of range")
            return k
        if isinstance(key, str):
            if key in self._by_name:
                return self._by_name[key]
            if len(key.lstrip("#")) == 6:
                try:
                    hx = rgb_to_hex(hex_to_rgb(key))
                except ValueError:
                    hx = None
                if hx is not None:
                    if hx in self.colors:
                        return self.colors.index(hx)
                    return int(self.nearest(hex_to_rgb(hx)))
            raise KeyError(f"no colour named {key!r} in palette {self.name}")
        raise TypeError(f"bad colour reference {key!r}")

    def nearest(self, rgb) -> np.ndarray:
        """Vectorised nearest palette index in OKLab.

        Args:
            rgb: array-like ``(..., 3)`` or ``(..., 4)`` with values 0..255.
                With 4 channels, pixels whose alpha < 128 map to 255
                (transparent).
        Returns:
            uint8 array of shape ``rgb.shape[:-1]`` (a 0-d array for one
            colour). Ties resolve to the lowest index (deterministic).
        """
        arr = np.asarray(rgb)
        shape = arr.shape[:-1]
        flat = arr.reshape(-1, arr.shape[-1])
        out = np.empty(flat.shape[0], dtype=np.uint8)
        pal = self.lab
        step = 1 << 18
        for i in range(0, flat.shape[0], step):
            lab = srgb_to_oklab(flat[i:i + step, :3])
            d = ((lab[:, None, :] - pal[None, :, :]) ** 2).sum(-1)
            out[i:i + step] = np.argmin(d, axis=1)
        if flat.shape[1] == 4:
            out[flat[:, 3] < 128] = 255
        return out.reshape(shape)

    def lightness(self, idx) -> float:
        """OKLab lightness (0..1) of colour ``idx``."""
        return float(self.lab[self.index(idx), 0])

    def darkest(self) -> int:
        """Index of the darkest colour."""
        return int(np.argmin(self.lab[:, 0]))

    def lightest(self) -> int:
        """Index of the lightest colour."""
        return int(np.argmax(self.lab[:, 0]))

    def shade(self, idx, delta: float = -0.15) -> int:
        """Nearest *other* palette colour that is darker (delta < 0) or
        lighter (delta > 0) than ``idx`` by about ``delta`` OKLab lightness,
        keeping the hue as close as possible. Returns ``idx`` itself if no
        colour lies in that direction."""
        i = self.index(idx)
        L = self.lab[:, 0]
        cand = np.where((L < L[i] - 0.02) if delta < 0 else (L > L[i] + 0.02))[0]
        if cand.size == 0:
            return i
        target = self.lab[i] + np.array([delta, 0.0, 0.0])
        d = ((self.lab[cand] - target) ** 2).sum(-1)
        return int(cand[np.argmin(d)])

    def to_json(self) -> dict:
        """Serialisable dict in the palette-file format."""
        d = {"name": self.name, **self.meta, "colors": list(self.colors)}
        if self.names:
            d["names"] = list(self.names)
        return d


def list_palettes() -> list[str]:
    """Names of the palettes shipped in ``studio/palettes``."""
    return sorted(p.stem for p in PALETTE_DIR.glob("*.json"))


def load_palette(name: str) -> Palette:
    """Load ``studio/palettes/<name>.json`` (or a path to a JSON file)."""
    p = Path(name)
    if p.suffix != ".json":
        p = PALETTE_DIR / f"{name}.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    meta = {k: v for k, v in data.items() if k not in ("name", "colors", "names")}
    return Palette(data.get("name", p.stem), data["colors"], data.get("names"), meta)


# --------------------------------------------------------------------------
# ramps
# --------------------------------------------------------------------------
def _in_gamut(lab) -> bool:
    lin = oklab_to_linear(lab)
    return bool(np.all(lin >= -1e-6) and np.all(lin <= 1 + 1e-6))


def _lch_to_lab(L, C, h_deg):
    h = math.radians(h_deg)
    return np.array([L, C * math.cos(h), C * math.sin(h)])


def _gamut_fit(L, C, h):
    """Reduce chroma (binary search) until the colour fits in sRGB."""
    if _in_gamut(_lch_to_lab(L, C, h)):
        return _lch_to_lab(L, C, h)
    lo, hi = 0.0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if _in_gamut(_lch_to_lab(L, mid, h)):
            lo = mid
        else:
            hi = mid
    return _lch_to_lab(L, lo, h)


def lch_hex(L: float, C: float, h: float) -> str:
    """OKLCh -> '#rrggbb', chroma reduced until the colour fits sRGB."""
    rgb = np.clip(np.round(oklab_to_srgb(_gamut_fit(L, C, h))), 0, 255).astype(int)
    return rgb_to_hex(rgb)


def palette_from_lch(name: str, spec, ramps=None, meta=None) -> "Palette":
    """Build a Palette from ``[(colour_name, L, C, h_deg), ...]`` (OKLCh recipe).

    ``ramps`` = optional ``{ramp: [colour names]}``; ``meta`` = extra dict."""
    spec = list(spec)
    m = dict(meta or {})
    if ramps:
        m["ramps"] = {k: list(v) for k, v in ramps.items()}
    return Palette(name, [lch_hex(L, C, h) for _, L, C, h in spec], [s[0] for s in spec], m)


def _toward(h, target, amount):
    """Rotate hue ``h`` toward ``target`` by ``amount`` degrees (no overshoot)."""
    diff = (target - h + 180.0) % 360.0 - 180.0
    step = max(-amount, min(amount, diff))
    return (h + step) % 360.0


def ramp(base_hex: str, n: int = 5, hue_shift: float = 20.0,
         spread: float = 0.55, sat_falloff: float = 0.35) -> list[str]:
    """Hue-shifted colour ramp, ordered dark -> light.

    Classic pixel-art shading: shadows are not just darker, they lean
    toward blue-violet; highlights lean toward yellow, and saturation is
    highest in the mid-tones. Works in OKLCh so lightness steps look even.

    Args:
        base_hex: the mid-tone; it appears unchanged at index ``n // 2``.
        n: number of colours (>= 1).
        hue_shift: max hue rotation in degrees at each end of the ramp.
        spread: total OKLab lightness span of the ramp (clamped to 0.08..0.98).
        sat_falloff: fraction of chroma removed at the extremes.
    Returns:
        list of ``n`` hex strings (deterministic).
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    lab0 = srgb_to_oklab(np.array(hex_to_rgb(base_hex), dtype=float))
    L0, a0, b0 = (float(v) for v in lab0)
    C0 = math.hypot(a0, b0)
    h0 = math.degrees(math.atan2(b0, a0)) % 360.0
    c = n // 2
    lo = max(0.08, L0 - spread / 2)
    hi = min(0.98, L0 + spread / 2)
    out = []
    for k in range(n):
        if k == c:
            out.append(rgb_to_hex(hex_to_rgb(base_hex)))
            continue
        if k < c:
            u = (c - k) / c                     # 0..1 toward darkest
            L = L0 - (L0 - lo) * u
            h = _toward(h0, COOL_HUE, hue_shift * u)
        else:
            u = (k - c) / (n - 1 - c)           # 0..1 toward lightest
            L = L0 + (hi - L0) * u
            h = _toward(h0, WARM_HUE, hue_shift * u)
        C = C0 * (1.0 - sat_falloff * u * u)
        out.append(rgb_to_hex(oklab_to_srgb(_gamut_fit(L, C, h))))
    return out
