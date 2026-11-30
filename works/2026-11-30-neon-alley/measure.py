"""Measure the neon-alley loop against reference-study §2 (local helper).

python3 works/2026-11-30-neon-alley/measure.py  -> prints + writes final/review.txt
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from studio.animate import loop_seam_score  # noqa: E402
from studio.export import crop_master  # noqa: E402
from studio.review import cinematic_stats, review, review_sheet  # noqa: E402


def moving(frames):
    d = [(a.data != b.data).mean() for a, b in zip(frames, frames[1:] + frames[:1])]
    return float(np.mean(d)), float(np.max(d))


def edge_density(c, box):
    d = c.data
    e = np.zeros(d.shape, bool)
    e[:, :-1] |= d[:, :-1] != d[:, 1:]
    e[:-1, :] |= d[:-1, :] != d[1:, :]
    x0, y0, x1, y1 = box
    return float(e[y0:y1, x0:x1].mean()), float(e.mean())


def run(frames, write=True, sheet=True):
    import scene
    out = []
    for asp in ("16x9", "9x16"):
        fr = [crop_master(f, asp) for f in frames]
        rep = review(fr, "cinematic")
        st = cinematic_stats(fr)
        mv, mx = moving(fr)
        out.append(f"== {asp} ==\n{rep}\n  moving px/frame: mean {mv:.4f} max {mx:.4f} "
                   f"(target < 0.06)\n  seam score: {loop_seam_score(fr):.3f}")
        if asp == "16x9":
            # text band (lyrics centre, y ~0.495 H): x 100-220, y 80-100 of the crop
            tz, mean = edge_density(fr[0], (100, 78, 220, 102))
            fz, _ = edge_density(fr[0], (30, 20, 140, 90))
            Lt = fr[0].palette.lab[fr[0].data[78:102, 100:220], 0]
            out.append(f"  text band x100-220 y78-102: edge density {tz:.3f} vs frame "
                       f"{mean:.3f} (ratio {tz / mean:.2f}); L mean {Lt.mean():.3f} "
                       f"p90 {np.percentile(Lt, 90):.3f}")
            if sheet:
                review_sheet(fr[0], HERE / "out" / "review_16x9.png", report=rep)
    txt = "\n".join(out)
    if write:
        (HERE / "final").mkdir(exist_ok=True)
        (HERE / "final" / "review.txt").write_text(txt + "\n")
    return txt


if __name__ == "__main__":
    import scene
    frames = scene.main("detail")
    print(run(frames, write="--write" in sys.argv))
