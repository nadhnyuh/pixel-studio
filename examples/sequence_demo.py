"""12 s lyric-edit demo (preset 'lyric-edit'): five 2 s cuts from three
placeholder 320x320 square masters, lyrics across cuts, 120 BPM grid, end card.

Run from the repo root:  python3 examples/sequence_demo.py
Outputs: examples/out/sequence_16x9.mp4, sequence_9x16.mp4 (silent).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from studio.animate import render_loop  # noqa: E402
from studio.canvas import Canvas  # noqa: E402
from studio.palette import load_palette  # noqa: E402
from studio.parts.light import grade  # noqa: E402
from studio.parts.land import grass_tufts, hill  # noqa: E402
from studio.parts.mountains import haze_band, mountain_range  # noqa: E402
from studio.parts.sky import moon, sky, stars, sun  # noqa: E402
from studio.parts.trees import treeline  # noqa: E402
from studio.parts.water import lake  # noqa: E402
from studio.parts.weather import rain  # noqa: E402
from studio.sequence import Scene, Sequence, beat_grid, render  # noqa: E402

W, H, LOOP = 320, 320, 4      # square master: 16:9 = rows 70-250, 9:16 = cols 70-250
O = 70                         # top of the shared 16:9 band
PAL = load_palette("house")
OUT = ROOT / "examples" / "out"


def night_lake(t):
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, O + 112), "night", seed=2)
    stars(c, (0, 0, W, O + 90), seed=5, density=1 / 90, t=t, period=2.0)
    moon(c, 214, O + 30, r=8)
    mountain_range(c, O + 112, 46, seed=4, depth=0, peaks=4)
    mountain_range(c, O + 112, 26, seed=9, depth=1, peaks=3)
    lake(c, (0, O + 112, W, H - O - 112), seed=1, t=t, period=2.0)
    return c


def sunset_field(t):
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, H), "sunset", seed=6)
    sun(c, 120, O + 128, r=12)
    haze_band(c, O + 128, 12)
    ground = hill(c, O + 150, amp=10, seed=7, depth="mid")
    grass_tufts(c, ground, seed=2, t=t, period=2.0)
    return c


def rain_trees(t):
    c = Canvas(W, H, PAL)
    sky(c, (0, 0, W, H), "night", seed=8)
    ground = hill(c, O + 150, amp=6, seed=11, depth="far")
    treeline(c, ground - 2, seed=4)
    grade(c, "night_2", 0.55, rect=(0, O + 120, W, H - O - 120))
    rain(c, (0, 0, W, H), t=t, seed=3, period=1.0, drops=120)
    return c


def build():
    loops = [render_loop(f, LOOP) for f in (night_lake, sunset_field, rain_trees)]
    scenes = [Scene(loops[0]), Scene(loops[1]), Scene(loops[2]),
              Scene(loops[0][12:] + loops[0][:12]), Scene(loops[1])]   # 5 x 2 s
    # lyrics run on the song's clock, across cuts (reference-study §7)
    lyrics = [(0.5, 2.7, "if only"), (3.2, 5.6, "you knew"), (6.3, 8.9, "how I felt")]
    return Sequence(scenes, preset="lyric-edit", lyrics=lyrics,
                    end_card="fin.", end_seconds=2.0)


if __name__ == "__main__":
    seq = build()
    res = render(seq, OUT / "sequence_16x9.mp4", OUT / "sequence_9x16.mp4",
                 beat_times=beat_grid(120, 0.0, 12))
    for s in res["shots"]:
        print(f"shot {s.index}: {s.start:.3f}-{s.end:.3f}s  text {s.text_in}-{s.text_out}"
              f"  {s.scene.text!r}")
    print(res["16x9"], res["9x16"], f"{res['duration']:.3f}s")
