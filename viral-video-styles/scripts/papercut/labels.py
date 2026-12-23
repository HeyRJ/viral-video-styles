"""Words on paper: torn caption strips, title tape, cut-out letters and speech bubbles."""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from . import paper
from .paper import Cut, P, blob, color, curve, ellipse, font, has_hindi, pick_font, tint, _moved, _tex_crop


def _shadowed(rgb, al, U, k=1.0):
    """float rgb + alpha 0..1 to a premultiplied BGRA picture with a soft shadow under it."""
    p = int(30 * U * k) + 2
    rgb = cv2.copyMakeBorder(rgb, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    al = cv2.copyMakeBorder(al, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    sh = cv2.GaussianBlur(_moved(al, 5 * U * k, 9 * U * k), (0, 0), max(.8, 8 * U * k)) * .46
    out = al + sh * (1 - al)
    return np.clip(np.dstack([rgb * al[:, :, None], out * 255]), 0, 255).astype(np.uint8), p


def _torn(w, h, rng, rough, step):
    """The outline of a strip torn off by hand."""
    top = [(x, rng.normal(0, rough)) for x in np.arange(0, w, step)]
    right = [(w + rng.normal(0, rough), y) for y in np.arange(0, h, step)]
    bottom = [(x, h + rng.normal(0, rough)) for x in np.arange(w, 0, -step)]
    left = [(rng.normal(0, rough), y) for y in np.arange(h, 0, -step)]
    return P(*(top + right + bottom + left))


def _paper_shape(q, w, h, c, rng, rim=1.6):
    m = np.zeros((h * 2, w * 2), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round(q * 32))], 255, cv2.LINE_AA, 4)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    img = color(c) * _tex_crop(h, w, rng)[:, :, None]
    lo = np.clip(m - _moved(m, -rim, -rim), 0, 1)
    hi = np.clip(m - _moved(m, rim, rim), 0, 1)
    img = img + (255 - img) * (.4 * hi)[:, :, None]
    img *= (1 - .26 * lo)[:, :, None]
    return img, m


def split_marks(text):
    """'Pebbles? *Too much* work' -> [('Pebbles?', False), ('Too', True), ('much', True), ('work', False)]"""
    out, on, cur, marked = [], False, "", False
    for ch in text + " ":
        if ch == "*":
            on = not on
        elif ch.isspace():
            if cur:
                out.append((cur, marked))
            cur, marked = "", False
        else:
            cur += ch
            marked = marked or on
    return out


# English: a caption should not end on these, but it may well start with one
SMALL = set("a an the to of in on at is was were are and or but so his her its my your our their he she it i we they for with by from as be that this aur ek jab tab phir lekin और एक जब तब फिर लेकिन".split())
# Hindi: these belong to the word before them, so a caption should not start with one
TAIL = set("ka ki ke ko se mein ne hai hain ho tha thi gaya gayi gaye raha rahi rahe wala wali wale bhi का की के को से में ने है हैं हो था थी थे गया गई गए गयी रहा रही रहे वाला वाली वाले भी ही पर तो".split())


def _plain(w):
    return "".join(ch for ch in w.lower() if ch.isalnum() or "\u0900" <= ch <= "\u0963")


def _wide(w):
    """How long a word looks: Hindi vowel signs take no room of their own."""
    return sum(1 for ch in w if not ("\u0900" <= ch <= "\u0903" or ch == "\u093c" or "\u0941" <= ch <= "\u0948" or ch == "\u094d"))


def phrases(text, most=26):
    """Cut a line into short captions: at punctuation if possible, never in the middle of red words."""
    words = split_marks(text)
    n = len(words)
    if not n:
        return []
    ln = [_wide(w) + 1 for w, _ in words]

    def cost(i, j):
        c = sum(ln[i:j]) - 1
        x = max(0, c - most) ** 2 * .6 + (0 if c >= 11 else (11 - c) * 1.3)
        x += 9  # fewer, fuller captions
        if j < n:
            w, m = words[j - 1]
            end = w[-1] in ".?!,;:।…"
            x += 0 if w[-1] in ".?!।…" else 3 if end else 9
            if m and words[j][1] and not end:
                x += 22
            nxt = _plain(words[j][0])
            if _plain(w) in SMALL and not end:
                x += 10
            elif nxt in SMALL:
                x -= 4  # a new part of the sentence starts here
            if nxt in TAIL and not end:
                x += 26
        x += sum(14 for k in range(i, j - 1) if words[k][0][-1] in ".?!।…")
        return x

    best, back = [0] + [1e9] * n, [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - 9), j):
            c = best[i] + cost(i, j)
            if c < best[j]:
                best[j], back[j] = c, i
    out, j = [], n
    while j:
        out.append(words[back[j]:j])
        j = back[j]
    return out[::-1]


def caption(words, W, U, seed=1, c="white", ink="ink", mark="red", size=88, caps=True, wide=.84):
    """One torn strip with bold words. Returns (picture, half width, half height)."""
    rng = np.random.default_rng(seed)
    words = [(w.upper() if caps and not has_hindi(w) else w, m) for w, m in words]
    kind = pick_font("title", " ".join(w for w, _ in words))
    size = size * U * (1.08 if kind == "caption" else 1)
    maxw = W * wide - 90 * U
    for _ in range(12):
        f = font(kind, size)
        sp = f.getlength(" ") * 1.05
        lines, cur, cw = [], [], 0
        for w, m in words:
            ww = f.getlength(w)
            if cur and cw + sp + ww > maxw:
                lines.append((cur, cw))
                cur, cw = [], 0
            cur.append((w, m, cw + (sp if cw else 0), ww))
            cw += (sp if cw else 0) + ww
        lines.append((cur, cw))
        if len(lines) <= 2 and max(l[1] for l in lines) <= maxw:
            break
        size *= .92
    if len(lines) == 2:  # two lines of about the same width look better than a full one and a leftover
        ww = [f.getlength(w) for w, _ in words]

        def row(a, b):
            cur, cw = [], 0
            for k in range(a, b):
                x = cw + (sp if cw else 0)
                cur.append((words[k][0], words[k][1], x, ww[k]))
                cw = x + ww[k]
            return cur, cw
        cuts = [(row(0, k), row(k, len(words)), k) for k in range(1, len(words))]
        good = [v for v in cuts if max(v[0][1], v[1][1]) <= maxw]
        if good:
            pick = min(good, key=lambda v: max(v[0][1], v[1][1]) * (1.4 if _plain(words[v[2]][0]) in TAIL and v[2] > 1 else 1))
            lines = [pick[0], pick[1]]
    if paper.FLAT:  # plain white letters with a dark rim
        lh = size * 1.14
        w, h = int(max(l_[1] for l_ in lines) + 60 * U), int(lh * len(lines) + 50 * U)
        st = max(2, int(9 * U))
        rgb, al = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
        rim = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(rim)
        for i, (ws, lw) in enumerate(lines):
            for s, mk, x, _ in ws:
                d.text(((w - lw) / 2 + x, 25 * U + lh * (i + .5)), s, font=f, fill=255, anchor="lm", stroke_width=st, stroke_fill=255)
        al = np.maximum(np.asarray(rim, np.float32) / 255, cv2.GaussianBlur(np.asarray(rim, np.float32) / 255, (0, 0), 10 * U) * .75)
        for col, flag in (("white", False), (mark, True)):
            t = Image.new("L", (w, h), 0)
            d = ImageDraw.Draw(t)
            for i, (ws, lw) in enumerate(lines):
                for s, mk, x, _ in ws:
                    if mk == flag:
                        d.text(((w - lw) / 2 + x, 25 * U + lh * (i + .5)), s, font=f, fill=255, anchor="lm")
            q = (np.asarray(t, np.float32) / 255)[:, :, None]
            cc = np.array(paper.LOOK["mark"] if flag else (250, 252, 254), np.float32)
            rgb = rgb * (1 - q) + cc * q
        out = np.clip(np.dstack([rgb, al * 255]), 0, 255).astype(np.uint8)
        return out, w / 2, h / 2
    lh = size * (1.02 if kind == "title" else 1.12)
    px, py = 42 * U, (24 if kind == "title" else 16) * U
    w, h = int(max(l[1] for l in lines) + px * 2), int(lh * len(lines) + py * 2)
    pad = int(12 * U) + 2
    q = _torn(w, h, rng, 3.4 * U, 15 * U) + pad
    img, m = _paper_shape(q, w + pad * 2, h + pad * 2, c, rng, 1.5 * U)
    inner = _torn(w - 14 * U, h - 14 * U, rng, 1.6 * U, 22 * U) + pad + 7 * U
    im2, m2 = _paper_shape(inner, w + pad * 2, h + pad * 2, tint(c, -.035), rng, 1)
    img = img * (1 - m2[:, :, None]) + im2 * m2[:, :, None]
    for col, flag in ((ink, False), (mark, True)):
        t = Image.new("L", (w + pad * 2, h + pad * 2), 0)
        d = ImageDraw.Draw(t)
        for i, (ws, lw) in enumerate(lines):
            x0 = pad + (w - lw) / 2
            for s, mk, x, _ in ws:
                if mk == flag:
                    d.text((x0 + x, pad + py + lh * (i + .5)), s, font=f, fill=255, anchor="lm")
        a = (np.asarray(t, np.float32) / 255 * m * .97)[:, :, None]
        img = img * (1 - a) + color(col) * a
    out, p = _shadowed(img, m, U)
    return out, out.shape[1] / 2, out.shape[0] / 2


def tape(text, W, U, seed=1, c="yellow", ink="ink", size=104, wide=.90, caps=True, zigzag=True):
    """A strip of tape with zigzag ends, for titles."""
    rng = np.random.default_rng(seed)
    s = text.upper() if caps and not has_hindi(text) else text
    kind = pick_font("title", s)
    size = size * U
    words = s.split()
    for _ in range(16):
        f = font(kind, size)
        lines = [s]
        if f.getlength(s) > W * wide - 90 * U and len(words) > 1:
            best = min(range(1, len(words)), key=lambda i: max(f.getlength(" ".join(words[:i])), f.getlength(" ".join(words[i:]))))
            lines = [" ".join(words[:best]), " ".join(words[best:])]
        if max(f.getlength(l) for l in lines) <= W * wide - 90 * U:
            break
        size *= .93
    if paper.FLAT:  # big letters with a rim and a glow
        lh = size * 1.12
        w, h = int(max(f.getlength(l) for l in lines) + 120 * U), int(lh * len(lines) + 90 * U)
        rim, t = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
        for i, l in enumerate(lines):
            at = (w / 2, 45 * U + lh * (i + .5))
            ImageDraw.Draw(rim).text(at, l, font=f, fill=255, anchor="mm", stroke_width=max(2, int(9 * U)), stroke_fill=255)
            ImageDraw.Draw(t).text(at, l, font=f, fill=255, anchor="mm")
        r_, q = np.asarray(rim, np.float32) / 255, (np.asarray(t, np.float32) / 255)[:, :, None]
        col = np.array((250, 252, 254), np.float32) if c in ("white", "black") else np.array((24, 206, 255), np.float32) if c == "yellow" else color(c)
        red = paper.LOOK["night"] and c not in ("white", "black")
        if red:
            col = np.array((36, 24, 232), np.float32)
        shade = np.linspace(*((1.12, .62) if red else (1.06, .88)), h)[:, None, None]
        glow = cv2.GaussianBlur(r_, (0, 0), 18 * U)
        al = np.maximum(r_, glow * (.8 if red else .45))
        rgb = np.clip(col * shade, 0, 255) * q
        if red:
            rgb = rgb + np.array((6, 4, 60), np.float32) * (glow * (1 - r_) * .8)[:, :, None]
        return np.clip(np.dstack([rgb, al * 255]), 0, 255).astype(np.uint8), w / 2, h / 2
    lh = size * (1.0 if kind == "title" else 1.1)
    w, h = int(max(f.getlength(l) for l in lines) + 84 * U), int(lh * len(lines) + 40 * U)
    pad = int(8 * U) + 2
    if zigzag:
        z = 13 * U
        n = max(3, int(h / (22 * U)))
        r = [(w - (0 if i % 2 else z), h * i / n) for i in range(n + 1)]
        l_ = [((0 if i % 2 else z), h * i / n) for i in range(n, -1, -1)]
        q = P(*(r + l_)) + pad
    else:
        q = P((0, 0), (w, rng.normal(0, 3 * U)), (w + rng.normal(0, 4 * U), h), (rng.normal(0, 4 * U), h + rng.normal(0, 3 * U))) + pad
    img, m = _paper_shape(q, w + pad * 2, h + pad * 2, c, rng, 1.5 * U)
    t = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    d = ImageDraw.Draw(t)
    for i, l in enumerate(lines):
        d.text((pad + w / 2, pad + 20 * U + lh * (i + .5)), l, font=f, fill=255, anchor="mm")
    a = (np.asarray(t, np.float32) / 255 * m * .97)[:, :, None]
    img = img * (1 - a) + color(ink) * a
    out, p = _shadowed(img, m, U)
    return out, out.shape[1] / 2, out.shape[0] / 2


def letter(ch, size, c, seed, edge="white", kind="title"):
    """One letter cut out of coloured paper, with a white border and a shadow. size in pixels."""
    rng = np.random.default_rng(seed)
    kind = pick_font(kind, ch)
    f = font(kind, size)
    l, t, r, b = f.getbbox(ch)
    e = max(2, int(size * .055))
    pad = e + 4
    w, h = int(r - l + pad * 2), int(b - t + pad * 2)
    pil = Image.new("L", (w, h), 0)
    ImageDraw.Draw(pil).text((pad - l, pad - t), ch, font=f, fill=255)
    m = np.asarray(pil, np.float32) / 255
    k = np.ones((2 * e + 1, 2 * e + 1), np.uint8)
    o = cv2.dilate((m * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, k.shape))
    o = cv2.GaussianBlur(o, (0, 0), e * .35).astype(np.float32) / 255
    o = np.clip((o - .5) * 2.4 + .5, 0, 1)
    U = size / 150
    if paper.FLAT:
        edge = "#07050A"
    base = color(edge) * np.clip(_tex_crop(h, w, rng), .9, 1.06)[:, :, None]
    base *= (1 - .24 * np.clip(o - _moved(o, -1.6 * U, -1.6 * U), 0, 1))[:, :, None]
    img = color(c) * _tex_crop(h, w, rng)[:, :, None]
    r_ = 1.8 * U
    img += (255 - img) * (.42 * np.clip(m - _moved(m, r_, r_), 0, 1))[:, :, None]
    img *= (1 - .28 * np.clip(m - _moved(m, -r_, -r_), 0, 1))[:, :, None]
    sh = cv2.GaussianBlur(_moved(m, 3 * U, 4 * U), (0, 0), 2.6 * U) * .4 * (1 - m)
    base *= (1 - sh)[:, :, None]
    rgb = base * (1 - m[:, :, None]) + np.clip(img, 0, 255) * m[:, :, None]
    out, p = _shadowed(rgb, o, U, .8)
    return out, out.shape[1] / 2, (b + t) / 2 - 0, f.getlength(ch), (p + pad)


def bubble(text, U, seed=1, c="white", ink="ink", mark="red", size=58, most=17, tail=(-.2, 1), thought=False, wide=None):
    """A speech bubble. Returns (picture, x and y of its middle, x and y of the tail tip) in pixels."""
    rng = np.random.default_rng(seed)
    kind = "caption"
    f = font(kind, size * U)
    words = split_marks(text)
    lines, cur, n = [], [], 0
    for w, m in words:
        if cur and n + len(w) > most:
            lines.append(cur)
            cur, n = [], 0
        cur.append((w, m))
        n += len(w) + 1
    lines.append(cur)
    sp = f.getlength(" ")
    lw = [sum(f.getlength(w) for w, _ in l) + sp * (len(l) - 1) for l in lines]
    lh = size * U * 1.06
    w, h = max(lw) + 78 * U, lh * len(lines) + 46 * U
    pad = 90 * U
    cw, chh = int(w + pad * 2), int(h + pad * 2)
    x0, y0, x1, y1 = pad, pad, pad + w, pad + h
    r = min(h / 2, 46 * U)
    body = blob((x0 + r, y0), ((x0 + x1) / 2, y0 - 5 * U), (x1 - r, y0), (x1 + 2 * U, y0 + r * .5), (x1 + 5 * U, (y0 + y1) / 2), (x1 + 2 * U, y1 - r * .5), (x1 - r, y1),
                ((x0 + x1) / 2, y1 + 5 * U), (x0 + r, y1), (x0 - 2 * U, y1 - r * .5), (x0 - 5 * U, (y0 + y1) / 2), (x0 - 2 * U, y0 + r * .5))
    tx, ty = (x0 + x1) / 2 + tail[0] * w, (y1 + 62 * U) if tail[1] > 0 else (y0 - 62 * U)
    bx = min(max((x0 + x1) / 2 + tail[0] * w * .62, x0 + 60 * U), x1 - 60 * U)
    by = y1 - 8 * U if tail[1] > 0 else y0 + 8 * U
    img, m = _paper_shape(body, cw, chh, c, rng, 1.5 * U)
    if thought:
        for k, rad in ((.42, 15), (.86, 9)):
            i2, m2 = _paper_shape(ellipse(bx + (tx - bx) * k, by + (ty - by) * k + 14 * U, rad * U, rad * U), cw, chh, c, rng, 1.5 * U)
            img = img * (1 - m2[:, :, None]) + i2 * m2[:, :, None]
            m = np.maximum(m, m2)
    else:
        i2, m2 = _paper_shape(P((bx - 30 * U, by), (bx + 30 * U, by), (tx, ty)), cw, chh, c, rng, 1.5 * U)
        m2 = m2 * (1 - m)
        img = img * (1 - m2[:, :, None]) + i2 * m2[:, :, None]
        m = np.maximum(m, m2)
    for col, flag in ((ink, False), (mark, True)):
        t = Image.new("L", (cw, chh), 0)
        d = ImageDraw.Draw(t)
        for i, l in enumerate(lines):
            x = (x0 + x1) / 2 - lw[i] / 2
            for s, mk in l:
                if mk == flag:
                    d.text((x, y0 + 23 * U + lh * (i + .5)), s, font=f, fill=255, anchor="lm")
                x += f.getlength(s) + sp
        a = (np.asarray(t, np.float32) / 255 * m * .97)[:, :, None]
        img = img * (1 - a) + color(col) * a
    out, p = _shadowed(img, m, U)
    return out, (p + (x0 + x1) / 2, p + (y0 + y1) / 2), (p + tx, p + ty), (w, h)


def card(U, seed=1, title=None, lines=(), button=None, c="white", accent="teal", w=560, icon=None):
    """A paper card: a phone screen, a news cutting, a result, an ID."""
    rng = np.random.default_rng(seed)
    from . import props
    t = Cut()
    lines = [lines] if isinstance(lines, str) else list(lines)
    h = 70 + (120 if title else 0) + 84 * len(lines) + (150 if button else 0) + (270 if icon else 0)
    from .paper import rrect, rect
    t.paper(rrect(-w / 2, -h / 2, w, h, 34), c)
    y = -h / 2 + 40
    if title:
        t.paper(rrect(-w / 2 + 24, y - 14, w - 48, 104, 20), accent, lift=.6)
        t.text(title, 0, y + 38, min(74, (w - 90) / max(3, len(title) * .56)), "white")
        y += 124
    if icon:
        ic, tall, cen = props.make(icon)
        k = 230 / tall
        t.add(ic, 0, y + (125 if cen else 240), k)
        y += 270
    for l in lines:
        t.text(l.replace("*", ""), 0, y + 38, min(62, (w - 70) / max(3, len(l) * .54)), "red" if l.startswith("*") else "ink")
        y += 84
    if button:
        t.paper(rrect(-w / 2 + 46, y + 8, w - 92, 108, 50), "red", lift=.9).text(button, 0, y + 62, min(70, (w - 150) / max(3, len(button) * .58)), "white")
    return t, h
