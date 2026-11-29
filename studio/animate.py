"""Seamless loops: frames as a function of time.

A loop of ``seconds`` at ``fps`` has ``n = seconds * fps`` frames at
``t = i / fps`` for ``i in range(n)``; frame ``n`` would equal frame 0.
For everything to come back to where it started, every periodic motion
must complete a whole number of cycles in the loop, i.e. its period must
divide the loop length. The helpers below check that while
:func:`render_loop` is running and raise ``ValueError`` otherwise.

Pixel-art defaults (see docs/research/pixel-art-craft.md): animate at
12 fps ("on twos") with 96- or 120-frame loops (8 s / 10 s — many
divisors), and encode MP4 at 24 fps (each art frame shown twice).
Prefer integer pixel offsets (``round``) — fractional motion shimmers.
"""
from __future__ import annotations

import contextvars
import math

import numpy as np

ART_FPS = 12
_LOOP = contextvars.ContextVar("loop_seconds", default=None)
_EPS = 1e-9


def _check(period: float, loop: float | None) -> None:
    if period <= 0:
        raise ValueError("period must be > 0")
    L = loop if loop is not None else _LOOP.get()
    if L is None:
        return
    k = L / period
    if round(k) < 1 or abs(k - round(k)) > 1e-6:
        raise ValueError(f"period {period}s does not divide the loop length {L}s "
                         f"({k:.3f} cycles); the loop would not be seamless")


def _phase(t, period, phase):
    return t / period + phase


def wave(t: float, period: float, phase: float = 0.0, loop: float | None = None) -> float:
    """Sine wave in [-1, 1] with the given ``period`` (seconds) and
    ``phase`` (in cycles, 0..1). Raises if ``period`` does not divide the
    loop (the active :func:`render_loop`, or ``loop`` seconds if given)."""
    _check(period, loop)
    return math.sin(2 * math.pi * _phase(t, period, phase))


def tri(t: float, period: float, phase: float = 0.0, loop: float | None = None) -> float:
    """Triangle wave in [-1, 1] (linear back-and-forth, e.g. bobbing)."""
    _check(period, loop)
    u = (_phase(t, period, phase) + _EPS) % 1.0
    return 4 * abs(u - 0.5) - 1


def saw(t: float, period: float, phase: float = 0.0, loop: float | None = None) -> float:
    """Sawtooth in [0, 1): use ``int(saw(...) * W)`` to scroll a layer of
    width ``W`` that wraps around once per period."""
    _check(period, loop)
    return (_phase(t, period, phase) + _EPS) % 1.0


def cycle(t: float, period: float, n: int, phase: float = 0.0,
          loop: float | None = None) -> int:
    """Index 0..n-1 stepping through ``n`` poses once per ``period``
    (sprite cycles, palette cycling, blinking)."""
    return int(saw(t, period, phase, loop) * n) % n


def render_loop(frame_fn, seconds: float, fps: int = ART_FPS) -> list:
    """Render ``frame_fn(t)`` for each frame of a seamless loop.

    Args:
        frame_fn: callable ``t -> Canvas`` (``t`` in seconds, 0 <= t < seconds).
        seconds: loop length; ``seconds * fps`` must be a whole number.
        fps: art frame rate (default 12).
    Returns:
        list of Canvas, ``seconds * fps`` long.
    """
    n = seconds * fps
    if abs(n - round(n)) > 1e-6 or round(n) < 1:
        raise ValueError(f"seconds*fps = {n} is not a positive whole number of frames")
    n = int(round(n))
    token = _LOOP.set(n / fps)
    try:
        frames = [frame_fn(i / fps) for i in range(n)]
    finally:
        _LOOP.reset(token)
    return frames


def _diff(a, b) -> float:
    ra = a.to_rgba().astype(np.int16)
    rb = b.to_rgba().astype(np.int16)
    return float(np.abs(ra - rb).mean())


def loop_seam_score(frames) -> float:
    """How visible the wrap from the last frame back to the first is.

    The seam (last -> first) should look like an ordinary step of the
    animation. With ``d`` = the frame-to-frame changes inside the loop, the
    score is how far the seam change falls *outside* ``[min(d), max(d)]``,
    divided by ``mean(d)``:

    * 0     seamless (the seam is no bigger or smaller than a normal step,
            held poses included);
    * ~1    e.g. a stall (last frame repeats the first) in steady motion;
    * >1    a visible jump.

    A fully static sequence scores 0. Diffs are mean absolute RGBA differences, so the score
    does not depend on image size.
    """
    if len(frames) < 3:
        raise ValueError("need at least 3 frames")
    d = [_diff(a, b) for a, b in zip(frames, frames[1:])]
    seam = _diff(frames[-1], frames[0])
    mean = sum(d) / len(d)
    if mean == 0:  # all frames identical, so the seam is identical too
        return 0.0
    return max(0.0, seam - max(d), min(d) - seam) / mean
