"""Photos and video clips as pieces of paper: a printed picture with a border, or a clip on a phone."""
import subprocess

import cv2
import numpy as np

from .paper import _mask, _moved, _tex_crop, color, hand_cut, rect, rrect


class Photo:
    """A picture file as a print. Behaves like a Cut: it is 1000 units tall and centred."""

    def __init__(self, path, border="white", frame="print", crop=None):
        img = cv2.imread(path, cv2.IMREAD_COLOR) if path else None
        if path and img is None:
            raise ValueError(f"I can't open the picture {path!r}")
        if crop:  # x0, y0, x1, y1 as shares of the picture
            h, w = img.shape[:2]
            img = img[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)]
        self.image, self.border, self.frame = img, border, frame
        if img is not None:
            self.aspect = img.shape[1] / img.shape[0]
        self.ops = []

    @property
    def rim(self):
        return 34 if self.frame == "phone" else 26

    def bounds(self):
        w = 1000 * self.aspect
        return -w / 2 - self.rim, -500 - self.rim, w / 2 + self.rim, 500 + self.rim

    def pixels(self, w, h):
        k = cv2.INTER_AREA if self.image.shape[0] > h else cv2.INTER_CUBIC
        return cv2.resize(self.image, (w, h), interpolation=k)

    def build(self, scale, seed=1, edge=0):
        return PhotoSprite(self, scale, seed)


class Clip(Photo):
    """A video file. It plays from `start` when the actor appears."""

    def __init__(self, path, start=0.0, seconds=None, border="black", frame="phone", volume=0.0, fps=15):
        q = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
        if q.returncode:
            raise ValueError(f"I can't open the video {path!r}")
        self.w, self.h = (int(v) for v in q.stdout.strip().split(",")[:2])
        self.aspect = self.w / self.h
        self.need = None  # how long the scene is: more than that is never read
        self.path, self.start, self.seconds, self.border, self.frame, self.volume, self.fps = path, start, seconds, border, frame, volume, fps
        self.ops = []

    def read(self, w, h):
        long = min(v for v in (self.seconds, self.need, 9e9) if v)
        cmd = ["ffmpeg", "-v", "error", "-ss", str(self.start)] + (["-t", f"{long:.3f}"] if long < 9e9 else []) + ["-i", self.path, "-vf", f"fps={self.fps},scale={w}:{h}:flags=area",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


class PhotoSprite:
    def __init__(self, p, scale, seed):
        rng = np.random.default_rng(seed)
        self.scale = scale
        w, h = max(2, int(1000 * p.aspect * scale) // 2 * 2), max(2, int(1000 * scale) // 2 * 2)
        r = int(p.rim * scale)
        pad = r + 5
        W, H = w + 2 * pad, h + 2 * pad
        self.ox, self.oy = W / 2, H / 2
        if p.frame == "phone":
            outer = rrect(pad - r, pad - r, w + 2 * r, h + 2 * r, 78 * scale)
            inner = _mask(rrect(pad, pad, w, h, 48 * scale), H, W)
        else:
            outer = hand_cut(rect(pad - r, pad - r, w + 2 * r, h + 2 * r), rng, max(12, 60 * scale), 1.1 * max(.6, scale))
            inner = _mask(rect(pad, pad, w, h), H, W)
        m = _mask(outer, H, W)
        base = color(p.border) * _tex_crop(H, W, rng)[:, :, None]
        k = max(.8, 1.6 * min(1.4, scale * 1.6))
        base += (255 - base) * (.4 * np.clip(m - _moved(m, k, k), 0, 1))[:, :, None]
        base *= (1 - .28 * np.clip(m - _moved(m, -k, -k), 0, 1))[:, :, None]
        self.base = base * m[:, :, None]
        self.m, self.inner, self.box = m, inner, (pad, pad, w, h)
        self.grain = np.clip(1 + (_tex_crop(h, w, rng) - 1) * .32, .9, 1.1)[:, :, None].astype(np.float32)
        self.edge = None
        self.frames = p.read(w, h) if isinstance(p, Clip) else None
        self.fps = getattr(p, "fps", 0)
        self.shown = None
        a = (m * 255).astype(np.uint8)
        self.img = np.dstack([np.zeros((H, W, 3), np.uint8), a])
        self.small = cv2.resize(a, (max(1, W // 4), max(1, H // 4)), interpolation=cv2.INTER_AREA)
        self.show(p.pixels(w, h) if self.frames is None else self.frames[0])

    def show(self, pic):
        x, y, w, h = self.box
        full = self.base.copy()
        i = self.inner[y:y + h, x:x + w, None]
        full[y:y + h, x:x + w] = full[y:y + h, x:x + w] * (1 - i) + np.clip(pic.astype(np.float32) * self.grain, 0, 255) * i
        self.img[:, :, :3] = np.clip(full, 0, 255).astype(np.uint8)

    def seek(self, t):
        if self.frames is None or not len(self.frames):
            return
        n = min(len(self.frames) - 1, max(0, int(t * self.fps)))
        if n != self.shown:
            self.shown = n
            x, y, w, h = self.box
            i = self.inner[y:y + h, x:x + w]
            pic = self.frames[n]
            if i.min() > .999:
                self.img[y:y + h, x:x + w, :3] = pic
            else:
                k = (i * 255).astype(np.uint8)
                k3 = cv2.merge([k] * 3)
                b = np.clip(self.base[y:y + h, x:x + w], 0, 255).astype(np.uint8)
                self.img[y:y + h, x:x + w, :3] = cv2.add(cv2.multiply(pic, k3, scale=1 / 255), cv2.multiply(b, 255 - k3, scale=1 / 255))
