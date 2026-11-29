"""Canvas: an indexed pixel grid with pixel-art drawing primitives.

Pixels are palette indices stored in a ``(h, w)`` uint8 numpy array
(``canvas.data``); :data:`TRANSPARENT` (255) means empty. Every drawing
method takes a colour reference ``c`` that may be an int index, a palette
colour name (``'grass_2'``) or a hex string, and returns ``self`` so calls
can be chained. Drawing outside the canvas is silently clipped.

All randomness is seeded, so the same calls always give the same pixels.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from .palette import Palette

TRANSPARENT = 255

_BAYER2 = np.array([[0, 2], [3, 1]])


def _bayer(n: int) -> np.ndarray:
    m = _BAYER2
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return m


#: Threshold matrices for ordered dithering, values in (0, 1).
MATRICES = {k: (_bayer(n) + 0.5) / (n * n)
            for k, n in (("bayer2", 2), ("bayer4", 4), ("bayer8", 8))}
MATRICES["none"] = np.array([[0.5]])


def line_points(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Integer points of a pixel-art line from (x0, y0) to (x1, y1).

    Exactly one pixel per step of the major axis (so 8-connected, never a
    doubled L-corner), with the minor axis split into runs that are as even
    as possible: ``(0,0)-(17,5)`` gives six runs of 3. This "clean run"
    look is what pixel artists draw by hand; plain Bresenham centres the
    line and gives ragged ends (2,4,3,3,...).
    """
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx, sy = (1 if x1 >= x0 else -1), (1 if y1 >= y0 else -1)
    if dx >= dy:
        return [(x0 + sx * i, y0 + sy * (i * (dy + 1) // (dx + 1))) for i in range(dx + 1)]
    return [(x0 + sx * (j * (dx + 1) // (dy + 1)), y0 + sy * j) for j in range(dy + 1)]


def pixel_perfect(points: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Remove L-shaped corner pixels from an 8-connected path.

    If ``a, b, c`` are consecutive and ``a``/``c`` touch diagonally while
    ``b`` touches both orthogonally, ``b`` is the "doubled" corner pixel
    that makes lines look thick; it is dropped.
    """
    out: list[tuple[int, int]] = []
    for p in points:
        if out and out[-1] == p:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            if (abs(a[0] - p[0]) == 1 and abs(a[1] - p[1]) == 1
                    and (b[0] == a[0] or b[1] == a[1])
                    and (b[0] == p[0] or b[1] == p[1])):
                out.pop()
        out.append(p)
    return out


def ellipse_points(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Outline points of the ellipse inscribed in the inclusive box
    ``(x0, y0)-(x1, y1)``. Mirror-symmetric by construction (each step
    plots all four quadrants); handles even and odd sizes.

    Algorithm: A. Zingl, "A Rasterizing Algorithm for Drawing Curves" (2012).
    """
    a, b = abs(x1 - x0), abs(y1 - y0)
    b1 = b & 1
    dx = 4 * (1 - a) * b * b
    dy = 4 * (b1 + 1) * a * a
    err = dx + dy + b1 * a * a
    x0, x1 = min(x0, x1), max(x0, x1)
    y0 = min(y0, y1) + (b + 1) // 2
    y1 = y0 - b1
    a8, b8 = 8 * a * a, 8 * b * b
    pts = set()
    while True:
        pts.update({(x1, y0), (x0, y0), (x0, y1), (x1, y1)})
        e2 = 2 * err
        if e2 <= dy:
            y0 += 1
            y1 -= 1
            dy += a8
            err += dy
        if e2 >= dx or 2 * err > dy:
            x0 += 1
            x1 -= 1
            dx += b8
            err += dx
        if x0 > x1:
            break
    while y0 - y1 <= b:  # finish the tips of very flat ellipses
        pts.update({(x0 - 1, y0), (x1 + 1, y0), (x0 - 1, y1), (x1 + 1, y1)})
        y0 += 1
        y1 -= 1
    return sorted(pts)


class Canvas:
    """Indexed pixel canvas.

    Args:
        w, h: size in pixels.
        palette: :class:`~studio.palette.Palette` the indices refer to.
        fill: initial colour (default transparent).
    """

    def __init__(self, w: int, h: int, palette: Palette, fill=TRANSPARENT):
        self.w, self.h = int(w), int(h)
        self.palette = palette
        self.data = np.full((self.h, self.w), TRANSPARENT, dtype=np.uint8)
        if fill != TRANSPARENT:
            self.data[:] = self._c(fill)

    def __repr__(self):
        return f"Canvas({self.w}x{self.h}, {self.palette.name})"

    # -- helpers -----------------------------------------------------------
    def _c(self, c) -> int:
        if isinstance(c, (int, np.integer)) and int(c) == TRANSPARENT:
            return TRANSPARENT
        return self.palette.index(c)

    def _plot(self, pts, c) -> None:
        if not pts:
            return
        p = np.asarray(list(pts), dtype=np.int64).reshape(-1, 2)
        ok = (p[:, 0] >= 0) & (p[:, 0] < self.w) & (p[:, 1] >= 0) & (p[:, 1] < self.h)
        p = p[ok]
        self.data[p[:, 1], p[:, 0]] = c

    def _region(self, rect):
        x, y, w, h = (int(v) for v in rect)
        xa, ya = max(x, 0), max(y, 0)
        xb, yb = min(x + w, self.w), min(y + h, self.h)
        return x, y, w, h, xa, ya, xb, yb

    def _only_mask(self, view, only):
        if only is None:
            return np.ones(view.shape, dtype=bool)
        ids = [self._c(o) for o in (only if isinstance(only, (list, tuple, set)) else [only])]
        return np.isin(view, ids)

    # -- pixels ------------------------------------------------------------
    def px(self, x: int, y: int, c) -> "Canvas":
        """Set one pixel."""
        self._plot([(int(x), int(y))], self._c(c))
        return self

    def get(self, x: int, y: int) -> int:
        """Index at ``(x, y)``; TRANSPARENT outside the canvas."""
        if 0 <= x < self.w and 0 <= y < self.h:
            return int(self.data[y, x])
        return TRANSPARENT

    def clear(self, c=TRANSPARENT) -> "Canvas":
        """Fill the whole canvas with ``c``."""
        self.data[:] = self._c(c)
        return self

    def replace(self, src, dst) -> "Canvas":
        """Swap every pixel of colour ``src`` to ``dst`` (palette swaps)."""
        s, d = self._c(src), self._c(dst)
        self.data[self.data == s] = d
        return self

    # -- shapes ------------------------------------------------------------
    def rect(self, x: int, y: int, w: int, h: int, c, fill: bool = True) -> "Canvas":
        """Axis-aligned rectangle; ``fill=False`` draws a 1px border."""
        c = self._c(c)
        _, _, _, _, xa, ya, xb, yb = self._region((x, y, w, h))
        if xa >= xb or ya >= yb:
            return self
        if fill:
            self.data[ya:yb, xa:xb] = c
        else:
            x1, y1 = x + w - 1, y + h - 1
            pts = [(i, y) for i in range(x, x1 + 1)] + [(i, y1) for i in range(x, x1 + 1)]
            pts += [(x, j) for j in range(y, y1 + 1)] + [(x1, j) for j in range(y, y1 + 1)]
            self._plot(pts, c)
        return self

    def line(self, x0: int, y0: int, x1: int, y1: int, c) -> "Canvas":
        """Straight 1px pixel-art line: no doubled corners, even run lengths
        (see :func:`line_points`)."""
        self._plot(line_points(x0, y0, x1, y1), self._c(c))
        return self

    def polyline(self, points, c, closed: bool = False) -> "Canvas":
        """Connected line segments with pixel-perfect joints (L-shaped
        corner pixels removed, also where segments meet)."""
        pts = [(int(round(x)), int(round(y))) for x, y in points]
        if closed and pts:
            pts = pts + [pts[0]]
        path: list[tuple[int, int]] = []
        for a, b in zip(pts, pts[1:]):
            path += line_points(*a, *b)
        if len(pts) == 1:
            path = pts
        path = pixel_perfect(path)
        if closed and len(path) > 3:  # also clean the corner at the seam
            path = pixel_perfect(path[-2:-1] + path)[1:]
        self._plot(path, self._c(c))
        return self

    def ellipse(self, x: int, y: int, w: int, h: int, c, fill: bool = False) -> "Canvas":
        """Ellipse inscribed in the box ``(x, y, w, h)``; symmetric for any
        size (even sizes have a 2px flat top/bottom)."""
        if w <= 0 or h <= 0:
            return self
        c = self._c(c)
        pts = ellipse_points(x, y, x + w - 1, y + h - 1)
        if fill:
            rows: dict[int, list[int]] = {}
            for px_, py_ in pts:
                r = rows.setdefault(py_, [px_, px_])
                r[0], r[1] = min(r[0], px_), max(r[1], px_)
            pts = [(i, j) for j, (a, b) in rows.items() for i in range(a, b + 1)]
        self._plot(pts, c)
        return self

    def circle(self, cx: int, cy: int, r: int, c, fill: bool = False) -> "Canvas":
        """Circle of radius ``r`` centred on pixel ``(cx, cy)`` (odd diameter)."""
        return self.ellipse(cx - r, cy - r, 2 * r + 1, 2 * r + 1, c, fill)

    def polygon(self, points, c, outline=None) -> "Canvas":
        """Filled polygon (even-odd rule, sampled at pixel centres).
        ``outline`` optionally draws a pixel-perfect border in that colour."""
        c = self._c(c)
        pts = [(float(x), float(y)) for x, y in points]
        if len(pts) >= 3:
            ys = [p[1] for p in pts]
            y_lo, y_hi = max(int(np.floor(min(ys))), 0), min(int(np.ceil(max(ys))), self.h - 1)
            n = len(pts)
            for yy in range(y_lo, y_hi + 1):
                sy = yy + 0.5
                xs = []
                for i in range(n):
                    (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
                    if (ya <= sy < yb) or (yb <= sy < ya):
                        xs.append(xa + (sy - ya) * (xb - xa) / (yb - ya))
                xs.sort()
                for xl, xr in zip(xs[::2], xs[1::2]):
                    i0 = max(int(np.ceil(xl - 0.5)), 0)
                    i1 = min(int(np.ceil(xr - 0.5)), self.w)
                    if i1 > i0:
                        self.data[yy, i0:i1] = c
        if outline is not None:
            self.polyline(points, outline, closed=True)
        return self

    def flood_fill(self, x: int, y: int, c) -> "Canvas":
        """Replace the 4-connected region of same-coloured pixels at (x, y)."""
        c = self._c(c)
        if not (0 <= x < self.w and 0 <= y < self.h):
            return self
        target = int(self.data[y, x])
        if target == c:
            return self
        d = self.data
        stack = [(x, y)]
        while stack:
            sx, sy = stack.pop()
            if d[sy, sx] != target:
                continue
            l = sx
            while l > 0 and d[sy, l - 1] == target:
                l -= 1
            r = sx
            while r < self.w - 1 and d[sy, r + 1] == target:
                r += 1
            d[sy, l:r + 1] = c
            for ny in (sy - 1, sy + 1):
                if 0 <= ny < self.h:
                    row = d[ny, l:r + 1] == target
                    # push one seed per run of target pixels
                    starts = np.flatnonzero(row & ~np.concatenate(([False], row[:-1])))
                    stack.extend((l + int(s), ny) for s in starts)
        return self

    # -- fills -------------------------------------------------------------
    def dither_gradient(self, rect, colors, direction: str = "v",
                        matrix: str = "bayer4", width: float = 1.0,
                        only=None) -> "Canvas":
        """Ordered-dither gradient through ``colors`` inside ``rect``.

        Each colour gets an equal band; neighbouring bands blend with a
        Bayer pattern anchored to canvas coordinates (so adjacent fills
        line up).

        Args:
            rect: ``(x, y, w, h)``.
            colors: colour refs, first at top / left / centre.
            direction: ``'v'`` (top->bottom), ``'h'`` (left->right) or
                ``'radial'`` (centre->edge of the inscribed ellipse).
            matrix: ``'bayer2'``, ``'bayer4'``, ``'bayer8'`` or ``'none'``.
            width: 0..1, fraction of each band transition that is dithered
                (1 = smooth, smaller = solid bands with thin dither seams).
            only: if given, paint only over pixels currently of these colours.
        """
        idx = np.array([self._c(c) for c in colors], dtype=np.uint8)
        x, y, w, h, xa, ya, xb, yb = self._region(rect)
        if xa >= xb or ya >= yb or len(idx) == 0:
            return self
        yy, xx = np.mgrid[ya:yb, xa:xb]
        if direction == "v":
            t = (yy - y + 0.5) / h
        elif direction == "h":
            t = (xx - x + 0.5) / w
        elif direction == "radial":
            cx, cy = x + w / 2, y + h / 2
            t = np.sqrt(((xx + 0.5 - cx) / (w / 2)) ** 2 + ((yy + 0.5 - cy) / (h / 2)) ** 2)
        else:
            raise ValueError(f"direction must be 'v', 'h' or 'radial', not {direction!r}")
        n = len(idx)
        s = np.clip(t * n - 0.5, 0, n - 1)
        band = np.minimum(np.floor(s).astype(int), n - 1)
        frac = s - band
        wdt = float(np.clip(width, 1e-6, 1.0))
        frac = np.clip((frac - (1 - wdt) / 2) / wdt, 0.0, 1.0)
        m = MATRICES[matrix]
        thr = m[yy % m.shape[0], xx % m.shape[1]]
        pick = band + (frac > thr)
        pick = np.minimum(pick, n - 1)
        view = self.data[ya:yb, xa:xb]
        mask = self._only_mask(view, only)
        if direction == "radial":
            mask &= t <= 1.0
        view[mask] = idx[pick][mask]
        return self

    def noise_fill(self, rect, colors, seed: int = 0, density: float = 1.0,
                   weights=None, only=None) -> "Canvas":
        """Seeded random speckle of ``colors`` inside ``rect`` (textures).

        Args:
            density: probability (0..1) that a pixel is painted.
            weights: relative probability per colour (default equal).
            only: paint only over pixels currently of these colours.
        """
        idx = np.array([self._c(c) for c in colors], dtype=np.uint8)
        _, _, _, _, xa, ya, xb, yb = self._region(rect)
        if xa >= xb or ya >= yb:
            return self
        rng = np.random.default_rng(seed)
        shape = (yb - ya, xb - xa)
        p = None if weights is None else np.asarray(weights, float) / np.sum(weights)
        choice = rng.choice(len(idx), size=shape, p=p)
        hit = rng.random(shape) < density
        view = self.data[ya:yb, xa:xb]
        mask = hit & self._only_mask(view, only)
        view[mask] = idx[choice][mask]
        return self

    # -- outlines ----------------------------------------------------------
    def outline(self, c, selective: bool = False, diagonal: bool = False,
                light=(-1, -1), amount: float = -0.15) -> "Canvas":
        """Draw a 1px outline in the transparent pixels around all shapes.

        Args:
            c: outline colour (for selective mode: the shadow-side colour).
            selective: "sel-out" — on the side facing ``light`` the outline
                uses a darker palette shade of the neighbouring fill colour
                instead of ``c``, which softens the silhouette.
            diagonal: also outline diagonal neighbours (thicker, 8-way).
            light: direction *toward* the light, e.g. ``(-1, -1)`` = top-left.
            amount: lightness step used to find the darker shade.
        """
        c = self._c(c)
        solid = self.data != TRANSPARENT
        pad = np.pad(solid, 1)
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonal:
            dirs += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        grow = np.zeros_like(solid)
        for dx, dy in dirs:
            grow |= pad[1 + dy:1 + dy + self.h, 1 + dx:1 + dx + self.w]
        edge = grow & ~solid
        if not selective:
            self.data[edge] = c
            return self
        shade = {}
        lx, ly = light
        new = self.data.copy()
        for y, x in np.argwhere(edge):
            vx = vy = 0
            col = None
            for dx, dy in dirs:
                v = self.get(x + dx, y + dy)
                if v != TRANSPARENT:
                    vx, vy = vx + dx, vy + dy
                    if col is None:
                        col = v
            # outward normal is -(vx, vy); lit if it points toward the light
            if (-vx) * lx + (-vy) * ly > 0:
                if col not in shade:
                    shade[col] = self.palette.shade(col, amount)
                new[y, x] = shade[col]
            else:
                new[y, x] = c
        self.data = new
        return self

    # -- composition -------------------------------------------------------
    def blit(self, other: "Canvas", x: int, y: int,
             flip_x: bool = False, flip_y: bool = False) -> "Canvas":
        """Paste ``other`` (its non-transparent pixels) with its top-left
        at ``(x, y)``. Colours are remapped by nearest OKLab match if the
        palettes differ."""
        src = other.data
        if flip_x:
            src = src[:, ::-1]
        if flip_y:
            src = src[::-1, :]
        if other.palette is not self.palette and other.palette.colors != self.palette.colors:
            lut = np.full(256, TRANSPARENT, dtype=np.uint8)
            lut[:len(other.palette)] = self.palette.nearest(other.palette.rgb)
            src = lut[src]
        x, y = int(x), int(y)
        xa, ya = max(x, 0), max(y, 0)
        xb, yb = min(x + other.w, self.w), min(y + other.h, self.h)
        if xa >= xb or ya >= yb:
            return self
        part = src[ya - y:yb - y, xa - x:xb - x]
        view = self.data[ya:yb, xa:xb]
        m = part != TRANSPARENT
        view[m] = part[m]
        return self

    def copy(self) -> "Canvas":
        """Independent copy (shares the palette object)."""
        out = Canvas(self.w, self.h, self.palette)
        out.data = self.data.copy()
        return out

    def crop(self, x: int, y: int, w: int, h: int) -> "Canvas":
        """New canvas with the region ``(x, y, w, h)``; outside = transparent."""
        out = Canvas(w, h, self.palette)
        out.blit(self, -x, -y)
        return out

    def upscale(self, scale: int) -> "Canvas":
        """New canvas enlarged by an integer factor (nearest neighbour)."""
        s = int(scale)
        if s < 1:
            raise ValueError("scale must be a positive integer")
        out = Canvas(self.w * s, self.h * s, self.palette)
        out.data = np.repeat(np.repeat(self.data, s, axis=0), s, axis=1)
        return out

    # -- output ------------------------------------------------------------
    def lut_rgba(self) -> np.ndarray:
        """``(256, 4)`` uint8 lookup table index -> RGBA (255 = clear)."""
        lut = np.zeros((256, 4), dtype=np.uint8)
        lut[:len(self.palette), :3] = self.palette.rgb
        lut[:len(self.palette), 3] = 255
        return lut

    def to_rgba(self) -> np.ndarray:
        """``(h, w, 4)`` uint8 RGBA array."""
        return self.lut_rgba()[self.data]

    def to_image(self, scale: int = 1) -> Image.Image:
        """PIL RGBA image, enlarged by integer ``scale`` (nearest neighbour)."""
        s = int(scale)
        if s < 1:
            raise ValueError("scale must be a positive integer")
        a = self.to_rgba()
        if s > 1:
            a = np.repeat(np.repeat(a, s, axis=0), s, axis=1)
        return Image.fromarray(a, "RGBA")
