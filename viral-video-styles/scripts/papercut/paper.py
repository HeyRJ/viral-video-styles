"""Cut paper: turns simple shapes into pieces that look cut out by hand.

Everything is drawn in "units" around (0, 0), the point a piece is held or pinned at.
x grows to the right, y grows downwards. A piece is a Cut: a stack of paper and ink.
"""
import math
import os
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)  # scenes are drawn in parallel by separate processes instead

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

COLORS = dict(
    ink="#2B2320", black="#26222B", white="#FBF7EC", cream="#FFF1D2", paper="#F6EBD3", kraft="#C89F6B",
    red="#D9432F", tomato="#E4572E", orange="#EE8434", marigold="#F2A71B", yellow="#FFCB3D", lemon="#FFE27A",
    green="#4E9A51", leaf="#6DB04E", lime="#A7C957", forest="#2F6B4F", olive="#7C8B3A", mint="#A8D8B9",
    teal="#1F8A84", sky="#8CCBE8", blue="#3A86C8", navy="#24406B", night="#1B2A4A", purple="#7A5BA6",
    plum="#54405F", pink="#F2849E", rose="#D95D78", peach="#F9BE94", brown="#8A5A3B", chocolate="#5B3A29",
    brick="#B5503C", sand="#EBCB8B", dust="#D9B27C", mud="#A9764A", grey="#8D8F98", ash="#C5C6CB", slate="#4F5661",
    gold="#E0A526", skin="#C98B5E", skin_light="#E3B08A", skin_dark="#8D5B3C", skin_deep="#6B4329",
)


def color(c):
    """Name or #hex to BGR floats."""
    if not isinstance(c, str):
        return np.array(c, np.float32)
    c = COLORS.get(c, c)
    if not (c.startswith("#") and len(c) == 7):
        raise ValueError(f"I don't know the colour {c!r}. Use a #RRGGBB value or one of: {', '.join(COLORS)}")
    return np.array([int(c[i:i + 2], 16) for i in (5, 3, 1)], np.float32)


def tint(c, k):
    """k > 0 lightens towards white, k < 0 darkens."""
    v = color(c)
    v = v + (255 - v) * k if k > 0 else v * (1 + k)
    return "#%02X%02X%02X" % tuple(int(round(float(x))) for x in v[::-1])


# ---------------------------------------------------------------- shapes

def P(*pts):
    return np.array(pts, np.float32).reshape(-1, 2)


def ellipse(x, y, rx, ry=None, rot=0, a0=0, a1=360):
    ry = rx if ry is None else ry
    n = max(14, int(abs(a1 - a0) / 360 * (14 + 0.22 * (rx + ry))))
    t = np.radians(np.linspace(a0, a1, n + 1))
    if a1 - a0 == 360:
        t = t[:-1]
    px, py = rx * np.cos(t), ry * np.sin(t)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return np.stack([x + px * c - py * s, y + px * s + py * c], 1).astype(np.float32)


circle = ellipse


def rect(x, y, w, h):
    """x, y is the top left corner."""
    return P((x, y), (x + w, y), (x + w, y + h), (x, y + h))


def rrect(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    out = []
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        out.append(ellipse(cx, cy, r, r, 0, a, a + 90))
    return np.concatenate(out)


def blob(*pts, closed=True, n=9):
    """A smooth curve through the points."""
    p = P(*pts)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        if closed:
            a, b, c, d = p[(i - 1) % m], p[i], p[(i + 1) % m], p[(i + 2) % m]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, m - 1)]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out).astype(np.float32)


def curve(*pts, n=9):
    return blob(*pts, closed=False, n=n)


def star(x, y, r, points=5, inner=0.45, rot=-90):
    a = np.radians(rot + np.arange(points * 2) * 180 / points)
    rr = np.where(np.arange(points * 2) % 2 == 0, r, r * inner)
    return np.stack([x + rr * np.cos(a), y + rr * np.sin(a)], 1).astype(np.float32)


def scallop(x, y, rx, ry, bumps=12, depth=0.12, rot=0):
    """A round cloud or flower edge."""
    t = np.linspace(0, 2 * np.pi, bumps * 10, endpoint=False)
    k = 1 - depth + depth * 2 * np.abs(np.sin(t * bumps / 2 + rot))
    return np.stack([x + rx * k * np.cos(t), y + ry * k * np.sin(t)], 1).astype(np.float32)


def strip(line, w0, w1=None):
    """A strip of paper that follows a line."""
    p = np.asarray(line, np.float32)
    w1 = w0 if w1 is None else w1
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6)
    w = np.linspace(w0, w1, len(p))[:, None] / 2
    a, b = p + n * w, p - n * w
    a0, a1 = (math.degrees(math.atan2(v[1], v[0])) for v in (d[0], d[-1]))
    cap0 = turn(P((0, w0 / 2), (-w0 * .35, w0 * .35), (-w0 / 2, 0), (-w0 * .35, -w0 * .35), (0, -w0 / 2)), a0) + p[0]
    cap1 = turn(P((0, -w1 / 2), (w1 * .35, -w1 * .35), (w1 / 2, 0), (w1 * .35, w1 * .35), (0, w1 / 2)), a1) + p[-1]
    return np.concatenate([a, cap1[::-1], b[::-1], cap0[::-1]]).astype(np.float32)


def mirror(shape, x=0):
    s = np.array(shape, np.float32).copy()
    s[:, 0] = 2 * x - s[:, 0]
    return s[::-1]


def turn(shape, deg, x=0, y=0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = np.array(shape, np.float32) - (x, y)
    return np.stack([p[:, 0] * c - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * c + y], 1).astype(np.float32)


def shift(shape, dx=0, dy=0, k=1.0, ky=None):
    return (np.array(shape, np.float32) * (k, k if ky is None else ky) + (dx, dy)).astype(np.float32)


def hand_cut(p, rng, step, wobble, closed=True):
    """Re-walk an outline in short scissor cuts, each a little off."""
    p = np.asarray(p, np.float32)
    q = np.vstack([p, p[:1]]) if closed else p
    seg = np.hypot(*(np.diff(q, axis=0).T))
    s = np.concatenate([[0], np.cumsum(seg)])
    total = s[-1]
    if total < 1:
        return p
    # keep real corners, walk the curves between them
    keep = [0.0]
    m = len(p)
    for i in range(m if closed else m - 2):
        j = (i + 1) % m if closed else i + 1
        a, b, c = p[j - 1], p[j], p[(j + 1) % m]
        u, v = b - a, c - b
        nu, nv = np.hypot(*u), np.hypot(*v)
        if nu > 1e-3 and nv > 1e-3 and np.dot(u, v) / (nu * nv) < 0.72:
            keep.append(float(s[j if j else m]))
    keep = sorted(set(round(k, 3) for k in keep if k < total)) + [total]
    at = []
    for a, b in zip(keep, keep[1:]):
        k = max(1, int(round((b - a) / step)))
        at.extend(a + (b - a) * (np.arange(k) + (rng.random(k) * 0.4 - 0.2) * (np.arange(k) > 0)) / k)
    if not closed:
        at.append(total)
    at = np.array(at)
    out = np.stack([np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1])], 1)
    return (out + rng.normal(0, wobble, out.shape)).astype(np.float32)


# ---------------------------------------------------------------- texture and patterns

_TEX = {}


def texture(n=1400):
    """Fibrous paper, as brightness around 1.0."""
    if n in _TEX:
        return _TEX[n]
    rng = np.random.default_rng(11)

    def noise(sigma, size=n):
        small = max(1, int(sigma // 3))
        k = size // small + 2
        g = cv2.GaussianBlur(rng.normal(0, 1, (k, k)).astype(np.float32), (0, 0), sigma / small)
        g = cv2.resize(g, (size + 8, size + 8), interpolation=cv2.INTER_CUBIC)[:size, :size] if small > 1 else g[:size, :size]
        return (g - g.mean()) / (g.std() + 1e-6)

    fib = np.full((n, n), 128, np.uint8)
    r = random.Random(5)
    for _ in range(int(n * n / 420)):
        x, y, a, ln = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.28), r.uniform(8, 34)
        b = a + r.uniform(-1, 1)
        pts = np.array([(x, y), (x + math.cos(a) * ln / 2, y + math.sin(a) * ln / 2),
                        (x + math.cos(a) * ln / 2 + math.cos(b) * ln / 2, y + math.sin(a) * ln / 2 + math.sin(b) * ln / 2)])
        cv2.polylines(fib, [np.int32(pts * 8)], False, int(r.choice((88, 104, 150, 168, 182))), 1, cv2.LINE_AA, 3)
    fib = (cv2.GaussianBlur(fib, (0, 0), 0.6).astype(np.float32) - 128) / 128
    height = noise(1.1) * 0.5 + noise(2.6) * 0.6 + fib * 2.2
    relief = height - np.roll(np.roll(height, 1, 0), 1, 1)
    t = 1 + 0.030 * relief / relief.std() + 0.018 * noise(9) + 0.022 * noise(60) + 0.10 * fib
    _TEX[n] = np.clip(t, 0.72, 1.24).astype(np.float32)
    return _TEX[n]


# How everything is drawn. flat: no paper grain and no white edges. ball: round white heads and small bodies.
# line: how dark and how wide the outline of people and things is; back: the same for places.
# board: chalk, neon and blueprint draw light lines on a board of this colour (blue, green, red); mix: how much colour stays inside.
LOOKS = dict(
    papercut=dict(line=(0, 0), back=(0, 0)),
    stickman=dict(flat=True, ball=True, cuts=True, line=(1.0, 6.0), back=(.50, 3.6)),
    cartoon=dict(flat=True, cuts=True, line=(1.0, 6.5), back=(.60, 4.0)),
    horror=dict(flat=True, night=True, line=(.55, 1.8), back=(.55, 1.8), mark=(60, 48, 255), music="dread"),
    chalk=dict(flat=True, ball=True, cuts=True, line=(1.0, 8.0), back=(.62, 6.0), board=(50, 66, 36), mix=.16, rough=1.3, sheet="dust"),
    neon=dict(flat=True, ball=True, cuts=True, line=(1.0, 6.5), back=(.70, 4.6), board=(30, 8, 14), mix=.09, bright=True, bloom=1.0),
    blueprint=dict(flat=True, ball=True, cuts=True, line=(1.0, 8.0), back=(.40, 3.8), board=(130, 72, 22), mix=.10, one=(255, 250, 240), sheet="grid"),
    notebook=dict(flat=True, ball=True, cuts=True, line=(.96, 6.5), back=(.62, 4.6), board=(240, 248, 250), mix=.30, one=(104, 46, 28), rough=1.0, sheet="ruled"),
)
LOOK = {}
FLAT, LINE = False, [0, 0]


def set_look(name):
    global FLAT
    LOOK.clear()
    LOOK.update(dict(name=name, flat=False, ball=False, cuts=False, night=False, board=None, mix=1, one=None, bright=False, bloom=0, sheet=None, rough=0,
                     mark=(20, 206, 255), music="playful"), **LOOKS[name])
    FLAT = LOOK["flat"]
    LINE[:] = LOOK["line"]


set_look("papercut")


def line_color(c):
    """The colour of a chalk or neon line for a piece of colour c."""
    v = color(c)
    if LOOK["one"]:
        return np.array(LOOK["one"], np.float32)
    top = float(v.max())
    if top < 105:
        return np.array((244, 244, 240), np.float32)  # black lines turn white
    if LOOK["bright"]:
        v = v * (255 / top)
        lo = float(v.min()) * .8
        v = np.clip((v - lo) / (255 - lo) * 255, 0, 255)
        return (v + (255 - v) * .18).astype(np.float32)
    v = v * (255 / top)
    return v + (255 - v) * .36


def _tex_crop(h, w, rng):
    if FLAT:
        return np.ones((h, w), np.float32)
    t = texture()
    n = t.shape[0]
    if h > n or w > n:  # mirror it, so no seam shows
        m = np.block([[t, t[:, ::-1]], [t[::-1], t[::-1, ::-1]]])
        t = np.tile(m, (h // (2 * n) + 1, w // (2 * n) + 1))
    y, x = int(rng.integers(0, t.shape[0] - h + 1)), int(rng.integers(0, t.shape[1] - w + 1))
    c = t[y:y + h, x:x + w]
    if rng.random() < 0.5:
        c = c[:, ::-1]
    if rng.random() < 0.5:
        c = c[::-1]
    return c


def _pattern(name, h, w, s, rng):
    """Printed pattern as a mask 0..1. s = pixels per unit."""
    m = np.zeros((h, w), np.uint8)
    kind, _, arg = name.partition(":")
    g = float(arg) if arg else 0
    if kind == "stripes":
        g = (g or 34) * s
        for x in np.arange(-w, w * 2, g):
            cv2.line(m, (int(x), 0), (int(x), h), 255, max(1, int(g * 0.38)), cv2.LINE_AA)
    elif kind == "bands":
        g = (g or 34) * s
        for y in np.arange(0, h + g, g):
            cv2.line(m, (0, int(y)), (w, int(y)), 255, max(1, int(g * 0.38)), cv2.LINE_AA)
    elif kind == "checks":
        g = (g or 40) * s
        a = np.zeros_like(m)
        for x in np.arange(0, w + g, g):
            cv2.line(m, (int(x), 0), (int(x), h), 130, max(1, int(g * 0.42)))
        for y in np.arange(0, h + g, g):
            cv2.line(a, (0, int(y)), (w, int(y)), 130, max(1, int(g * 0.42)))
        m = cv2.add(m, a)
    elif kind == "dots":
        g = (g or 46) * s
        for j, y in enumerate(np.arange(g / 2, h + g, g * 0.86)):
            for x in np.arange(g / 2 if j % 2 else 0, w + g, g):
                cv2.circle(m, (int(x * 8), int(y * 8)), int(g * 0.2 * 8), 255, -1, cv2.LINE_AA, 3)
    elif kind == "buti":
        g = (g or 78) * s
        for j, y in enumerate(np.arange(g / 2, h + g, g * 0.8)):
            for x in np.arange(g / 2 if j % 2 else 0, w + g, g):
                for k in range(5):
                    a = math.radians(-90 + (k - 2) * 38)
                    c = (int((x + math.cos(a) * g * 0.17) * 8), int((y + math.sin(a) * g * 0.17) * 8))
                    cv2.ellipse(m, c, (int(g * 0.115 * 8), int(g * 0.055 * 8)), math.degrees(a), 0, 360, 255, -1, cv2.LINE_AA, 3)
                cv2.circle(m, (int(x * 8), int((y + g * 0.05) * 8)), int(g * 0.05 * 8), 255, -1, cv2.LINE_AA, 3)
    elif kind == "news":
        g = (g or 15) * s
        y = g
        while y < h + g:
            x = rng.uniform(-g * 4, 0)
            while x < w:
                ln = rng.uniform(1.2, 5) * g
                cv2.line(m, (int(x), int(y)), (int(x + ln), int(y)), int(rng.uniform(110, 200)), max(1, int(g * 0.36)))
                x += ln + g * 0.7
            y += g
            if rng.random() < 0.05:
                y += g * 1.6
    elif kind == "grid":
        g = (g or 30) * s
        for x in np.arange(0, w + g, g):
            cv2.line(m, (int(x), 0), (int(x), h), 150, max(1, int(1.6 * s)))
        for y in np.arange(0, h + g, g):
            cv2.line(m, (0, int(y)), (w, int(y)), 150, max(1, int(1.6 * s)))
    elif kind == "wood":
        for k in range(int(h / (13 * s)) + 2):
            y0 = k * 13 * s + rng.uniform(-3, 3) * s
            x = np.arange(0, w + 20, 20)
            y = y0 + np.cumsum(rng.normal(0, 0.8 * s, len(x)))
            cv2.polylines(m, [np.int32(np.stack([x, y], 1))], False, int(rng.uniform(60, 170)), max(1, int(2.2 * s)), cv2.LINE_AA)
    elif kind == "bricks":
        g = (g or 44) * s
        for j, y in enumerate(np.arange(0, h + g, g)):
            cv2.line(m, (0, int(y)), (w, int(y)), 200, max(1, int(3 * s)))
            for x in np.arange(-g if j % 2 else 0, w + g, g * 2):
                cv2.line(m, (int(x), int(y)), (int(x), int(y + g)), 200, max(1, int(3 * s)))
    elif kind == "scribble":
        for k in range(int(h / (16 * s)) + 6):
            y0 = k * 16 * s - 40 * s
            x = np.arange(-20, w + 40, 26 * s)
            y = y0 + np.where(np.arange(len(x)) % 2 == 0, 0, 30 * s) + rng.normal(0, 3 * s, len(x))
            cv2.polylines(m, [np.int32(np.stack([x, y], 1))], False, int(rng.uniform(70, 150)), max(1, int(3 * s)), cv2.LINE_AA)
    else:
        raise ValueError(f"I don't know the pattern {name!r}. Use stripes, bands, checks, dots, buti, news, grid, wood, bricks or scribble.")
    return m.astype(np.float32) / 255


# ---------------------------------------------------------------- text

_FONT = {}
FONT_FILES = dict(title="title.ttf", caption="caption.ttf", hand="hand.ttf")


def font(kind, size):
    key = (kind, int(size))
    if key not in _FONT:
        f = ImageFont.truetype(os.path.join(FONTS, FONT_FILES.get(kind, kind)), int(size))
        try:
            f.set_variation_by_axes([800])
        except Exception:
            pass
        _FONT[key] = f
    return _FONT[key]


def has_hindi(s):
    return any("\u0900" <= ch <= "\u097f" for ch in s)


def pick_font(kind, s):
    """The title and hand fonts have no Hindi letters; the caption font does."""
    return "caption" if has_hindi(s) else kind


# ---------------------------------------------------------------- pieces

class Cut:
    """A stack of paper and ink. Later calls go on top."""

    def __init__(self):
        self.ops = []

    def paper(self, shape, c, pattern=None, on=None, lift=1.0, cut=1.0, over=False):
        """Glue on a sheet. pattern is printed in colour `on`. over=True lets it stick out past what is below."""
        self.ops.append(("paper", np.asarray(shape, np.float32), c, pattern, on, lift, cut))
        return self

    def fill(self, shape, c, alpha=1.0):
        """Printed colour, only where there is paper."""
        self.ops.append(("fill", np.asarray(shape, np.float32), c, alpha))
        return self

    def ink(self, shape, c="ink", width=5, alpha=1.0, closed=False):
        """A pen line, only where there is paper."""
        self.ops.append(("ink", np.asarray(shape, np.float32), c, width, alpha, closed))
        return self

    def text(self, s, x, y, size, c="ink", kind="caption", rot=0):
        self.ops.append(("text", s, x, y, size, c, kind, rot))
        return self

    def add(self, other, dx=0, dy=0, k=1.0, rot=0):
        """Copy another Cut in here."""
        for op in other.ops:
            if op[0] == "text":
                _, s, x, y, size, c, kind, r = op
                q = turn(P((x * k, y * k)), rot)[0] + (dx, dy)
                self.ops.append(("text", s, float(q[0]), float(q[1]), size * k, c, kind, r + rot))
            else:
                pts = turn(op[1] * k, rot) + (dx, dy)
                new = [op[0], pts.astype(np.float32)] + list(op[2:])
                if op[0] == "ink":
                    new[3] = op[3] * k
                self.ops.append(tuple(new))
        return self

    def bounds(self):
        xs, ys = [], []
        some = any(op[0] == "paper" for op in self.ops)
        for op in self.ops:
            if op[0] == ("paper" if some else "ink"):
                xs += [op[1][:, 0].min(), op[1][:, 0].max()]
                ys += [op[1][:, 1].min(), op[1][:, 1].max()]
        if not xs:
            return 0, 0, 1, 1
        return min(xs), min(ys), max(xs), max(ys)

    def build(self, scale, seed=1, edge=0.0):
        c = self.strings()
        return Sprite(c, scale, seed, edge if c is self else min(edge, 2.5))

    def strings(self):
        """Lines with no paper under them (a net, a rope) become strips of paper themselves."""
        if any(op[0] == "paper" for op in self.ops) or not any(op[0] == "ink" for op in self.ops):
            return self
        out = Cut()
        for op in self.ops:
            if op[0] == "ink":
                _, line, c, width, _, closed = op
                line = np.vstack([line, line[:1]]) if closed else line
                if len(line) > 1:
                    out.paper(strip(line, max(4, width)), c, lift=.5, cut=0)
            else:
                out.ops.append(op)
        return out


def _mask(shape_px, h, w):
    m = np.zeros((h * 2, w * 2), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round(shape_px * 2 * 16))], 255, cv2.LINE_AA, 4)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def _moved(m, dx, dy):
    return cv2.warpAffine(m, np.float32([[1, 0, dx], [0, 1, dy]]), (m.shape[1], m.shape[0]))


class Sprite:
    """A finished picture of a Cut: premultiplied BGRA, plus where (0, 0) sits in it."""

    def __init__(self, cut, scale, seed=1, edge=0.0):
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = cut.bounds()
        pad = 6 + edge * scale + 3 * scale
        w, h = int(math.ceil((x1 - x0) * scale + pad * 2)), int(math.ceil((y1 - y0) * scale + pad * 2))
        w, h = max(w, 4), max(h, 4)
        if w * h > 26e6:
            raise ValueError(f"A piece would be {w} x {h} pixels. Draw it about 300 units tall, and set how big it looks with size= (0.05 to 0.6)")
        self.scale, self.ox, self.oy = scale, pad - x0 * scale, pad - y0 * scale
        rgb = np.zeros((h, w, 3), np.float32)
        al = np.zeros((h, w), np.float32)
        k = max(0.55, min(1.6, scale * 1.0))
        org = np.array([self.ox, self.oy], np.float32)
        for op in cut.ops:
            if op[0] == "paper":
                _, shape, c, pattern, on, lift, cutk = op
                size = float(np.ptp(shape, axis=0).max())
                step = max(7, min(44, size * 0.062)) if cutk else 6
                q = hand_cut(shape, rng, step, min(2.4, 0.5 + size * 0.0022) * cutk * (LOOK["rough"] or 1)) if cutk and (not FLAT or LOOK["rough"]) else shape
                q = q * scale + org
                bx0, by0 = np.floor(q.min(0) - 16 * k).astype(int)
                bx1, by1 = np.ceil(q.max(0) + 24 * k).astype(int)
                bx0, by0, bx1, by1 = max(bx0, 0), max(by0, 0), min(bx1, w), min(by1, h)
                if bx1 - bx0 < 2 or by1 - by0 < 2:
                    continue
                hh, ww = by1 - by0, bx1 - bx0
                m = _mask(q - (bx0, by0), hh, ww)
                base = color(c)
                img = np.repeat(_tex_crop(hh, ww, rng)[:, :, None], 3, 2)
                if pattern:
                    pm = _pattern(pattern, hh, ww, scale, rng)[:, :, None]
                    oc = color(on) if on is not None else (base * 0.82 if base.mean() > 90 else base + (255 - base) * 0.18)
                    img = img * (base * (1 - pm) + oc * pm)
                else:
                    img = img * base
                if FLAT:  # soft light from above, a dark outline
                    a_, b_ = (1.07, .80) if LOOK["night"] else (1.05, .88)
                    g = (np.linspace(a_, b_, hh)[:, None] * np.linspace(1.02, 0.95, ww)[None, :]).astype(np.float32)
                    img *= g[:, :, None]
                    rim = np.array((26, 20, 18), np.float32)
                    if LOOK["board"]:
                        rim = line_color(c)
                        bd = np.array(LOOK["board"], np.float32)
                        x_, y_ = shape[:, 0], shape[:, 1]
                        thick = abs(float(np.dot(x_, np.roll(y_, 1)) - np.dot(y_, np.roll(x_, 1)))) / 2 / max(size, 1)
                        if size < 20 or size < 44 and base.max() < 105:  # a button, an eye: filled
                            img = np.zeros_like(img) + rim
                        elif not cutk and thick < 60:  # a wire, a rope, a frame
                            img = np.zeros_like(img) + bd + (rim - bd) * .72
                        else:
                            img = bd + (img - bd) * LOOK["mix"]
                    r = max(1.0, LINE[1] * scale * min(1, .35 + size / 160))  # small pieces get a thinner line
                    n_ = int(math.ceil(r)) * 2 + 1
                    if min(hh, ww) > n_ + 2 and cutk:
                        big = cv2.copyMakeBorder(m, n_, n_, n_, n_, cv2.BORDER_CONSTANT, value=0)
                        yy_, xx_ = np.mgrid[-(n_ // 2):n_ // 2 + 1, -(n_ // 2):n_ // 2 + 1]
                        ker = (np.hypot(xx_, yy_) <= r + .15).astype(np.uint8)
                        inn = cv2.erode(big, ker)[n_:-n_, n_:-n_]
                        ln = (LINE[0] * np.clip(m - inn, 0, 1))[:, :, None]
                        if LOOK["rough"]:  # chalk skips over the board
                            t_ = texture()
                            v_, u_ = int(rng.integers(0, 200)), int(rng.integers(0, 200))
                            t_ = np.tile(t_, (hh // t_.shape[0] + 2, ww // t_.shape[1] + 2))[v_:v_ + hh, u_:u_ + ww]
                            ln = ln * np.clip(.86 + (t_ - 1) * 5.5, .28, 1)[:, :, None]
                        img = img * (1 - ln) + rim * ln
                else:
                    g = (np.linspace(1.035, 0.965, hh)[:, None] * np.linspace(1.015, 0.985, ww)[None, :]).astype(np.float32)
                    img *= g[:, :, None]
                    r = 1.5 * k
                    hi = np.clip(m - _moved(m, r, r), 0, 1)
                    lo = np.clip(m - _moved(m, -r, -r), 0, 1)
                    img += (255 - img) * (0.42 * hi)[:, :, None]
                    img *= (1 - 0.30 * lo)[:, :, None]
                A, R = al[by0:by1, bx0:bx1], rgb[by0:by1, bx0:bx1]
                if lift > 0 and not LOOK["board"]:
                    d = 3.2 * k * lift
                    sh = cv2.GaussianBlur(_moved(m, d * 0.8, d * 1.25), (0, 0), max(0.8, 2.3 * k * lift))
                    R *= (1 - 0.40 * sh * (1 - m) * (A > 0.02))[:, :, None]
                R *= (1 - m)[:, :, None]
                R += np.clip(img, 0, 255) * m[:, :, None]
                A += m * (1 - A)
            elif op[0] in ("fill", "ink"):
                shape = op[1] * scale + org
                g = 3 if op[0] == "fill" else 3 + op[3] * scale
                bx0, by0 = np.maximum(np.floor(shape.min(0) - g), 0).astype(int)
                bx1, by1 = np.minimum(np.ceil(shape.max(0) + g), (w, h)).astype(int)
                if bx1 - bx0 < 1 or by1 - by0 < 1:
                    continue
                hh, ww = by1 - by0, bx1 - bx0
                m = np.zeros((hh * 2, ww * 2), np.uint8)
                pts = [np.int32(np.round((shape - (bx0, by0)) * 2 * 16))]
                if op[0] == "fill":
                    _, _, c, alpha = op
                    cv2.fillPoly(m, pts, 255, cv2.LINE_AA, 4)
                else:
                    _, _, c, width, alpha, closed = op
                    t = max(1, int(round(width * scale * 2)))
                    cv2.polylines(m, pts, bool(closed), 255, t, cv2.LINE_AA, 4)
                    if not closed:
                        for e in (pts[0][0], pts[0][-1]):
                            cv2.circle(m, tuple(int(v) for v in e), max(1, int(t * 8)), 255, -1, cv2.LINE_AA, 4)
                m = cv2.resize(m, (ww, hh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * alpha
                m = (m * al[by0:by1, bx0:bx1] * np.clip(0.92 + (_tex_crop(hh, ww, rng) - 1) * 1.2, 0.7, 1))[:, :, None]
                R = rgb[by0:by1, bx0:bx1]
                R[:] = R * (1 - m) + (line_color(c) if LOOK["board"] else color(c)) * m
            else:
                _, s, x, y, size, c, kind, rot = op
                f = font(pick_font(kind, s), max(4, size * scale))
                l, t, r_, b = f.getbbox(s)
                pil = Image.new("L", (int(r_ - l + 8), int(b - t + 8)), 0)
                ImageDraw.Draw(pil).text((4 - l, 4 - t), s, font=f, fill=255)
                m = np.asarray(pil, np.float32) / 255
                hh, ww = m.shape
                e = int(math.hypot(hh, ww) / 2 + 3) if rot else max(hh, ww) // 2 + 3
                px, py = self.ox + x * scale, self.oy + y * scale
                bx0, by0, bx1, by1 = max(0, int(px) - e), max(0, int(py) - e), min(w, int(px) + e), min(h, int(py) + e)
                if bx1 - bx0 < 1 or by1 - by0 < 1:
                    continue
                M = cv2.getRotationMatrix2D((ww / 2, hh / 2), -rot, 1)
                M[:, 2] += (px - ww / 2 - bx0, py - hh / 2 - by0)
                m = cv2.warpAffine(m, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR)
                m = (m * al[by0:by1, bx0:bx1] * 0.96)[:, :, None]
                R = rgb[by0:by1, bx0:bx1]
                R[:] = R * (1 - m) + (line_color(c) if LOOK["board"] else color(c)) * m
        self.img = np.clip(np.dstack([rgb, al * 255]), 0, 255).astype(np.uint8)
        self.edge = None
        if edge and not FLAT:
            r = max(1, int(round(edge * scale)))
            e = cv2.dilate(self.img[:, :, 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
            e = cv2.GaussianBlur(e, (0, 0), max(0.7, r * 0.28)).astype(np.float32) / 255
            e = np.clip((e - 0.5) * 2.2 + 0.5, 0, 1)
            t = _tex_crop(h, w, rng)
            lo = np.clip(e - _moved(e, -1.4 * k, -1.4 * k), 0, 1)
            col = color("white") * np.clip(t, 0.9, 1.06)[:, :, None] * (1 - 0.24 * lo)[:, :, None]
            self.edge = np.clip(np.dstack([col * e[:, :, None], e * 255]), 0, 255).astype(np.uint8)
        q = 4
        a = self.img[:, :, 3] if self.edge is None else self.edge[:, :, 3]
        self.small = cv2.resize(a, (max(1, w // q), max(1, h // q)), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- putting pieces on a frame

def blit(dst, img, M):
    """Draw a premultiplied BGRA picture on a BGR frame through a 2x3 matrix."""
    H, W = dst.shape[:2]
    h, w = img.shape[:2]
    cx = np.array([0, w, w, 0]), np.array([0, 0, h, h])
    X = M[0, 0] * cx[0] + M[0, 1] * cx[1] + M[0, 2]
    Y = M[1, 0] * cx[0] + M[1, 1] * cx[1] + M[1, 2]
    x0, y0 = max(0, int(math.floor(X.min())) - 1), max(0, int(math.floor(Y.min())) - 1)
    x1, y1 = min(W, int(math.ceil(X.max())) + 1), min(H, int(math.ceil(Y.max())) + 1)
    if x1 - x0 < 1 or y1 - y0 < 1:
        return
    N = M.astype(np.float32).copy()
    N[0, 2] -= x0
    N[1, 2] -= y0
    s = cv2.warpAffine(img, N, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    roi = dst[y0:y1, x0:x1]
    inv = cv2.cvtColor(cv2.bitwise_not(s[:, :, 3]), cv2.COLOR_GRAY2BGR)
    cv2.multiply(roi, inv, roi, scale=1 / 255.0)
    cv2.add(roi, cv2.cvtColor(s, cv2.COLOR_BGRA2BGR), roi)


def blit_mask(dst, m, M):
    """Collect a shadow: keep the darkest of what is there and what is new."""
    H, W = dst.shape[:2]
    h, w = m.shape[:2]
    X = M[0, 0] * np.array([0, w, w, 0]) + M[0, 1] * np.array([0, 0, h, h]) + M[0, 2]
    Y = M[1, 0] * np.array([0, w, w, 0]) + M[1, 1] * np.array([0, 0, h, h]) + M[1, 2]
    x0, y0 = max(0, int(math.floor(X.min())) - 1), max(0, int(math.floor(Y.min())) - 1)
    x1, y1 = min(W, int(math.ceil(X.max())) + 1), min(H, int(math.ceil(Y.max())) + 1)
    if x1 - x0 < 1 or y1 - y0 < 1:
        return
    N = M.astype(np.float32).copy()
    N[0, 2] -= x0
    N[1, 2] -= y0
    s = cv2.warpAffine(m, N, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    roi = dst[y0:y1, x0:x1]
    cv2.max(roi, s, roi)
