"""One-point perspective with a z-buffer (palette-indexed, no anti-aliasing).

World: X right, Y up (metres, ground = 0), Z forward from the camera. The
camera looks straight down +Z at height ``cam_h``; the vanishing point ``vp``
is where parallel lines along Z meet (on the horizon row).

    persp = Perspective(vp=(160, 90), focal=120, cam_h=1.6)
    zb = ZBuffer(c, persp)
    zb.floor(-4, 4, 1, 40, "grass_2")                    # ground strip
    zb.box(-1, 1, 0, 2, 6, 8, ("wood_1", "wood_2", "wood_0"))  # front, top, side
Drawing order does not matter: nearer surfaces always win.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw


class Perspective:
    """Pinhole camera for one-point perspective. ``focal`` = px per metre at Z=1."""

    def __init__(self, vp, focal: float = 100.0, cam_h: float = 1.6):
        self.vx, self.vy = float(vp[0]), float(vp[1])
        self.focal, self.cam_h = float(focal), float(cam_h)

    def project(self, X, Y, Z):
        """World -> screen ``(sx, sy)`` (floats). Z must be > 0."""
        Z = np.asarray(Z, float)
        if np.any(Z <= 0):
            raise ValueError("Z must be > 0 (behind the camera)")
        return (self.vx + self.focal * np.asarray(X, float) / Z,
                self.vy + self.focal * (self.cam_h - np.asarray(Y, float)) / Z)

    def scale(self, Z):
        """Pixels per metre at depth Z."""
        return self.focal / np.asarray(Z, float)

    def ground_z(self, sy):
        """Depth of the ground point seen at screen row ``sy`` (> vy)."""
        d = np.asarray(sy, float) - self.vy
        return np.where(d > 0, self.focal * self.cam_h / np.where(d > 0, d, 1), np.inf)


class ZBuffer:
    """Depth-tested polygon painter over a Canvas."""

    def __init__(self, c, persp: Perspective):
        self.c, self.p = c, persp
        self.depth = np.full((c.h, c.w), np.inf)

    def polygon(self, pts3, col) -> "ZBuffer":
        """Fill a planar 3D polygon (list of (X, Y, Z)); only pixels nearer
        than what is already there are written."""
        P = np.array(pts3, float)
        sx, sy = self.p.project(P[:, 0], P[:, 1], P[:, 2])
        im = Image.new("1", (self.c.w, self.c.h), 0)
        ImageDraw.Draw(im).polygon(list(zip(sx - 0.5, sy - 0.5)), fill=1)
        m = np.asarray(im, bool)
        if not m.any():
            return self
        # 1/Z is affine in screen coords on a plane
        A = np.c_[sx, sy, np.ones(len(sx))]
        coef = np.linalg.lstsq(A, 1.0 / P[:, 2], rcond=None)[0]
        yy, xx = np.nonzero(m)
        inv = coef[0] * xx + coef[1] * yy + coef[2]
        z = np.where(inv > 1e-9, 1.0 / np.maximum(inv, 1e-9), np.inf)
        z = np.minimum(z, P[:, 2].max())          # rounding at the edges
        win = z < self.depth[yy, xx]
        yy, xx, z = yy[win], xx[win], z[win]
        self.depth[yy, xx] = z
        self.c.data[yy, xx] = self.c._c(col)
        return self

    def floor(self, x0, x1, z0, z1, col, y: float = 0.0):
        """Horizontal quad at height ``y`` spanning X x0..x1, Z z0..z1."""
        return self.polygon([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], col)

    def wall(self, x0, x1, y0, y1, z, col):
        """Vertical quad facing the camera at depth ``z``."""
        return self.polygon([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col)

    def side(self, x, y0, y1, z0, z1, col):
        """Vertical quad along Z at lateral position ``x`` (a wall/fence side)."""
        return self.polygon([(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)], col)

    def box(self, x0, x1, y0, y1, z0, z1, cols) -> "ZBuffer":
        """Axis-aligned box; ``cols`` = (front, top, side) or one colour.
        Draws front (z0), top (if above eye) or bottom, and the side facing
        the vanishing axis (X=0)."""
        front, top, side = (cols, cols, cols) if isinstance(cols, (str, int)) else cols
        self.wall(x0, x1, y0, y1, z0, front)
        if y1 < self.p.cam_h:
            self.floor(x0, x1, z0, z1, top, y=y1)
        elif y0 > self.p.cam_h:
            self.floor(x0, x1, z0, z1, top, y=y0)
        xs = x1 if x1 <= 0 else x0          # the side nearer the vanishing axis (X=0)
        self.side(xs, y0, y1, z0, z1, side)
        return self

