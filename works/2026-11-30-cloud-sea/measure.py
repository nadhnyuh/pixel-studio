"""Numbers from docs/research/reference-study.md §2 (+ cinematic-techniques §12)
measured on a 1x Canvas. Local helper for this work (studio.review has no
'cinematic' kind yet); proposed for studio.review in notes.md.
"""
import numpy as np

from studio.canvas import TRANSPARENT
from studio.fx.lut import base_indices


def lab_of(c):
    pal = c.palette
    lab = pal.lab[np.minimum(c.data, len(pal) - 1)]
    return lab


def lch(c):
    lab = lab_of(c)
    L = lab[..., 0]
    C = np.hypot(lab[..., 1], lab[..., 2])
    h = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    return L, C, h


def hue_family(C, h, arc=90.0):
    """Best chroma-weighted share inside an `arc`-degree window; returns (share, centre)."""
    w = C.ravel()
    hh = h.ravel()
    best, centre = 0.0, 0.0
    tot = w.sum() + 1e-9
    for c0 in range(0, 360, 2):
        d = np.abs((hh - c0 + 180) % 360 - 180)
        s = w[d <= arc / 2].sum() / tot
        if s > best:
            best, centre = s, c0
    return best, centre


def accent_mask(L, C, h, hmin=20, hmax=110, cmin=0.12, lmin=0.6):
    return (h >= hmin) & (h <= hmax) & (C >= cmin) & (L >= lmin)


def edge_density(data):
    d = np.zeros(data.shape, bool)
    d[:, :-1] |= data[:, :-1] != data[:, 1:]
    d[:-1, :] |= data[:-1, :] != data[1:, :]
    return d


def measure(c, focal=None, text=None):
    """Dict of reference-study §2 numbers. focal/text: (x, y, w, h)."""
    L, C, h = lch(c)
    n = L.size
    rgb = c.palette.rgb[np.minimum(c.data, len(c.palette) - 1)].reshape(-1, 3)
    vals, counts = np.unique(rgb, axis=0, return_counts=True)
    out = {}
    out["colours_used"] = int(len(vals))
    out["colours_ge_0.2pct"] = int((counts >= 0.002 * n).sum())
    out["pct_L<0.25"] = 100 * (L < 0.25).mean()
    out["pct_L<0.40"] = 100 * (L < 0.40).mean()
    out["pct_L>0.75"] = 100 * (L > 0.75).mean()
    out["L_min"] = float(L.min())
    out["L_p05"], out["L_med"], out["L_p99"] = (float(np.quantile(L, q)) for q in (0.05, 0.5, 0.99))
    out["C_mean"] = float(C.mean())
    dark = L < 0.35
    out["C_dark"] = float(C[dark].mean()) if dark.any() else 0.0
    out["C_light"] = float(C[L > 0.6].mean()) if (L > 0.6).any() else 0.0
    out["pct_C>0.12"] = 100 * (C > 0.12).mean()
    fam, centre = hue_family(C, h)
    out["hue_family_90"] = fam
    out["hue_centre"] = centre
    am = accent_mask(L, C, h)
    out["accent_pct"] = 100 * am.mean()
    if am.any():
        out["accent_C"] = float(C[am].mean())
        out["accent_L"] = float(L[am].mean())
        out["accent_h"] = float(np.degrees(np.arctan2(np.sin(np.radians(h[am])).mean(),
                                                       np.cos(np.radians(h[am])).mean())) % 360)
        out["accent_minus_median_L"] = out["accent_L"] - out["L_med"]
        out["accent_vs_family_deg"] = float(abs((out["accent_h"] - centre + 180) % 360 - 180))
        ys, xs = np.nonzero(am)
        out["accent_bbox"] = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    # top 1% brightest inside focal
    thr = np.quantile(L, 0.99)
    top = L >= thr
    ed = edge_density(c.data)
    out["edge_mean"] = float(ed.mean())
    if focal:
        x, y, w, hh = focal
        m = np.zeros(L.shape, bool)
        m[y:y + hh, x:x + w] = True
        out["top1pct_in_focal"] = float((top & m).sum() / max(top.sum(), 1))
        out["edge_focal_ratio"] = float(ed[m].mean() / max(ed.mean(), 1e-9))
    if text:
        x, y, w, hh = text
        out["edge_text_ratio"] = float(ed[y:y + hh, x:x + w].mean() / max(ed.mean(), 1e-9))
        out["L_text_mean"] = float(L[y:y + hh, x:x + w].mean())
    # rows-of-thirds dark framing
    hgt, wid = L.shape
    out["dark<0.2_bottom20"] = 100 * (L[int(hgt * 0.8):] < 0.2).mean()
    return out


def motion(frames):
    """Per-frame changed fraction (mean, max) and ever-changed fraction."""
    a = np.stack([f.data for f in frames])
    ch = a != np.roll(a, -1, axis=0)
    per = ch.reshape(len(frames), -1).mean(1)
    ever = ch.any(0).mean()
    return {"motion_mean_pct": 100 * per.mean(), "motion_max_pct": 100 * per.max(),
            "ever_changed_pct": 100 * ever}


def fmt(d):
    lines = []
    for k, v in d.items():
        if isinstance(v, float):
            lines.append(f"{k:24s} {v:.3f}")
        else:
            lines.append(f"{k:24s} {v}")
    return "\n".join(lines)
