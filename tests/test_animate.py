import pytest

from studio.animate import cycle, loop_seam_score, render_loop, saw, tri, wave
from studio.canvas import Canvas


def scroller(pal, seconds, fps):
    """Wrapping scroll: seamless."""
    def frame(t):
        c = Canvas(48, 8, pal, fill=0)
        off = int(saw(t, seconds) * 48)
        for k in range(0, 48, 8):
            for j in range(3):
                c.rect((k + off + j) % 48, 2, 1, 3, 1)
        return c
    return render_loop(frame, seconds, fps)


def slider(pal, n):
    """A block sliding right without wrapping: jumps back at the seam."""
    return [Canvas(60, 4, pal, fill=0).rect(i, 0, 3, 4, 1) for i in range(n)]


def test_render_loop_count_and_times(pal):
    ts = []
    frames = render_loop(lambda t: ts.append(t) or Canvas(2, 2, pal), 2, 12)
    assert len(frames) == 24 and ts[0] == 0 and ts[-1] == pytest.approx(23 / 12)
    with pytest.raises(ValueError):
        render_loop(lambda t: Canvas(2, 2, pal), 1.05, 12)


def test_periods_must_divide_loop(pal):
    render_loop(lambda t: (wave(t, 2), tri(t, 4), cycle(t, 1, 4)) and Canvas(1, 1, pal), 8, 12)
    with pytest.raises(ValueError):
        render_loop(lambda t: wave(t, 3) and Canvas(1, 1, pal), 8, 12)
    with pytest.raises(ValueError):
        wave(0, 0.7, loop=8)
    assert wave(0.25, 1) == pytest.approx(1.0)      # outside a loop: no check
    assert tri(0, 1) == pytest.approx(1.0) and tri(0.5, 1) == pytest.approx(-1.0)
    assert [cycle(i / 12, 1, 4) for i in range(12)] == [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]


def test_seam_score(pal):
    good = scroller(pal, 4, 12)
    assert loop_seam_score(good) == pytest.approx(0.0, abs=1e-9)
    assert loop_seam_score(slider(pal, 40)) > 1.0
    held = [f for f in good for _ in range(3)]          # poses held 3 frames
    assert loop_seam_score(held) == pytest.approx(0.0, abs=1e-9)
    stall = good + [good[0].copy()]                  # duplicated first frame
    assert loop_seam_score(stall) > 0.9
    static = [Canvas(2, 2, pal, fill=0) for _ in range(4)]
    assert loop_seam_score(static) == 0.0
