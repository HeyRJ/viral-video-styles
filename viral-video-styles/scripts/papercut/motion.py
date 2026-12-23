"""Moving puppets: joints, tracks of movement, and the things a puppet can be told to do."""
import math

import numpy as np

from .paper import blit, blit_mask

POSE_FPS = 15  # puppets move 15 times a second, like stop-motion; the camera moves on every frame


def _back(p, s=1.9):
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


def _bounce(p):
    n = 7.5625
    if p < 1 / 2.75:
        return n * p * p
    if p < 2 / 2.75:
        return n * (p - 1.5 / 2.75) ** 2 + 0.75
    if p < 2.5 / 2.75:
        return n * (p - 2.25 / 2.75) ** 2 + 0.9375
    return n * (p - 2.625 / 2.75) ** 2 + 0.984375


EASE = dict(
    linear=lambda p: p,
    inout=lambda p: p * p * (3 - 2 * p),
    out=lambda p: 1 - (1 - p) ** 3,
    slow=lambda p: p * p * p * (p * (6 * p - 15) + 10),
    back=_back,
    bounce=_bounce,
)
EASE["in"] = lambda p: p ** 2.4


class Track:
    """One number over time."""

    def __init__(self, v):
        self.v0, self.segs = float(v), []

    def to(self, t, by, v, ease="inout"):
        self.segs.append((float(t), max(1e-3, float(by)), float(v), EASE[ease]))
        self.segs.sort(key=lambda s: s[0])
        return self

    def at(self, t):
        v = self.v0
        for t0, d, v1, e in self.segs:
            if t >= t0 + d:
                v = v1
            elif t > t0:
                v = v + (v1 - v) * e((t - t0) / d)
        return v

    def last(self):
        return self.segs[-1][2] if self.segs else self.v0


class Steps:
    """One word over time."""

    def __init__(self, v):
        self.v0, self.segs = v, []

    def set(self, t, v):
        self.segs.append((float(t), v))
        self.segs.sort(key=lambda s: s[0])

    def at(self, t):
        v = self.v0
        for t0, x in self.segs:
            if t >= t0 - 1e-6:
                v = x
        return v

    def since(self, t):
        s = 0.0
        for t0, _ in self.segs:
            if t >= t0 - 1e-6:
                s = t0
        return t - s


class Spans:
    """On and off over time, with an optional value."""

    def __init__(self):
        self.s = []

    def add(self, a, b, v=1.0):
        self.s.append((float(a), float(b), v))

    def at(self, t):
        """(value, seconds since it began, seconds left) or None"""
        for a, b, v in self.s[::-1]:
            if a - 1e-6 <= t < b:
                return v, t - a, b - t
        return None


def mat(x=0, y=0, deg=0, kx=1, ky=None):
    ky = kx if ky is None else ky
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c * kx, -s * ky, x], [s * kx, c * ky, y], [0, 0, 1]], np.float64)


class Joint:
    """A piece pinned to another piece. (x, y) is the pin, in the parent's units."""

    def __init__(self, name, cut, parent=None, x=0, y=0, z=0, edge=True, variants=None, show=True):
        self.name, self.cut, self.parent, self.x, self.y, self.z = name, cut, parent, x, y, z
        self.edge, self.variants, self.show = edge, variants, show


class Pose:
    """How the joints sit at one moment."""

    def __init__(self):
        self.deg, self.dx, self.dy, self.kx, self.ky, self.var, self.hide = {}, {}, {}, {}, {}, {}, set()

    def set(self, name, deg=None, dx=None, dy=None, k=None, kx=None, ky=None, var=None):
        if deg is not None:
            self.deg[name] = deg
        if dx is not None:
            self.dx[name] = dx
        if dy is not None:
            self.dy[name] = dy
        if k is not None:
            self.kx[name] = self.ky[name] = k
        if kx is not None:
            self.kx[name] = kx
        if ky is not None:
            self.ky[name] = ky
        if var is not None:
            self.var[name] = var


class Rig:
    """A puppet: joints in drawing order. tall = its height in units, feet at (0, 0)."""

    def __init__(self, joints, tall=1000, edge=9, wide=None):
        self.joints = sorted(joints, key=lambda j: j.z)
        self.by = {j.name: j for j in joints}
        self.tall, self.edge, self.wide = tall, edge, wide or tall * 0.6
        self.sprites = {}
        self.scale = None

    def build(self, scale, seed=1):
        """Cut every piece at this many pixels per unit."""
        if self.scale is not None and abs(self.scale - scale) < 1e-6:
            return self
        self.scale, self.sprites = scale, {}
        for i, j in enumerate(self.joints):
            opts = j.variants or {"": j.cut}
            for n, (v, cut) in enumerate(opts.items()):
                if cut is not None:
                    self.sprites[j.name, v] = cut.build(scale, seed * 977 + i * 31 + n, self.edge if j.edge else 0)
        return self

    def frames(self, pose, root):
        """World matrix of every joint."""
        out = {}

        def world(j):
            if j.name in out:
                return out[j.name]
            base = world(self.by[j.parent]) if j.parent else root
            n = j.name
            m = base @ mat(j.x + pose.dx.get(n, 0), j.y + pose.dy.get(n, 0), pose.deg.get(n, 0),
                           pose.kx.get(n, 1), pose.ky.get(n, 1))
            out[n] = m
            return m

        for j in self.joints:
            world(j)
        return out

    def pieces(self, pose, root):
        """[(sprite, 2x3 matrix)] in drawing order."""
        fr = self.frames(pose, root)
        out = []
        for j in self.joints:
            if j.name in pose.hide or not (j.show or j.name in pose.var):
                continue
            v = pose.var.get(j.name, next(iter(j.variants)) if j.variants else "")
            s = self.sprites.get((j.name, v))
            if s is None:
                continue
            m = fr[j.name] @ np.array([[1 / s.scale, 0, -s.ox / s.scale], [0, 1 / s.scale, -s.oy / s.scale], [0, 0, 1]])
            out.append((s, m[:2]))
        return out, fr


def draw_shadow(q, pieces, dx, dy):
    """Add these pieces to a quarter-size shadow map, moved by (dx, dy) frame pixels."""
    for s, m in pieces:
        n = m.copy()
        n[0, 2] = (m[0, 2] + dx) / 4
        n[1, 2] = (m[1, 2] + dy) / 4
        blit_mask(q, s.small, n)


def draw_pieces(frame, pieces):
    for s, m in pieces:
        if s.edge is not None:
            blit(frame, s.edge, m)
    for s, m in pieces:
        blit(frame, s.img, m)
