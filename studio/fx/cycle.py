"""Colour cycling (Mark Ferrari style): pixels stay put, colours rotate.

Workflow (docs/research/cinematic-techniques.md §8):

1. Reserve cycling slots *after* the base palette with :func:`add_cycle_slots`
   (duplicate hexes are fine: a rain range is ``[bg, bg, bg+1, bg+2, bg]``).
   The slots are recorded in ``palette.meta['cycle_slots']`` so every fx LUT
   skips them (lead rule 2026-11-30).
2. Paint each cycling pixel with its *phase* = a slot index
   (:func:`paint_phase`, :func:`paint_path`).
3. Render: :func:`apply_cycles` per frame, or :func:`render_cycled` for a
   whole seamless loop.

Semantics: with shift ``k`` the pixel painted with slot ``i`` shows the
colour of slot ``i - k`` (``direction=+1``): colours flow from the first
slot toward the last, so paint phases increasing along the flow direction.

Loop rule: a cycle is seamless when ``period_frames`` divides the loop
length. ``period_frames = n * q`` means one step every ``q`` frames.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..animate import ART_FPS, render_loop
from ..canvas import TRANSPARENT, Canvas
from ..palette import Palette


@dataclass(frozen=True)
class CycleSpec:
    """One cycling range.

    Args:
        indices: the slot colour refs in phase order (or a ``(lo, hi)``
            inclusive range from :func:`add_cycle_slots`, see :meth:`slots`).
        period_frames: frames for one full revolution (the shift advances
            ``len(indices)`` times per period, evenly).
        direction: +1 (colours flow first -> last slot) or -1.
        mode: ``'rotate'`` (wrap around) or ``'pingpong'`` (forth and back:
            period covers ``2 * (n - 1)`` steps).
        pattern: optional explicit shift sequence (one full period), e.g.
            ``(0, 0, 0, 1, 0, 2, 0, 0)`` for an irregular lamp flicker; it
            overrides ``mode``.
        mask: optional bool ``(h, w)`` limiting where this range cycles.
    """
    indices: tuple
    period_frames: int
    direction: int = 1
    mode: str = "rotate"
    pattern: tuple | None = None
    mask: object = None
    name: str = ""

    def __post_init__(self):
        object.__setattr__(self, "indices", tuple(self.indices))
        if self.pattern is not None:
            object.__setattr__(self, "pattern", tuple(int(v) for v in self.pattern))
        if self.period_frames < 1:
            raise ValueError("period_frames must be >= 1")
        if self.mode not in ("rotate", "pingpong"):
            raise ValueError("mode must be 'rotate' or 'pingpong'")
        if self.direction not in (1, -1):
            raise ValueError("direction must be +1 or -1")

    @classmethod
    def slots(cls, lo_hi, period_frames: int, **kw) -> "CycleSpec":
        """Spec for the inclusive slot range ``(lo, hi)``."""
        lo, hi = lo_hi
        return cls(tuple(range(lo, hi + 1)), period_frames, **kw)

    def shift(self, frame: int) -> int:
        """Shift (in slots) at ``frame``; periodic in ``period_frames``."""
        n = len(self.indices)
        f = int(frame) % self.period_frames
        if self.pattern is not None:
            k = self.pattern[f * len(self.pattern) // self.period_frames]
        elif self.mode == "pingpong" and n > 1:
            m = 2 * (n - 1)
            s = f * m // self.period_frames
            k = s if s < n else m - s
        else:
            k = f * n // self.period_frames
        return (self.direction * k) % n


def add_cycle_slots(palette: Palette, ranges: dict) -> tuple[Palette, dict]:
    """Append cycling ranges after the base palette.

    Args:
        ranges: ``{name: [colour, ...]}`` - hex strings or refs into
            ``palette`` (so ``['sky_2', 'sky_2', 'rain_1', ...]`` works).
    Returns:
        ``(new_palette, slots)`` with ``slots = {name: (lo, hi)}``; slot
        colours are named ``<name>_c0 ..``. Base indices are unchanged.
    """
    colors, names = list(palette.colors), list(palette.names or
                                               [f"c{i}" for i in range(len(palette))])
    meta = {k: v for k, v in palette.meta.items()}
    slots = {k: tuple(v) for k, v in (meta.get("cycle_slots") or {}).items()}
    for key, cols in ranges.items():
        if key in slots:
            raise ValueError(f"cycle range {key!r} already exists")
        lo = len(colors)
        for c in cols:
            colors.append(palette.colors[palette.index(c)] if not str(c).startswith("#")
                          else c)
        names += [f"{key}_c{i}" for i in range(len(cols))]
        slots[key] = (lo, len(colors) - 1)
    if len(colors) > 255:
        raise ValueError("palette + cycle slots exceed 255 colours (255 = TRANSPARENT)")
    meta["cycle_slots"] = {k: list(v) for k, v in slots.items()}
    name = palette.name if palette.name.endswith("+cyc") else palette.name + "+cyc"
    return Palette(name, colors, names, meta), slots


def cycle_slots(palette: Palette) -> dict:
    """``{name: (lo, hi)}`` cycling ranges recorded on the palette."""
    return {k: tuple(v) for k, v in (palette.meta.get("cycle_slots") or {}).items()}


def cycle_lut(palette: Palette, specs, frame: int) -> np.ndarray:
    """LUT for ``frame`` from specs that have no mask."""
    lut = np.arange(256, dtype=np.uint8)
    used = set()
    for s in specs:
        ids = [palette.index(c) for c in s.indices]
        if used & set(ids):
            raise ValueError("cycle ranges overlap")
        used |= set(ids)
        k = s.shift(frame)
        n = len(ids)
        for i in range(n):
            lut[ids[i]] = ids[(i - k) % n]
    return lut


def apply_cycles(canvas: Canvas, specs, frame: int, inplace: bool = False) -> Canvas:
    """Remap the canvas for ``frame``: each spec rotates its slot colours.
    Returns a new Canvas unless ``inplace``."""
    out = canvas if inplace else canvas.copy()
    pal = canvas.palette
    plain = [s for s in specs if s.mask is None]
    src = canvas.data.copy()
    if plain:
        out.data = cycle_lut(pal, plain, frame)[src]
    for s in specs:
        if s.mask is None:
            continue
        m = np.asarray(s.mask, bool)
        lut = cycle_lut(pal, [s], frame)
        out.data[m] = lut[src[m]]
    return out


def check_loop(specs, n_frames: int) -> None:
    """Raise ValueError if a spec would not close in an ``n_frames`` loop."""
    for s in specs:
        if n_frames % s.period_frames:
            raise ValueError(
                f"cycle {s.name or s.indices[:3]} period {s.period_frames} frames does not "
                f"divide the loop length {n_frames}; the loop would not be seamless")


def render_cycled(scene, specs, seconds: float, fps: int = ART_FPS) -> list:
    """Render a seamless loop with colour cycling.

    Args:
        scene: a Canvas (static art, only colours move) or a callable
            ``t -> Canvas`` (other animation via :func:`animate.render_loop`).
        specs: list of :class:`CycleSpec`.
    Returns:
        list of Canvas (``seconds * fps`` frames).
    """
    n = int(round(seconds * fps))
    check_loop(specs, n)
    fn = scene if callable(scene) else (lambda t: scene)
    return render_loop(lambda t: apply_cycles(fn(t), specs, int(round(t * fps))),
                       seconds, fps)


# --------------------------------------------------------------------------
# phase painting
# --------------------------------------------------------------------------
def paint_phase(canvas: Canvas, slots, rect=None, *, axis: str = "v", band: int = 1,
                offset: int = 0, jitter: int = 0, seed: int = 0, mask=None,
                where=None) -> Canvas:
    """Fill pixels with slot phases so cycling makes them flow.

    Args:
        slots: ``(lo, hi)`` range or a list of slot refs (phase order).
        rect: ``(x, y, w, h)`` (default whole canvas).
        axis: phase grows along ``'v'`` (down: waterfall, rain), ``'h'``
            (right), ``'d'`` (x + y), ``'a'`` (y - x) or ``'water'``
            (``x*3 + y*5`` style shimmer).
        band: px per phase step (2 = slower-looking, wider bands).
        jitter: random 0..jitter phase offset per column (per row for
            ``'h'``) to break up banding (seeded).
        mask: bool ``(h, w)``; where: colour refs - only pixels currently in
            those colours are painted (e.g. turn every ``'water_2'`` pixel
            into shimmer).
    """
    pal = canvas.palette
    if isinstance(slots, tuple) and len(slots) == 2 and all(isinstance(v, int) for v in slots):
        ids = list(range(slots[0], slots[1] + 1))
    else:
        ids = [pal.index(c) for c in slots]
    n = len(ids)
    x, y, w, h = rect or (0, 0, canvas.w, canvas.h)
    yy, xx = np.mgrid[0:canvas.h, 0:canvas.w]
    sel = (xx >= x) & (xx < x + w) & (yy >= y) & (yy < y + h) & (canvas.data != TRANSPARENT)
    if mask is not None:
        sel &= np.asarray(mask, bool)
    if where is not None:
        sel &= np.isin(canvas.data, [canvas._c(c) for c in
                                     (where if isinstance(where, (list, tuple)) else [where])])
    rng = np.random.default_rng(seed)
    jx = rng.integers(0, jitter + 1, canvas.w) if jitter else np.zeros(canvas.w, int)
    jy = rng.integers(0, jitter + 1, canvas.h) if jitter else np.zeros(canvas.h, int)
    if axis == "v":
        ph = yy // band + jx[xx]
    elif axis == "h":
        ph = xx // band + jy[yy]
    elif axis == "d":
        ph = (xx + yy) // band + jx[xx]
    elif axis == "a":
        ph = (yy - xx) // band + jx[xx]
    elif axis == "water":
        ph = (xx * 3 + yy * 5) // band + jx[xx]
    else:
        raise ValueError("axis must be v, h, d, a or water")
    lut = np.array(ids, dtype=np.uint8)
    canvas.data[sel] = lut[(ph[sel] + offset) % n]
    return canvas


def paint_path(canvas: Canvas, points, slots, offset: int = 0) -> Canvas:
    """Paint a path (list of ``(x, y)``, e.g. ``canvas.line_points`` of a
    rain streak) so point ``s`` gets slot ``(s + offset) % n``: one bright
    dot travels along it (rain, snow, sparks, a neon chase)."""
    pal = canvas.palette
    if isinstance(slots, tuple) and len(slots) == 2 and all(isinstance(v, int) for v in slots):
        ids = list(range(slots[0], slots[1] + 1))
    else:
        ids = [pal.index(c) for c in slots]
    n = len(ids)
    for s, (px, py) in enumerate(points):
        if 0 <= px < canvas.w and 0 <= py < canvas.h:
            canvas.data[py, px] = ids[(s + offset) % n]
    return canvas
