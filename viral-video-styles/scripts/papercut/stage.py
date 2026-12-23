"""The stage: a film is a list of scenes, a scene is a place with actors in it, and actors are told what to do and when."""
import difflib
import math
import os
import random
import shutil
import subprocess
import tempfile
from types import SimpleNamespace

import cv2
import numpy as np

from . import cast, labels, paper, places, props, sound
from .media import Clip, Photo
from .motion import EASE, POSE_FPS, Joint, Pose, Rig, Spans, Steps, Track, draw_pieces, draw_shadow, mat
from .paper import Cut, P, blob, blit, circle, color, ellipse, rect, rrect, star, tint

FPS = 30
SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
DEFAULT_SIZE = dict(person=.40, kid=.33, beast=.24, bird=.22, tortoise=.17, croc=.12, snake=.16, fish=.12, bug=.10, owl=.26, frog=.15)
EMOTES = dict(love=("heart", {}), idea=("bulb", {}), question=("question", {}), shock=("exclaim", {}), money=("coin", {}), sweat=("drop", {}), star=("star", {}), yes=("tick", {}), no=("cross", {}))


def _pick(name, options, what):
    if name in options:
        return name
    near = difflib.get_close_matches(str(name), options, 3)
    raise ValueError(f"I don't know the {what} {name!r}." + (f" Did you mean {' or '.join(near)}?" if near else "") + f" Use one of: {', '.join(options)}")


def _call(fn, what, look):
    """Call a drawing function; if an option is wrong, say which ones exist."""
    try:
        return fn(**look)
    except TypeError as e:
        import inspect
        if "argument" not in str(e):
            raise
        ok = [p for p in inspect.signature(fn).parameters if p not in ("self", "kw")]
        raise ValueError(f"{what} has no option like that ({e}). It takes: {', '.join(ok)}") from None


def flip_cut(c):
    """The same thing facing the other way, with its writing still readable."""
    out = Cut()
    for op in c.ops:
        if op[0] == "text":
            out.ops.append(("text", op[1], -op[2], op[3], op[4], op[5], op[6], -op[7]))
        else:
            s = op[1].copy()
            s[:, 0] *= -1
            out.ops.append((op[0], s[::-1]) + op[2:])
    return out


class Thing(cast.Puppet):
    """A prop: one piece of paper, with other versions of itself it can change into."""

    def __init__(self, cuts, tall, edge=9):
        x0 = min(c.bounds()[0] for c in cuts)
        x1 = max(c.bounds()[2] for c in cuts)
        super().__init__([Joint("it", None, variants={str(i): c for i, c in enumerate(cuts)})], tall, None, edge, x1 - x0)
        self.hands = {"right": "it", "left": "it"}

    def pose(self, st):
        p = Pose()
        p.set("it", var=str(st.version))
        return p


class Character(cast.Puppet):
    """Your own drawing with a face on it. Give it to scene.add(...)."""

    def __init__(self, cut, tall, eyes, mouth, eye=(27, 31), mouth_size=1.0, brow="black", lid="skin", edge=9):
        f = cast.Face(tuple(eyes), eye, eye[0] * .48, tuple(mouth), mouth_size, -eye[1] * 1.75, brow, eye[0] * 1.6, lid)
        jt = [Joint("hips", None), Joint("skull", cut, "hips", 0, 0, 1)] + f.joints(2, "hips")
        super().__init__(jt, tall, f, edge)
        self.hands = {"right": "hips", "left": "hips"}

    def pose(self, st):
        p = super().pose(st)
        p.set("hips", ky=1 + .012 * math.sin(st.t * 3.3), deg=1.4 * math.sin(st.t * 1.7))
        return p


class Actor:
    """Something on the stage. Times are seconds from the start of its scene; x and y are 0..1 of the picture."""

    def __init__(self, scene, name, x=.5, y=None, size=None, flip=False, mood="neutral", z=None, rot=0, gesture="rest", **look):
        self.scene, self.name = scene, name if isinstance(name, str) else type(name).__name__.lower()
        self.seed = (len(scene.actors) + 1) * 37 + scene.index * 101 + scene.film.seed
        self.kind, self.center = None, False
        self.look_args = dict(look)
        if isinstance(name, cast.Puppet):
            self.pup = name
            d = .34
        elif isinstance(name, (Cut, Photo)):
            b = name.bounds()
            self.pup, self.center = Thing([flip_cut(name) if flip and isinstance(name, Cut) else name], look.pop("tall", b[3] - b[1])), True
            self.kind, d = "prop", .2
        else:
            n = name.lower().replace(" ", "_").replace("-", "_")
            pup = _call(cast.kind(n), name, look) if cast.kind(n) else None
            if pup:
                self.pup = pup
                k = type(pup).__name__.lower()
                d = DEFAULT_SIZE.get("kid" if k == "person" and pup.legk < 1 else k, .3)
                d *= getattr(pup, "size_hint", 1.0)
            elif n in props.PROPS:
                fn, tall, self.center = props.PROPS[n]
                c = _call(fn, name, look)
                self.pup = Thing([flip_cut(c) if flip else c], tall)
                self.kind = "prop"
                self._prop, self._flipped = n, flip
                d = tall / 1920
            else:
                allnames = sorted(props.PROPS) + [v for l in cast.names().values() for v in l]
                _pick(n, allnames, "character or thing")
        if y is None:
            y = scene.ground if not self.center else .45
        W, H = scene.film.W, scene.film.H
        self.size0 = size or d
        self.X, self.Y, self.S, self.R = Track(x), Track(y), Track(self.size0), Track(rot)
        self.POP, self.KX, self.KY, self.TILT, self.TURN = Track(1), Track(1), Track(1), Track(0), Track(0)
        self.LX, self.LY = Track(0), Track(0)
        self.side = -1 if flip and self.kind != "prop" else 1
        self.dir = Steps(self.side)
        self.frontal = isinstance(self.pup, (cast.Person, cast.Owl, cast.Frog, Character)) or self.kind == "prop"
        if self.frontal and flip and self.kind != "prop":
            self.TURN = Track(-.9)
        self.mood_, self.gest, self.vis, self.ver = Steps(cast.mood_name(mood)), Steps(self._gesture(gesture)), Steps(True), Steps(0)
        self.SIT = Track(1 if gesture == "sit" and isinstance(self.pup, cast.Person) else 0)  # 0 stands, 1 sits; the arms are free
        self.talks, self.walks, self.flies, self.shakes, self.hops, self.floats, self.arcs = (Spans() for _ in range(7))
        self.z = z
        self.held = None  # (holder, hand, t0, t1, dx, dy, rot)
        self.is_clip = isinstance(name, Clip)
        self.media = name if self.is_clip else None

    # ---- helpers

    def _gesture(self, g):
        if self.kind == "prop":
            return "rest"
        ok = tuple(self.pup.gestures) or ("rest",)
        return _pick(g, ok if "rest" in ok else ok + ("rest",), f"action for {self.name}")

    def _t(self, at):
        return self.scene.when(at)

    def _hear(self, name, at, k=1.0):
        self.scene.noises.append((self._t(at), name, k, self.seed))

    # ---- coming and going

    def enter(self, side="left", at=0, by=.7, sound="whoosh"):
        """Slide in from left, right, top or bottom to where it stands."""
        at = self._t(at)
        x, y = self.X.at(at), self.Y.at(at)
        self.vis.v0 = False
        self.vis.set(at, True)
        if side in ("left", "right"):
            self.X = Track(-.45 if side == "left" else 1.45).to(at, by, x, "out")
        else:
            self.Y = Track(-.35 if side == "top" else 1.5).to(at, by, y, "out" if side == "bottom" else "bounce")
        if sound:
            self._hear(sound, at)
        return self

    def pop(self, at=0, by=.32, sound="pop"):
        """Appear by popping up."""
        at = self._t(at)
        self.vis.v0 = False
        self.vis.set(at, True)
        self.POP = Track(.05).to(at, by, 1, "back")
        if sound:
            self._hear(sound, at)
        return self

    def drop(self, at=0, by=.55, sound="thud"):
        """Fall in from above and bounce."""
        self.enter("top", at, by, None)
        if sound:
            self._hear(sound, self._t(at) + by * .37)
        return self

    def exit(self, side="right", at=0, by=.6, sound="whoosh"):
        at = self._t(at)
        if side in ("left", "right"):
            self.X.to(at, by, -.5 if side == "left" else 1.5, "in")
        elif side == "pop":
            self.POP.to(at, .2, .02, "in")
        else:
            self.Y.to(at, by, -.5 if side == "top" else 1.6, "in")
        self.vis.set(at + by, False)
        if sound:
            self._hear(sound, at, .8)
        return self

    def hide(self, at=0):
        self.vis.set(self._t(at), False)
        return self

    def show(self, at=0):
        if not self.vis.segs:
            self.vis.v0 = False
        self.vis.set(self._t(at), True)
        return self

    # ---- moving

    def move(self, x=None, y=None, at=0, by=.8, ease="inout"):
        at = self._t(at)
        if x is not None:
            self.X.to(at, by, x, ease)
        if y is not None:
            self.Y.to(at, by, y, ease)
        return self

    def _face_to(self, dx, at):
        if abs(dx) < 1e-3:
            return
        s = 1 if dx > 0 else -1
        if self.frontal:
            self.TURN.to(at, .15, .9 * s)
        self.dir.set(at, s)

    def walk(self, x, at=0, by=2.0, speed=1.0, sound=True):
        """Walk to x."""
        at = self._t(at)
        self._stand(at)
        if self.gest.at(at) == "sit":
            self.gest.set(at, "rest")
        self._face_to(x - self.X.at(at), at)
        self.X.to(at, by, x, "linear")
        self.walks.add(at, at + by, speed)
        if self.frontal and self.kind != "prop":
            self.TURN.to(at + by, .2, .25 * (1 if x >= self.X.at(at) else -1))
        if sound and self.kind != "prop":
            for i in range(int(by * 3 * speed)):
                self._hear("step", at + (i + .5) / (3 * speed), .5)
        return self

    def run(self, x, at=0, by=1.0, sound=True):
        if "run" in self.pup.gestures:
            self.do("run", at, by=by)
        return self.walk(x, at, by, 1.9, sound)

    def walk_here(self, at=0, by=2.0, speed=1.0):
        """Walk on the spot, for a moving background."""
        at = self._t(at)
        self.walks.add(at, at + by, speed)
        if self.frontal and self.kind != "prop":
            self.TURN.to(at, .15, .8 * self.dir.at(at))
        return self

    def fly(self, x=None, y=None, at=0, by=1.2, sound=True):
        """Fly to a point (birds flap, others just glide)."""
        at = self._t(at)
        if x is not None:
            self._face_to(x - self.X.at(at), at)
            self.X.to(at, by, x, "slow")
        if y is not None:
            self.Y.to(at, by, y, "slow")
        self.flies.add(at, at + by)
        if sound and isinstance(self.pup, cast.Bird):
            for i in range(int(by * 5)):
                self._hear("flap", at + i / 5, .55)
        return self

    def hop(self, times=1, x=None, at=0, by=None, height=.05, sound="boing"):
        """Jump on the spot, or towards x."""
        at = self._t(at)
        by = by or .34 * times
        self.hops.add(at, at + by, (times, height))
        if x is not None:
            self._face_to(x - self.X.at(at), at)
            self.X.to(at, by, x, "linear")
        if sound:
            self._hear(sound, at, .5)
        return self

    def toss(self, x, y, at=0, by=.5, height=.12, sound=None):
        """Fly through the air in an arc to (x, y)."""
        at = self._t(at)
        self.X.to(at, by, x, "linear")
        self.Y.to(at, by, y, "linear")
        self.arcs.add(at, at + by, height)
        self.R.to(at, by, self.R.at(at) + random.Random(self.seed).choice((-200, 160, 240)), "linear")
        if sound:
            self._hear(sound, at + by)
        return self

    def turn(self, way="left", at=0):
        self._face_to(-1 if way == "left" else 1, self._t(at))
        return self

    def tilt(self, deg, at=0, by=.4, ease="inout"):
        self.R.to(self._t(at), by, deg, ease)
        return self

    def spin(self, turns=1, at=0, by=.8):
        at = self._t(at)
        self.R.to(at, by, self.R.at(at) + 360 * turns, "inout")
        return self

    def grow(self, size, at=0, by=.5, ease=None):
        """Change size: a share of the picture's height."""
        self.S.to(self._t(at), by, size, ease or ("back" if by <= .8 else "inout"))
        return self

    def squash(self, at=0, k=.25, by=.3):
        """A quick squash and stretch, for a landing or a surprise."""
        at = self._t(at)
        self.KY.to(at, by * .3, 1 - k, "out").to(at + by * .3, by * .35, 1 + k * .5).to(at + by * .65, by * .35, 1)
        self.KX.to(at, by * .3, 1 + k * .7, "out").to(at + by * .3, by * .35, 1 - k * .3).to(at + by * .65, by * .35, 1)
        return self

    def shake(self, at=0, by=.5, k=1.0):
        at = self._t(at)
        self.shakes.add(at, at + by, k)
        return self

    shade_k = 1.0

    def shade(self, k=.05):
        """Only a dark shape."""
        self.shade_k = k
        return self

    def float(self, at=0, by=99, k=.012):
        """Bob gently up and down."""
        at = self._t(at)
        self.floats.add(at, at + by, k)
        return self

    # ---- acting

    def feel(self, mood, at=0):
        self.mood_.set(self._t(at), cast.mood_name(mood))
        return self

    def do(self, gesture, at=0, by=None):
        """Arms and body: see the list of actions. by = go back to rest after this many seconds."""
        at = self._t(at)
        g = self._gesture(gesture)
        if isinstance(self.pup, cast.Person):  # somebody who sits stays seated while the arms do something else
            if g == "sit" and at <= .01:
                self.SIT, self.gest.v0 = Track(1), "sit"
            elif g == "sit":
                self.SIT.to(at, .3, 1)
            elif g in ("stand", "sit_floor", "kneel", "run", "dance"):
                self._stand(at)
            elif g == "rest" and self.SIT.at(at) > .5:
                g = "sit"
        self.gest.set(at, g)
        if by:
            self.gest.set(at + by, "sit" if self.SIT.at(at + by) > .5 else "rest")
        return self

    def _stand(self, at):
        if self.SIT.at(at) > 0:
            self.SIT.to(at, .25, 0)

    def look(self, where, at=0, by=.15):
        """left, right, up, down, camera, or another actor."""
        at = self._t(at)
        if isinstance(where, Actor):
            dx, dy = where.X.at(at) - self.X.at(at), (where.Y.at(at) - self.Y.at(at)) + (self.S.at(at) * .7 if not where.center else self.S.at(at) * .7)
            n = math.hypot(dx, dy) + 1e-6
            lx, ly = dx / n, dy / n * .8
        else:
            lx, ly = dict(left=(-1, 0), right=(1, 0), up=(0, -1), down=(0, 1), camera=(0, 0))[_pick(where, ("left", "right", "up", "down", "camera"), "direction")]
        if not self.frontal:
            lx *= self.dir.at(at)
        self.LX.to(at, by, lx)
        self.LY.to(at, by, ly)
        return self

    def nod(self, deg=12, at=0, by=.4):
        at = self._t(at)
        self.TILT.to(at, by / 2, deg).to(at + by / 2, by / 2, 0)
        return self

    def talk(self, at=0, by=1.5):
        """Move the mouth."""
        at = self._t(at)
        self.talks.add(at, at + by)
        return self

    def says(self, text, at=0, by=1.8, side=None, size=None, thought=False):
        """A speech bubble, and the mouth moves with it."""
        at = self._t(at)
        if not thought:
            self.talks.add(at, at + min(by, .25 + len(text) * .055))
        self.scene.bubbles.append(dict(who=self, text=text, t0=at, t1=at + by, side=side, size=size, thought=thought))
        self._hear("pop", at)
        return self

    def thinks(self, text, at=0, by=1.8, side=None, size=None):
        return self.says(text, at, by, side, size, True)

    def emote(self, what, at=0, by=1.0):
        """A small sign over the head: love, idea, question, shock, money, sweat, star, yes, no, zzz."""
        at = self._t(at)
        if what == "zzz":
            self.scene.emotes.append((self, "zzz", at, at + by))
        else:
            n, kw = EMOTES[_pick(what, tuple(EMOTES) + ("zzz",), "sign")]
            self.scene.emotes.append((self, (n, tuple(kw.items())), at, at + by))
            self._hear("ding" if what in ("idea", "yes", "star") else "coin" if what == "money" else "wrong" if what == "no" else "pop", at, .7)
        return self

    def hold(self, thing, at=0, until=None, hand="right", dx=0, dy=0, rot=0):
        """Take a thing in the hand (or beak). It stays with the hand until `until`, then lies where it was let go."""
        t0 = self._t(at)
        t1 = self._t(until) if until is not None else 1e9
        thing.held = (self, hand, t0, t1, dx, dy, rot)
        return self

    def change(self, at=0, sound=None, **look):
        """Turn a prop into another version of itself, for example pot.change(at=2, water=.8)."""
        if self.kind != "prop" or not hasattr(self, "_prop"):
            raise ValueError("change() is for props. For a character use feel() and do().")
        self.look_args.update(look)
        c = _call(props.PROPS[self._prop][0], self.name, self.look_args)
        cuts = list(self.pup.rig.by["it"].variants.values()) + [flip_cut(c) if self._flipped else c]
        self.pup = Thing(cuts, self.pup.rig.tall)
        self.ver.set(self._t(at), len(cuts) - 1)
        if sound:
            self._hear(sound, at)
        return self

    # ---- drawing

    def state(self, t, voice=None):
        g, dt = self.gest.at(t), self.gest.since(t)
        was = self.gest.at(t - dt - .001) if dt < .3 else g
        w = self.walks.at(t)
        tk = self.talks.at(t)
        mouth, now = None, False
        if tk:
            loud = voice(t) if voice else 1
            now = loud > .16
            if now:
                k = int(t * 9 + self.seed)
                mouth = ("talk_a", "talk_o", "talk_e", "talk_a", "small", "talk_o", "talk_a", "talk_e")[(k * 7 + k // 3) % 8]
            else:
                mouth = "small"
        b = (t + self.seed * .37) % 3.1
        blink = b < .13 or (1.55 < b < 1.66 and self.seed % 3 == 0)
        sp = w[0] if w else 0
        return SimpleNamespace(t=t + self.seed * .13, mood=self.mood_.at(t), look=(self.LX.at(t), self.LY.at(t)), talk=mouth, talk_now=now, blink=blink,
                               turn=self.TURN.at(t), sit=self.SIT.at(t), gesture=g, gesture_was=was, gesture_mix=EASE["back"](min(1, dt / .26)) if dt < .26 and self.gest.segs else 1,
                               walk=bool(w), walk_phase=(t * 9.4 * sp), fly=bool(self.flies.at(t)), head_tilt=self.TILT.at(t),
                               facing_sign=self.dir.at(t), version=self.ver.at(t))

    def place(self, t):
        """(x, y) in 0..1, with jumps and shakes"""
        x, y = self.X.at(t), self.Y.at(t)
        h = self.hops.at(t)
        if h:
            (n, height), a, left = h
            y -= height * abs(math.sin(math.pi * n * a / (a + left)))
        r = self.arcs.at(t)
        if r:
            p = r[1] / (r[1] + r[2])
            y -= r[0] * 4 * p * (1 - p)
        s = self.shakes.at(t)
        if s:
            x += .006 * s[0] * math.sin(t * 71)
            y += .003 * s[0] * math.sin(t * 57 + 1)
        f = self.floats.at(t)
        if f:
            y += f[0] * math.sin(t * 2.4 + self.seed)
        return x, y

    def root(self, t, cam, step):
        W, H = self.scene.film.W, self.scene.film.H
        k = self.S.at(t) * H / self.pup.rig.tall * self.POP.at(t)
        d = self.dir.at(t) if not self.frontal else 1
        r = random.Random(step * 7919 + self.seed)
        j = 1.0 if self.kind != "prop" else .55
        if self.held and self.held[2] <= t < self.held[3]:
            who, hand, _, _, dx, dy, rot = self.held
            fr = who.last_frames.get(who.pup.hands.get(hand, hand))
            if fr is None:
                return None
            u = who.S.at(t) * H / who.pup.rig.tall
            dd = who.dir.at(t) if not who.frontal else 1
            px, py = fr[0, 2] + dx * u * dd, fr[1, 2] + dy * u
            z = cam[0, 0]
            z = math.hypot(cam[0, 0], cam[1, 0])
            return mat(px, py, rot * dd + self.R.at(t), k * z * dd, k * z)
        x, y = self.place(t)
        return cam @ mat(x * W + r.uniform(-.7, .7) * j * H / 1920, y * H + r.uniform(-.7, .7) * j * H / 1920, self.R.at(t) + r.uniform(-.28, .28) * j,
                         k * d * self.KX.at(t), k * self.KY.at(t))


class Scene:
    def __init__(self, film, index, place, time, seconds, say, voice, enter, caption_y, title, **opt):
        self.film, self.index, self.place_name, self.time, self.opt = film, index, place, time, opt
        n = str(place).lower().replace(" ", "_")
        _pick(n, tuple(places.names()), "place")
        self.place_name = n
        for k in opt:
            _pick(k, places.OPTIONS, "option for a scene")
        self.say, self.voice_text = say or "", voice or say or ""
        words = len(self.voice_text.replace("*", "").split())
        self.seconds = float(seconds or max(1.8, .55 + words * .37 + .10 * sum(self.voice_text.count(c) for c in ",.?!।")))
        self.enter_how, self.caption_y, self.title_on = enter, caption_y, title
        self.actors, self.noises, self.bubbles, self.emotes, self.bits, self.written = [], [], [], [], [], []
        self.CX, self.CY, self.CZ, self.CR = Track(.5), Track(.5), None, Track(0)
        self.shakes = Spans()
        self.flashes = []
        dim = paper.LOOK["night"]
        self.lamps, self.eyes_, self.bolts, self.dark_k, self.dark_c, self.fog_k = [] if dim else None, [], [], .42, (120, 140, 215), .4 if dim else 0  # lamps None = full light
        self.phr = labels.phrases(self.say) if self.say else []
        self.cap_at = None
        self.music_level = 1.0  # 0 = no music in this scene, for example while a clip with its own sound plays
        self.wait, self.pause = 0.0, 0.0  # with a voice: seconds of quiet before the spoken line, and after it
        self.ground = (1330 if film.tall else 1560) / 1920
        self.lead = 0.0
        self.k = 1.0  # time stretch once a voice is known
        self.length = self.seconds
        self.voice_at = .12

    # ---- time

    def phrase_times(self):
        """[(start, end)] of every caption in planned time"""
        if self.cap_at and len(self.cap_at) == len(self.phr):
            return list(zip(self.cap_at, self.cap_at[1:] + [self.seconds]))
        n = [sum(len(w) + 1 for w, _ in p) + 3 for p in self.phr]
        a, b = min(.10, self.seconds * .05), self.seconds
        s = np.cumsum([0] + n) / max(1, sum(n))
        return [(a + (b - a - .15) * s[i], a + (b - a - .15) * s[i + 1]) for i in range(len(n))]

    def when(self, at):
        """Seconds from a number, '40%', or '@word' (when that word of the caption is spoken)."""
        if isinstance(at, (int, float)):
            return float(at)
        at = str(at).strip()
        if at.endswith("%"):
            return float(at[:-1]) / 100 * self.seconds
        if at.startswith("@"):
            plain = lambda w: "".join(ch for ch in w.lower() if ch.isalnum() or "\u0900" <= ch <= "\u097f")
            key = plain(at)
            for test in (lambda w: w == key, lambda w: w.startswith(key), lambda w: key in w):
                for p, (a, b) in zip(self.phr, self.phrase_times()):
                    tot = sum(len(w) + 1 for w, _ in p)
                    c = 0
                    for w, _ in p:
                        if key and test(plain(w)):
                            return a + (b - a) * c / tot
                        c += len(w) + 1
            raise ValueError(f"The word {at[1:]!r} is not in this scene's caption: {self.say!r}")
        return float(at)

    def captions_at(self, *times):
        """Start each caption at a time of your own, in seconds: one number per caption."""
        self.cap_at = [self.when(t) for t in times]
        if len(times) != len(self.phr):
            raise ValueError(f"This scene has {len(self.phr)} captions: {[' '.join(w for w, _ in p) for p in self.phr]}")
        return self

    # ---- filling the scene

    def add(self, name, x=.5, y=None, size=None, **kw):
        """Put a character or a thing on the stage. x, y = 0..1; feet stand on the ground if y is left out."""
        a = Actor(self, name, x, y, size, **kw)
        self.actors.append(a)
        return a

    def card(self, title=None, lines=(), button=None, icon=None, x=.5, y=.42, size=None, c="white", accent="teal", rot=0, width=560):
        """A paper card or phone screen: title, lines (start one with * for red), a button, a picture."""
        t, h = labels.card(1, self.index, title, lines, button, c, accent, width, icon)
        a = Actor(self, t, x, y, size or h / 1920 * 1.2, rot=rot, tall=h)
        self.actors.append(a)
        return a

    def photo(self, path, x=.5, y=.42, size=.4, rot=-2, border="white", crop=None, **kw):
        """A picture file as a printed photo. crop=(x0, y0, x1, y1) takes a part of it (0..1)."""
        return self.add(Photo(path, border, crop=crop), x, y, size, rot=rot, **kw)

    def clip(self, path, x=.5, y=.42, size=.5, start=0.0, volume=0.0, frame="phone", rot=0, **kw):
        """A video file that plays on a phone (frame="phone") or on a print (frame="print")."""
        c = Clip(path, start, self.seconds * 1.6 + 1, "black" if frame == "phone" else "white", frame, volume)
        return self.add(c, x, y, size, rot=rot, **kw)

    def ring(self, x, y, w=.2, h=.08, at=0, c="red", until=None):
        """A red marker ring round something."""
        W, H = self.film.W, self.film.H
        a, b = w * W / 2, h * H / 2
        from .faces import ring
        r = self.add(Cut().paper(ring(0, 0, a, b, max(9, H * .008)), c, cut=0), x, y, h, tall=2 * b, z=50)
        r.pop(at)
        if until is not None:
            r.hide(until)
        return r

    def chat(self, lines, at=.3, gap=1.3, x=.5, y=.41, size=.56, name="AI", c="black"):
        """A phone with a chat. lines = [("me", "text"), ("ai", "text"), ...]; each one pops up in turn."""
        if self.title_on is None:
            self.title_on = False
        rows_of = []
        for who, text in lines:
            rows, cur = [], ""
            for w in text.split():
                if cur and len(cur) + len(w) > 17:
                    rows.append(cur)
                    cur = ""
                cur = (cur + " " + w).strip()
            rows_of.append(rows + [cur])
        need = 190 + sum(62 * len(r) + 70 for r in rows_of) + 60
        tall = max(760, need)
        size = min(size * tall / 1080, .60)
        top = -tall / 2
        ph = Cut().paper(rrect(-300, top, 600, tall, 62), c).paper(rrect(-272, top + 30, 544, tall - 60, 40), "cream", lift=.3).paper(rrect(-272, top + 30, 544, 118, 40), "teal", lift=.4)
        ph.paper(circle(-206, top + 90, 36), "white", lift=.5).text(name[:2], -206, top + 90, 34, "teal").text(name, -146 + 15 * len(name), top + 90, 52, "white")
        p = Actor(self, ph, x, y, size, tall=tall)
        self.actors.append(p)
        u = size / tall
        ar = self.film.H / self.film.W
        yy = top + 186
        out = [p]
        for i, ((who, text), rows) in enumerate(zip(lines, rows_of)):
            me = who.lower() in ("me", "user", "you")
            w = max(150, max(len(r) for r in rows) * 25 + 64)
            h = 62 * len(rows) + 44
            b = Cut().paper(rrect(-w / 2, -h / 2, w, h, 34), "mint" if me else "white")
            for j, r in enumerate(rows):
                b.text(r, 0, -h / 2 + 53 + j * 62, 48, "ink")
            bx = (246 - w / 2) if me else (-246 + w / 2)
            a = Actor(self, b, x + bx * u * ar, y + (yy + h / 2) * u, h * u, tall=h, z=5 + i)
            t = self.when(at) + i * gap
            a.pop(t, sound="pop")
            self.actors.append(a)
            out.append(a)
            yy += h + 26
        return out

    def words(self, text, x=.5, y=.3, size=.085, c="red", at=0, until=None, style="letters", rot=0, sound="pop", colors=None):
        """Big cut-out words. style: letters (one by one), tape or strip."""
        t0 = self.when(at)
        self.written.append(dict(text=text, x=x, y=y, size=size, c=c, t0=t0, t1=self.when(until) if until is not None else 1e9, style=style, rot=rot, colors=colors))
        if sound:
            self.noises.append((t0, sound, .8, len(text)))
        return self

    def camera(self, zoom=None, x=None, y=None, at=0, by=1.2, rot=None, ease="slow"):
        """Look closer at a point: zoom 1.6 with x, y is a close-up."""
        at = self.when(at)
        if self.CZ is None:
            self.CZ = Track(1)
        for tr, v in ((self.CZ, zoom), (self.CX, x), (self.CY, y), (self.CR, rot)):
            if v is not None:
                if at <= 0 and by <= 0:
                    tr.v0 = float(v)
                else:
                    tr.to(at, max(by, .01), v, ease)
        return self

    def shake(self, at=0, by=.4, k=1.0, sound="thud"):
        at = self.when(at)
        self.shakes.add(at, at + by, k)
        if sound:
            self.noises.append((at, sound, 1.0, 1))
        return self

    def sfx(self, name, at=0, k=1.0):
        _pick(name, tuple(sound.SFX), "sound")
        self.noises.append((self.when(at), name, k, len(self.noises)))
        return self

    def weather(self, kind="rain", at=0, by=99):
        """rain, snow, leaves, hearts, money, confetti, dust, stars"""
        _pick(kind, tuple(BITS), "weather")
        at = self.when(at)
        self.bits.append((kind, at, at + by, None, None))
        if kind == "rain":
            for i in range(int(min(by, self.seconds) / 3.6) + 1):
                self.noises.append((at + i * 3.6, "rain", .8, i))
        return self

    def confetti(self, at=0, by=3, sound="tada"):
        self.weather("confetti", at, by)
        if sound:
            self.noises.append((self.when(at), sound, .8, 1))
        return self

    def burst(self, x, y, kind="stars", at=0, n=14, sound=None):
        """Little pieces fly out from a point: stars, drops, dust, hearts, money, confetti."""
        _pick(kind, tuple(BITS), "pieces")
        at = self.when(at)
        self.bits.append((kind, at, at + .9, (x, y), n))
        if sound:
            self.noises.append((at, sound, .9, n))
        return self

    def dark(self, k=.30, c=(120, 140, 215), fog=0):
        """Turn the light off: only a little of colour c is left."""
        self.lamps = self.lamps or []
        self.dark_k, self.dark_c, self.fog_k = k, c, fog
        return self

    def lamp(self, x=.5, y=.5, r=.35, c=(255, 178, 96), k=1.15, flicker=.10, at=0, until=99, on=None, dx=0, dy=0, tall=1.0):
        """A light: a bulb, a candle, the moon. on=actor carries it."""
        if self.lamps is None:
            self.dark()
        self.lamps.append(dict(x=x, y=y, r=r, c=c, k=k, flicker=flicker, at=self.when(at), until=self.when(until), on=on, dx=dx, dy=dy, tall=tall))
        return self

    def eyes(self, x, y, size=.012, gap=.10, at=0, until=99, c=(255, 28, 18)):
        """Two eyes that glow in the dark."""
        self.eyes_.append(dict(x=x, y=y, size=size, gap=gap, at=self.when(at), until=self.when(until), c=c))
        return self

    def glow(self, who, at=0, until=99, c=(255, 28, 18), size=1.0):
        """The eyes of an actor light up."""
        self.eyes_.append(dict(on=who, size=size, at=self.when(at), until=self.when(until), c=c))
        return self

    def bolt(self, at=0, by=.5):
        """Lightning."""
        self.bolts.append((self.when(at), by))
        self.sfx("thunder", at=at)
        return self

    def flash(self, at=0):
        self.flashes.append(self.when(at))
        return self


BITS = dict(
    confetti=(("red", "yellow", "teal", "purple", "leaf", "pink"), "chip", 60, .42), leaves=(("orange", "marigold", "brick", "leaf"), "leaf", 22, .16), snow=(("white",), "dot", 60, .13),
    rain=(("sky",), "line", 80, 1.5), hearts=(("red", "pink", "rose"), "heart", 18, -.16), money=(("mint",), "note", 26, .34), dust=(("sand", "dust"), "dot", 30, -.05),
    stars=(("yellow", "marigold", "white"), "star", 24, .2), drops=(("sky", "blue"), "drop", 24, .3),
)


def _bit_cut(shape, c):
    if shape == "chip":
        return Cut().paper(rect(-15, -9, 30, 18), c)
    if shape == "leaf":
        return Cut().paper(blob((-30, 0), (0, -14), (32, 0), (0, 14)), c)
    if shape == "line":
        return Cut().paper(P((-2.4, -30), (2.4, -30), (2.4, 30), (-2.4, 30)), c)
    if shape == "note":
        return Cut().paper(rect(-40, -19, 80, 38), c).paper(circle(0, 0, 11), tint(c, .4), lift=.3)
    if shape == "heart":
        return Cut().add(props.make("heart")[0], k=.42)
    if shape == "star":
        return Cut().paper(star(0, 0, 22, 5, .48), c)
    if shape == "drop":
        return Cut().paper(blob((0, -20), (12, -2), (12, 10), (0, 19), (-12, 10), (-12, -2)), c)
    return Cut().paper(circle(0, 0, 12), c)


class Film:
    """The whole video.

    title, kicker: the headline on tape at the top of the opening scenes.
    size: 9:16, 16:9, 1:1 or 4:5.  music: playful, happy, calm, sad, tense or none.
    """

    def __init__(self, title=None, kicker=None, look="papercut", size="9:16", music=None, title_scenes=1, handle=None, title_color="yellow", mark="red", captions=True, seed=7,
                 caps=True, caption_y=None, border=False):
        self.look = _pick(look, tuple(paper.LOOKS), "look")
        paper.set_look(self.look)
        music = music or paper.LOOK["music"]
        self.shape = _pick(size, tuple(SIZES), "size")
        self.W, self.H = SIZES[size]
        self.title, self.kicker, self.music, self.title_scenes, self.handle = title, kicker, music, title_scenes, handle
        self.title_color, self.mark, self.captions, self.seed, self.caps = title_color, mark, captions, seed, caps
        self.caption_y = caption_y
        self.border = border
        self.scenes = []
        self.voice = None
        self.music_volume = 1.0
        Film.last = self

    @property
    def tall(self):
        return self.H > self.W

    def scene(self, place="plain", time="day", say="", seconds=None, voice=None, enter=None, caption_y=None, title=None, look=None, **opt):
        """A new scene. say = the caption (put *stars* round words to make them red).
        voice = what is spoken, if that differs from the caption. enter = slide, rip, lift, drop or cut."""
        ways = ("cut", "fade", "slide", "rip", "lift", "drop")
        look = _pick(look, tuple(paper.LOOKS), "look") if look else self.look
        paper.set_look(look)
        i = len(self.scenes)
        enter = _pick(enter, ways, "way to enter") if enter else ("cut" if i == 0 or paper.LOOK["cuts"] else ("slide", "rip", "lift")[i % 3])
        if time not in places.TIMES:
            _pick(time, tuple(places.TIMES), "time")
        s = Scene(self, i, place, time, seconds, say, voice, enter, caption_y, title, **opt)
        s.look, s.seed = look, None
        self.scenes.append(s)
        return s

    # ---- timing with a voice

    def use_voice(self, path):
        """Fit every scene to a recording that has one spoken line per scene, with pauses between."""
        x = sound.load(path)
        spoken = [s for s in self.scenes if s.voice_text]
        w = [sound.say_length(s.voice_text) for s in spoken]
        spans = getattr(self, "line_times", None) or sound.find_lines(x, w)
        if len(spans) != len(spoken):
            raise SystemExit(f"film.line_times has {len(spans)} entries but the story has {len(spoken)} spoken lines.")
        usual = float(np.median([(b - a) / k for (a, b), k in zip(spans, w)]))
        self.voice_doubts = [(s, (b - a) / (usual * k)) for s, (a, b), k in zip(spoken, spans, w) if not .6 < (b - a) / (usual * k) < 1.65]
        self.voice_audio, self.voice_spans = x, {}
        e = sound.loudness(x)
        for i, (s, (a, b)) in enumerate(zip(spoken, spans)):
            pre = (.12 if i else .04) + s.wait
            gap = (spans[i + 1][0] - b) if i + 1 < len(spans) else .9
            post = min(.42, max(.16, gap * .6)) if i + 1 < len(spans) else .9
            post += s.pause
            s.length = (b - a) + pre + post
            s.voice_at, s.voice_span = pre, (max(0, a - .03), b + .06)
            s.k = s.length / s.seconds
            s.spoken = (pre, pre + b - a)
            s.loud = lambda t, a=a, pre=pre: float(e[min(len(e) - 1, max(0, int((a + t - pre) / .02)))])
        self.voice = path
        return spans

    def starts(self):
        t, out = 0, []
        for s in self.scenes:
            out.append(t)
            t += s.length
        return out, t

    # ---- drawing

    def painter(self, i, W=None, H=None):
        return Painter(self, self.scenes[i], W or self.W, H or self.H)

    def still(self, i, t, W=None, H=None):
        return self.painter(i, W, H).frame(t)

    def stills(self, path, per=3, height=430):
        """One picture with a few moments of every scene, to check before making the video."""
        h = height
        w = int(h * self.W / self.H / 2) * 2
        cells = []
        for i, s in enumerate(self.scenes):
            p = Painter(self, s, w * 2, h * 2)
            for q in np.linspace(.18, .9, per) if per > 1 else (.55,):
                f = cv2.resize(p.frame(q * s.length), (w, h), interpolation=cv2.INTER_AREA)
                lab = f"{i + 1}  {q * s.length:.1f}s"
                cv2.rectangle(f, (0, h - 20), (9 * len(lab) + 8, h), (20, 20, 20), -1)
                cv2.putText(f, lab, (5, h - 6), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
                cells.append(f)
        cols = min(len(cells), max(per, int(round(1700 / (w + 6))) // per * per))
        rows = -(-len(cells) // cols)
        sheet = np.full((rows * (h + 6), cols * (w + 6), 3), 34, np.uint8)
        for n, f in enumerate(cells):
            y, x = n // cols * (h + 6), n % cols * (w + 6)
            sheet[y:y + h, x:x + w] = f
        cv2.imwrite(path, sheet)
        return path

    def check(self):
        """Plain-words warnings about things that usually look wrong."""
        out = []
        st, total = self.starts()
        for s in self.scenes:
            n = s.index + 1
            for a in s.actors:
                late = [t for tr in (a.X, a.Y, a.S, a.R, a.POP) for t, *_ in tr.segs if t > s.seconds + .01]
                if late:
                    out.append(f"scene {n}: {a.name} is told to do something at {max(late):.1f}s but the scene is only {s.seconds:.1f}s long")
                seen = 0
                for q in [v / 40 for v in range(1, 40)]:
                    t = q * s.seconds
                    if not a.vis.at(t):
                        continue
                    x, y = a.place(t)
                    top = y - a.S.at(t) * (.5 if a.center else 1)
                    if -.05 < x < 1.05 and top < 1 and y > 0:
                        seen += 1
                    if a.pup.face and q == .5:
                        fy = y - a.S.at(t) * .72
                        cy = s.caption_y or self.caption_y or (.765 if self.tall else .88)
                        if s.phr and self.captions and abs(fy - cy) < .045:
                            out.append(f"scene {n}: the caption covers the face of {a.name}; move it up or make it bigger")
                        head = y - a.S.at(t) * (.98 if type(a.pup).__name__ in ("Person", "Bird") else .9)
                        titled = self.title and self.tall and (s.title_on if s.title_on is not None else s.index < self.title_scenes)
                        if titled and head < (.285 if self.kicker or len(self.title) > 16 else .215):
                            out.append(f"scene {n}: the title covers the head of {a.name}; use a smaller size, or title=False for this scene")
                        if fy < .02:
                            out.append(f"scene {n}: the head of {a.name} is cut off at the top; use a smaller size")
                if not seen and not a.held:
                    out.append(f"scene {n}: {a.name} is never inside the picture")
            for p, (a, b) in zip(s.phr, s.phrase_times()):
                c = sum(len(w) + 1 for w, _ in p)
                if c / max(.1, (b - a) * s.k) > 27:
                    out.append(f"scene {n}: the caption '{' '.join(w for w, _ in p)}' goes by too fast to read; give the scene more seconds")
        for q, r in getattr(self, "voice_doubts", []):
            out.append(f"scene {q.index + 1}: its spoken line is much {'shorter' if r < 1 else 'longer'} than its words; the recording may be cut in the wrong place there (see film.line_times)")
        if self.tall and total > 90:
            out.append(f"the film is {total:.0f}s long; Shorts and Reels usually work best under 60s")
        return out

    def sounds(self):
        """The finished sound track as a stereo array."""
        st, total = self.starts()
        n = int((total + .02) * sound.SR)
        fx, vo = np.zeros(n + sound.SR * 4), np.zeros(n + sound.SR * 4)
        for s, t0 in zip(self.scenes, st):
            ev = [(t * s.k, nm, k, sd) for t, nm, k, sd in s.noises]
            if s.index and s.enter_how != "cut" and not paper.FLAT:
                ev.append((0, {"slide": "slide", "rip": "rip", "lift": "slide", "drop": "thud"}[s.enter_how], 1, s.index))
            for t, nm, k, sd in ev:
                if t > s.length:
                    continue
                x = sound.sfx(nm, sd)
                i = max(0, int((t0 + t) * sound.SR))
                fx[i:i + len(x)] += k * x[:len(fx) - i]
            for a in s.actors:
                if a.is_clip and a.media.volume:
                    x = sound.load(a.media.path)[int(a.media.start * sound.SR):]
                    t = (a.vis.segs[0][0] if a.vis.segs else 0) * s.k
                    x = x[:max(0, int((s.length - t) * sound.SR))].copy()
                    r = min(len(x), int(.25 * sound.SR))
                    if r:
                        x[-r:] *= np.linspace(1, 0, r)
                        i = int((t0 + t) * sound.SR)
                        fx[i:i + len(x)] += a.media.volume * x[:len(fx) - i]
            if self.voice and getattr(s, "voice_span", None):
                a, b = s.voice_span
                x = self.voice_audio[int(a * sound.SR):int(b * sound.SR)].copy()
                r = min(len(x) // 2, int(.012 * sound.SR))
                x[:r] *= np.linspace(0, 1, r)
                x[-r:] *= np.linspace(1, 0, r)
                i = max(0, int((t0 + s.voice_at - .03) * sound.SR))
                vo[i:i + len(x)] += x
        fx, vo = fx[:n], vo[:n]
        mu = sound.music(self.music, n / sound.SR)[:n]
        mu = np.pad(mu, (0, n - len(mu)))
        if any(s.music_level != 1 for s in self.scenes):
            g = np.ones(n)
            for s, t0 in zip(self.scenes, st):
                for at, v in (s.music_level if isinstance(s.music_level, list) else [(0, s.music_level)]):  # one level, or [(seconds, level), ...]
                    g[int((t0 + at) * sound.SR):int((t0 + s.length) * sound.SR)] = v
            r = int(.3 * sound.SR)
            mu = mu * np.convolve(np.pad(g, r, "edge"), np.ones(r) / r, "same")[r:-r][:n]
        if self.voice:
            ref = np.percentile(np.abs(vo[np.abs(vo) > .01]), 90) if (np.abs(vo) > .01).any() else 1
            vo = vo / ref * .42
            e = np.convolve(np.abs(vo), np.ones(4410) / 4410, "same")
            duck = 1 - .55 * np.clip(e / .05, 0, 1)
            mix = vo + fx * .52 * (1 - .3 * np.clip(e / .05, 0, 1)) + mu * .30 * self.music_volume * duck
        else:
            mix = fx * .8 + mu * .42 * self.music_volume
        mix = np.tanh(mix * 1.05)
        return np.stack([mix, mix], 1)

    def render(self, out, jobs=None, quiet=False):
        """Draw every scene to its own file, join them and add the sound."""
        import wave
        tmp = tempfile.mkdtemp(prefix="papercut_")
        jobs = jobs or max(1, os.cpu_count() or 1)
        st, total = self.starts()
        edges = [round(t * FPS) for t in st] + [round(total * FPS)]
        todo = sorted(range(len(self.scenes)), key=lambda i: -(edges[i + 1] - edges[i]))
        _NOW["film"] = self  # the workers are copies of this process, so they already have the film
        _render_all([(i, edges[i + 1] - edges[i], tmp) for i in todo], jobs,
                    None if quiet else lambda i, sec: print(f"scene {i + 1}/{len(self.scenes)} done in {sec:.0f}s", flush=True))
        with open(f"{tmp}/list.txt", "w") as f:
            f.write("".join(f"file '{tmp}/s{i:03d}.mp4'\n" for i in range(len(self.scenes))))
        x = np.int16(np.clip(self.sounds(), -1, 1) * 32000)
        with wave.open(f"{tmp}/sound.wav", "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(sound.SR)
            w.writeframes(x.tobytes())
        part = out[:-4] + ".part.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-i", f"{tmp}/sound.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", "loudnorm=I=-15:TP=-1.5:LRA=9,aresample=44100", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", part], check=True)
        os.replace(part, out)
        shutil.rmtree(tmp, ignore_errors=True)
        return total


_NOW = {}


def _render_all(todo, jobs, tell=None):
    """Every scene in its own fresh process, so a long film doesn't fill the memory. A scene that gets killed is drawn again, alone."""
    import multiprocessing as mp
    import time
    from multiprocessing.connection import wait
    ctx = mp.get_context("fork")
    left, live, again, tried = list(todo), {}, [], set()
    while left or live or again:
        if not left and not live:
            left, again, jobs = again, [], 1
        while left and len(live) < jobs:
            a = left.pop(0)
            p = ctx.Process(target=_render_scene, args=(a,))
            p.start()
            live[p.sentinel] = p, a, time.time()
        for q in wait(list(live)):
            p, a, t0 = live.pop(q)
            p.join()
            if p.exitcode == 0:
                if tell:
                    tell(a[0], time.time() - t0)
            elif p.exitcode == 1 or a[0] in tried:  # 1 is a mistake in the story: Python has printed it
                for o, _, _ in live.values():
                    o.terminate()
                raise RuntimeError(f"Scene {a[0] + 1} could not be drawn (code {p.exitcode})")
            else:
                tried.add(a[0])
                again.append(a)


def _render_scene(a):
    i, n, tmp = a
    film = _NOW["film"]
    cv2.setNumThreads(1)
    p = film.painter(i)
    W, H = film.W, film.H
    part, done = f"{tmp}/s{i:03d}.part.mp4", f"{tmp}/s{i:03d}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF), "-g", "60", "-threads", "2",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-video_track_timescale", "15360", part], stdin=subprocess.PIPE)
    try:
        for buf in p.film_strip(n):
            ff.stdin.write(buf)
        ff.stdin.close()
    except BrokenPipeError:
        pass
    if ff.wait():
        raise SystemExit(9)  # ffmpeg was stopped: try this scene again
    os.replace(part, done)


CRF = 21


class Painter:
    """Draws the frames of one scene."""

    def __init__(self, film, s, W, H, alone=False):
        paper.set_look(s.look)
        self.f, self.s, self.W, self.H, self.U = film, s, W, H, H / 1920
        if not film.tall:
            self.U = H / 1920 * 1.45 if film.shape == "16:9" else H / 1920 * 1.25
        self.real = (film.W, film.H)
        self.bd = places.make(s.place_name, W, H, s.time, film.seed + s.index * 3 + 1 if s.seed is None else s.seed, **s.opt)  # the same s.seed gives the same place
        self.layers = self.bd.finish()
        self.first = s.index == 0 or s.enter_how == "cut"  # no pop-up scenery then
        z = 1.0
        if s.CZ:
            z = max([s.CZ.v0] + [v for _, _, v, _ in s.CZ.segs])
        self.zoom_max = min(z, 2.2)
        for i, a in enumerate(s.actors):
            if a.is_clip:
                a.media.need = s.length + .5
            big = max([a.S.v0] + [v for _, _, v, _ in a.S.segs])
            a.pup.rig.build(big * H / a.pup.rig.tall * max(1.0, min(self.zoom_max, 1.9)), a.seed)
            if a.shade_k < 1 and not getattr(a.pup.rig, "shaded", False):  # a dark shape, only the outline is left
                a.pup.rig.shaded = True
                for q in {id(v): v for v in a.pup.rig.sprites.values()}.values():
                    q.img[:, :, :3] = (q.img[:, :, :3] * a.shade_k).astype(np.uint8)
            a.last_frames = {}
        self.fix_holds()
        self.caps = []
        if film.captions and s.phr:
            for j, (p, (a, b)) in enumerate(zip(s.phr, self.caption_times())):
                self.caps.append((a, b, labels.caption(p, W, self.U, s.index * 31 + j, mark=film.mark, caps=film.caps)))
        self.head = None
        on = s.title_on if s.title_on is not None else s.index < film.title_scenes
        if film.title and on:
            self.head = []
            if film.kicker:
                self.head.append(labels.tape(film.kicker, W, self.U, 5, "black", "white", 52, zigzag=False))
            self.head.append(labels.tape(film.title, W, self.U, 6, film.title_color, "ink", 104))
        self.txt = [self.make_words(w, n) for n, w in enumerate(s.written)]
        self.bub = []
        for n, b in enumerate(s.bubbles):
            self.bub.append(self.make_bubble(b, n))
        self.emo = []
        for who, what, a, b in s.emotes:
            if what == "zzz":
                spr = [labels.letter("Z", int(k * self.U), "white", 3 + k, edge="navy") for k in (54, 72, 92)]
            else:
                c, tall, _ = props.make(what[0], **dict(what[1]))
                spr = c.build(.085 * H / tall * max(1, min(self.zoom_max, 1.6)), 5, 9)
            self.emo.append((who, what, a, b, spr))
        self.bits = []
        for n, (kind, a, b, at, cnt) in enumerate(s.bits):
            cs, shape, num, sp = BITS[kind]
            self.bits.append((kind, a, b, at, cnt or num, sp, [_bit_cut(shape, c).build(self.H / 1920 * 1.15, 3 + i) for i, c in enumerate(cs)], n))
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot((x - W / 2) / (W * .78), (y - H * .47) / (H * .72))
        v = 1 - .30 * np.clip(d - .55, 0, 1) ** 1.5
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        self.sheet_ = self.board_sheet(paper.LOOK["sheet"]) if paper.LOOK["sheet"] else None
        self.tint = np.array(places.TIMES[s.time][::-1])
        self.old = None
        if s.index and s.enter_how != "cut" and not alone:
            prev = film.scenes[s.index - 1]
            q = Painter(film, prev, W, H, alone=True)
            self.old = q.frame(prev.length - .02, final=True)
            paper.set_look(s.look)
            if paper.FLAT:
                self.dim = self.old
            else:
                self.sheet = self.make_sheet()

    def caption_times(self):
        s = self.s
        pt = s.phrase_times()
        if s.cap_at:
            return [(a * s.k, b * s.k if i + 1 < len(pt) else s.length) for i, (a, b) in enumerate(pt)]
        if getattr(s, "spoken", None):
            a, b = s.spoken
            n = [sum(len(w) + 1 for w, _ in p) + 3 for p in s.phr]
            c = np.cumsum([0] + n) / sum(n)
            return [(a - .04 + (b - a) * c[i], (a - .04 + (b - a) * c[i + 1]) if i + 1 < len(n) else s.length) for i in range(len(n))]
        return [(a, b if i + 1 < len(pt) else s.length) for i, (a, b) in enumerate(pt)]

    def fix_holds(self):
        """When a thing is let go, it starts from where the hand was."""
        for a in self.s.actors:
            if a.held and a.held[3] < 1e8 and not getattr(a, "_released", False):
                a._released = True
                who, hand, t0, t1, dx, dy, rot = a.held
                W, H = self.real
                k = who.S.at(t1) * H / who.pup.rig.tall
                d = who.dir.at(t1) if not who.frontal else 1
                x, y = who.place(t1)
                fr = who.pup.rig.frames(who.pup.pose(who.state(t1)), mat(x * W, y * H, who.R.at(t1), k * d, k))
                m = fr[who.pup.hands.get(hand, hand)]
                a.X.segs.insert(0, (t1 - 1e-3, 1e-3, (m[0, 2] + dx * k * d) / W, EASE["linear"]))
                a.Y.segs.insert(0, (t1 - 1e-3, 1e-3, (m[1, 2] + dy * k) / H, EASE["linear"]))
                a.X.segs.sort(key=lambda q: q[0])
                a.Y.segs.sort(key=lambda q: q[0])

    # ---- words

    def make_words(self, w, n):
        W, H = self.W, self.H
        if w["style"] == "letters":
            size = w["size"] * H * 1.25
            text = w["text"].upper() if not labels.has_hindi(w["text"]) else w["text"]
            rows = text.split("\n")
            if labels.has_hindi(text):
                rows = [[r] for r in rows]
            cs = w["colors"] or [w["c"]]
            while True:
                f = labels.font(labels.pick_font("title", text), size)
                if max(f.getlength("".join(r)) * 1.05 for r in rows) <= W * .92 or size < 20:
                    break
                size *= .94
            out, i = [], 0
            for j, r in enumerate(rows):
                adv = [labels.font(labels.pick_font("title", text), size).getlength(ch) * 1.05 for ch in r]
                x = -sum(adv) / 2
                for ch, a in zip(r, adv):
                    if ch != " ":
                        img, cx, _, _, pad = labels.letter(ch, size, cs[i % len(cs)], n * 97 + i)
                        rr = random.Random(n * 131 + i)
                        out.append((img, x + a / 2, (j - (len(rows) - 1) / 2) * size * .98 + rr.uniform(-.03, .03) * size, rr.uniform(-5, 5)))
                        i += 1
                    x += a
            return dict(w, kind="letters", parts=out)
        if w["style"] == "tape":
            img, cx, cy = labels.tape(w["text"], W, self.U, n + 11, w["c"], "white" if color(w["c"]).mean() < 120 else "ink", w["size"] * 1920 * .62)
        else:
            img, cx, cy = labels.caption(labels.split_marks(w["text"]), W, self.U, n + 11, size=w["size"] * 1920 * .6, mark=self.f.mark, caps=self.f.caps)
        return dict(w, kind="one", img=img, cx=cx, cy=cy)

    def make_bubble(self, b, n):
        who = b["who"]
        tm = (b["t0"] + b["t1"]) / 2
        x, y = who.X.at(tm), who.Y.at(tm)
        side = b["side"] or ("right" if x < .42 else "left" if x > .58 else "up")
        tail = {"right": (-.30, 1), "left": (.30, 1), "up": (0, 1), "down": (0, -1)}[side]
        size = (b["size"] or 1.0) * 58
        img, mid, tip, wh = labels.bubble(b["text"], self.U, n + 3, tail=tail, thought=b["thought"], size=size, mark=self.f.mark)
        return dict(b, img=img, mid=mid, tip=tip, wh=wh, side=side)

    # ---- the camera

    def cam(self, t, par=1.0):
        """Matrix for a sheet that moves `par` as much as the stage does."""
        s, W, H = self.s, self.W, self.H
        if s.CZ is None:
            p = min(1, max(0, t / s.length))
            z = 1.0 + .055 * (p if s.index % 2 == 0 else 1 - p)
            cx, cy, r = .5, .5, 0
        else:
            u = t / s.k
            z, cx, cy, r = s.CZ.at(u), s.CX.at(u), s.CY.at(u), s.CR.at(u)
            lim = max(0, .5 - .5 / z) + .06
            cx, cy = min(.5 + lim, max(.5 - lim, cx)), min(.5 + lim, max(.5 - lim, cy))
        k = 1 + (z - 1) * par
        sh = s.shakes.at(t / s.k)
        ox = oy = 0
        if sh:
            q = sh[0] * min(1, sh[2] / .2) * 11 * H / 1920
            ox, oy = q * math.sin(t * 83), q * math.sin(t * 67 + 1)
        if s.lamps is not None:  # somebody is holding this camera
            ox += (math.sin(t * .83 + s.index) * 5 + math.sin(t * 2.1) * 1.6) * H / 1920
            oy += (math.sin(t * .61 + 1) * 6 + math.sin(t * 1.7 + s.index) * 1.6) * H / 1920
        pan = .25 + .75 * par if par <= 1 else par  # far sheets slide less when the camera looks to the side
        return mat(W / 2 + ox * par, H / 2 + oy * par, r * par, k) @ mat(-W / 2 - (cx - .5) * W * pan, -H / 2 - (cy - .5) * H * pan)

    def rise(self, order, rise, t):
        """Scenery stands up at the start of a scene, like a pop-up book."""
        if self.first or rise <= 0:
            return 0
        p = min(1, max(0, (t - .04 - order * .04) / .40))
        return (1 - EASE["back"](p)) * self.H * .30 * min(1.3, rise)

    # ---- one frame

    def board_sheet(self, kind):
        """What a sheet of squared paper, ruled paper or a used blackboard adds to the background: (how much stays, what is added)."""
        W, H = self.W, self.H
        U = min(W, H) / 1080
        a, c = np.zeros((H, W), np.float32), np.zeros((H, W, 3), np.float32)
        if kind == "grid":
            for g, w, k in ((45, 1, .10), (225, 2, .20)):
                m = np.zeros((H, W), np.uint8)
                for x in np.arange(g * U / 2, W, g * U):
                    cv2.line(m, (int(x), 0), (int(x), H), 255, max(1, round(w * U)))
                for y in np.arange(g * U / 2, H, g * U):
                    cv2.line(m, (0, int(y)), (W, int(y)), 255, max(1, round(w * U)))
                a = np.maximum(a, m.astype(np.float32) / 255 * k)
            c[:] = 255
        elif kind == "ruled":
            c[:] = (222, 178, 130)
            m = np.zeros((H, W), np.uint8)
            for y in np.arange(150 * U, H, 66 * U):
                cv2.line(m, (0, int(y)), (W, int(y)), 255, max(1, round(2.4 * U)))
            a = m.astype(np.float32) / 255 * .55
            x = int(96 * U)
            a[:, x:x + max(2, round(3 * U))] = .7
            c[:, x:x + max(2, round(3 * U))] = (110, 110, 232)
        else:
            r = np.random.default_rng(5)
            n = np.zeros((H, W), np.float32)
            for g, k in ((7, 1.0), (19, .6)):
                n += k * cv2.resize(r.normal(0, 1, (g * 2, g)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
            st = cv2.GaussianBlur(cv2.resize(r.normal(0, 1, (H // 6, W // 60 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2)
            a = np.clip(.055 + .030 * n + .030 * st, 0, .2)
            c[:] = 235
        a = a[:, :, None]
        return np.repeat(((1 - a) * 255).astype(np.uint8), 3, 2), (c * a).astype(np.uint8)

    def bloom(self, f, k):
        """The glow of neon tubes."""
        W, H = self.W, self.H
        q = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        q = cv2.subtract(q, (34, 34, 34, 0))
        s_ = H / 1920
        a, b = cv2.GaussianBlur(q, (0, 0), max(.8, 2.4 * s_)), cv2.GaussianBlur(q, (0, 0), max(1.5, 11 * s_))
        g = cv2.addWeighted(a, 1.0 * k, b, 1.9 * k, 0)
        return cv2.add(f, cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR))

    def backdrop(self, f, t):
        for l in self.layers:
            blit(f, l.img, (self.cam(t, l.par) @ mat(l.x, l.y + self.rise(l.order, l.rise, t)))[:2])

    def frame(self, t, final=False):
        """The picture at t seconds into the scene."""
        s, W, H = self.s, self.W, self.H
        paper.set_look(s.look)
        f = np.zeros((H, W, 3), np.uint8)
        self.backdrop(f, t)
        if self.sheet_ is not None:  # squared or ruled paper, chalk dust
            cv2.multiply(f, self.sheet_[0], f, scale=1 / 255.0)
            cv2.add(f, self.sheet_[1], f)
        step = int(t * POSE_FPS + 1e-6)
        tp = step / POSE_FPS
        u = tp / s.k
        floor = next((l for l in self.layers if l.par == 1.0), None)
        cam = self.cam(t) @ mat(0, self.rise(floor.order, floor.rise, t) if floor else 0)  # actors rise with the ground
        voice = getattr(s, "loud", None)
        vfun = (lambda q: voice(q * s.k)) if voice else None
        order = sorted((a for a in s.actors if a.vis.at(u)), key=lambda a: a.z if a.z is not None else a.Y.at(u))
        hand = [a for a in order if a.held and a.held[2] <= u < a.held[3]]
        shadow = np.zeros((H // 4 + 1, W // 4 + 1), np.uint8)

        def put(a):
            r = a.root(u, cam, step)
            if r is None:
                return
            st = a.state(u, vfun)
            if a.is_clip:
                a.pup.rig.sprites["it", "0"].seek((u - (a.vis.segs[0][0] if a.vis.segs else 0)) * s.k)
            pcs, a.last_frames = a.pup.rig.pieces(a.pup.pose(st), r)
            if paper.LOOK["board"]:  # lines on a board throw no shadow
                draw_pieces(f, pcs)
                return
            shadow[:] = 0
            up = 1.9 if st.fly or a.arcs.at(u) or a.hops.at(u) else 1.0
            if a.kind == "prop" and a.center:
                up = 1.3
            q = H / 1920 * up
            draw_shadow(shadow, pcs, 13 * q, 21 * q)
            sm = cv2.GaussianBlur(shadow, (0, 0), max(.8, 3.6 * q))
            x, y, w, h = cv2.boundingRect(sm)
            if w and h:
                x0, y0, x1, y1 = x * 4, y * 4, min(W, (x + w) * 4), min(H, (y + h) * 4)
                if x1 > x0 and y1 > y0:
                    big = cv2.resize(sm[y:y + h, x:x + w], (w * 4, h * 4), interpolation=cv2.INTER_LINEAR)[:y1 - y0, :x1 - x0]
                    inv = cv2.cvtColor(255 - cv2.convertScaleAbs(big, alpha=.40), cv2.COLOR_GRAY2BGR)
                    roi = f[y0:y1, x0:x1]
                    cv2.multiply(roi, inv, roi, scale=1 / 255.0)
            draw_pieces(f, pcs)

        # Actor.root works in full-size pixels; scale it when drawing small stills
        self.scale_fix(s, W, H)
        for a in order:
            if a in hand:
                continue
            put(a)
            for h_ in hand:
                if h_.held[0] is a:
                    put(h_)
        for who, what, a, b, spr in self.emo:
            if a <= u < b and who.vis.at(u):
                self.draw_emote(f, who, what, u, a, b, spr, cam)
        for b in self.bits:
            self.draw_bits(f, b, t / s.k)
        r = random.Random(step)
        lum = 1 + r.uniform(-.008, .008)
        lut = np.clip(np.arange(256)[:, None] * (self.tint * lum)[None, :], 0, 255).astype(np.uint8).reshape(256, 1, 3)
        if abs(self.tint - 1).max() > .001 or not final:
            f = cv2.LUT(f, lut)
        cv2.multiply(f, self.vig, f, scale=1 / 255.0)
        if getattr(s, "lamps", None) is not None:
            f = self.relight(f, t, step)
        if paper.LOOK["bloom"]:
            f = self.bloom(f, paper.LOOK["bloom"])
        for ft in s.flashes:
            q = t / s.k - ft
            if 0 <= q < .22:
                cv2.addWeighted(f, q / .22, np.full_like(f, 246), 1 - q / .22, 0, f)
        for w in self.txt:
            self.draw_words(f, w, u)
        for b in self.bub:
            if b["t0"] <= u < b["t1"]:
                self.draw_bubble(f, b, u, cam)
        if self.old is not None and t < TRANS + .02:
            self.draw_old(f, t)
        self.draw_head(f, t)
        self.draw_caption(f, t)
        return f

    def relight(self, f, t, step):
        """Darkness with lamps in it, fog, and eyes that glow."""
        s, W, H = self.s, self.W, self.H
        u = t / s.k
        w, h = W // 4, H // 4
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rr = random.Random(step // 2)
        amb = np.array(s.dark_c[::-1], np.float32) / 255 * s.dark_k
        for at, by in s.bolts:  # lightning
            if at <= u < at + by:
                q = (u - at) / by
                amb = amb + np.array((1.0, .92, .85), np.float32) * (1 - q) * (.95 if int(q * 9) % 3 != 1 else .25)
        L = np.ones((h, w, 3), np.float32) * amb
        cam = self.cam(t)
        for l in s.lamps or [dict(x=.6, y=.28, r=.62, c=(190, 205, 255), k=.85, flicker=0, at=0, until=99, on=None, dx=0, dy=0, tall=1.0)]:
            if not (l["at"] <= u < l["until"]):
                continue
            x, y = l["x"], l["y"]
            if l["on"] is not None:
                x, y = l["on"].X.at(u) + l["dx"], l["on"].Y.at(u) + l["dy"]
            px, py, _ = cam @ np.array([x * W, y * H, 1.0])
            k = l["k"] * (1 - l["flicker"] * rr.random())
            d = np.hypot(xx * 4 - px, (yy * 4 - py) * l["tall"]) / (l["r"] * H * float(cam[0, 0]))
            L += (np.clip(1 - d, 0, 1) ** 1.6 * k)[:, :, None] * np.array(l["c"][::-1], np.float32) / 255
        for a in s.actors:  # a living face never drowns in the dark; ghosts and black shapes may
            if a.shade_k < 1 or a.look_args.get("skin") == "ash" or a.look_args.get("hair") in ("ghost", "ghoonghat") or a.name in ("ghost", "churail", "dulhan", "dadi"):
                continue
            if not a.vis.at(u) or "eye1" not in getattr(a, "last_frames", {}):
                continue
            m0, m1 = a.last_frames["eye0"], a.last_frames["eye1"]
            px, py, R = (m0[0, 2] + m1[0, 2]) / 2, (m0[1, 2] + m1[1, 2]) / 2, float(np.hypot(m0[0, 0], m0[1, 0])) * 150
            ix, iy = int(px / 4), int(py / 4)
            if not (0 <= ix < w and 0 <= iy < h):
                continue
            c = L[iy, ix]
            need = .50 - float(c.mean())
            if need > .02:
                d = np.hypot(xx * 4 - px, yy * 4 - py - R * .2) / (R * 2.3)
                L += (np.clip(1 - d, 0, 1) ** 1.1 * need)[:, :, None] * (.5 * c / (float(c.max()) + 1e-6) + .5)
        L = cv2.resize(cv2.GaussianBlur(np.clip(L, 0, 2.2), (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
        g = f.astype(np.float32) * L
        if s.fog_k:
            if not hasattr(self, "fogs"):
                q = np.random.default_rng(4).normal(0, 1, (24, 40)).astype(np.float32)
                q = cv2.resize(cv2.GaussianBlur(q, (0, 0), 1.6), (W * 2, H), interpolation=cv2.INTER_CUBIC)
                self.fogs = np.clip((q - q.min()) / (np.ptp(q) + 1e-6) * 1.5 - .45, 0, 1)
            o = int(t * W * .03) % W
            m = self.fogs[:, o:o + W] * np.clip((np.arange(H, dtype=np.float32)[:, None] / H - .45) / .4, 0, 1) * s.fog_k
            g = g * (1 - m[:, :, None]) + (np.array((120, 104, 92), np.float32) * L.clip(.25, 1.2)) * m[:, :, None]
        for e in s.eyes_:
            if not (e["at"] <= u < e["until"]):
                continue
            blink = 0.06 if (u - e["at"]) % 2.7 > 2.58 else 1
            who = e.get("on")
            if who is not None and (not who.vis.at(u) or "eye0" not in who.last_frames):
                continue
            for sx in (-1, 1):
                if who is not None:
                    m = who.last_frames["eye0" if sx < 0 else "eye1"]
                    px, py, R = m[0, 2], m[1, 2], float(np.hypot(m[0, 0], m[1, 0])) * 24 * e["size"]
                else:
                    px, py, _ = cam @ np.array([(e["x"] + sx * e["gap"] / 2) * W, e["y"] * H, 1.0])
                    R = e["size"] * H
                x0, y0, x1, y1 = max(0, int(px - R * 5)), max(0, int(py - R * 5)), min(W, int(px + R * 5)), min(H, int(py + R * 5))
                if x1 <= x0 or y1 <= y0:
                    continue
                yy2, xx2 = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                d = np.hypot(xx2 - px, (yy2 - py) * (1.6 / blink)) / R
                core, halo = np.clip((1.05 - d) * 6, 0, 1), np.exp(-(np.hypot(xx2 - px, yy2 - py) / R / 1.9) ** 2) * .55 * min(1, blink * 2)
                c = np.array(e["c"][::-1], np.float32)
                g[y0:y1, x0:x1] = g[y0:y1, x0:x1] * (1 - core[:, :, None]) + (c * .55 + 255 * .45 * np.array((.55, .75, 1.0))) * core[:, :, None] + c * halo[:, :, None]
        n = np.random.default_rng(step).normal(0, 2.0, (h * 2, w * 2)).astype(np.float32)
        g += cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[:, :, None]
        return np.clip(g, 0, 255).astype(np.uint8)

    def scale_fix(self, s, W, H):
        self.s.film_scale = (W, H)
        s.film.W, s.film.H = W, H

    def stick(self, f, img, x, y, k=1.0, rot=0, cx=None, cy=None):
        """Put a finished picture with its middle at (x, y)."""
        h, w = img.shape[:2]
        m = mat(x, y, rot, k) @ mat(-(w / 2 if cx is None else cx), -(h / 2 if cy is None else cy))
        blit(f, img, m[:2])

    def draw_head(self, f, t):
        if not self.head:
            return
        s = self.s
        last = s.index == self.f.title_scenes - 1 or s.index == len(self.f.scenes) - 1 or (s.title_on and True)
        off = 0
        if self.first:
            k = 1 + .10 * math.exp(-t * 9) * math.cos(t * 26)
        else:
            k = 1
        if last and s.index != len(self.f.scenes) - 1:
            p = min(1, max(0, (t - (s.length - .30)) / .28))
            off = -EASE["in"](p) * self.H * .3
        y = self.H * (.118 if self.f.tall else .10)
        x = self.W / 2
        main = self.head[-1]
        if len(self.head) > 1:
            kk = self.head[0]
            y0 = y - kk[2] * .10
            self.stick(f, main[0], x, y0 + kk[2] * .62 + main[2] * .80 + off, k, -1.5)
            self.stick(f, kk[0], x - self.W * .10, y0 + off, 1, 1.2)
        else:
            self.stick(f, main[0], x, y + main[2] * .5 + off, k, -1.5)

    def draw_caption(self, f, t):
        y = self.H * (self.s.caption_y or self.f.caption_y or (.765 if self.f.tall else .885))
        for j, (a, b, (img, cx, cy)) in enumerate(self.caps):
            if a <= t < b or (j == len(self.caps) - 1 and t >= a):
                p = min(1, (t - a) / .15)
                k = .72 + .28 * EASE["back"](p, 2.4) if p < 1 else 1.0
                r = random.Random(self.s.index * 17 + j)
                self.stick(f, img, self.W / 2, y, k, r.uniform(-1.5, 1.5))

    def draw_words(self, f, w, u):
        if not w["t0"] <= u < w["t1"]:
            return
        q = u - w["t0"]
        x, y = w["x"] * self.W, w["y"] * self.H
        if w["kind"] == "one":
            p = min(1, q / .18)
            self.stick(f, w["img"], x, y, .5 + .5 * EASE["back"](p, 2.6), w["rot"] or -1.5)
            return
        for i, (img, dx, dy, r) in enumerate(w["parts"]):
            p = min(1, (q - i * .045) / .16)
            if p <= 0:
                continue
            j = random.Random(int(u * 5) * 31 + i)
            self.stick(f, img, x + dx, y + dy, EASE["back"](p, 2.6), r + w["rot"] + j.uniform(-1.1, 1.1))

    def head_of(self, a):
        """Top of an actor's head, in frame pixels."""
        fr = a.last_frames
        m = fr.get("skull") if "skull" in fr else fr.get("it")
        if m is None:
            return None
        s = next((v for (n, _), v in a.pup.rig.sprites.items() if n in ("skull", "it")), None)
        if s is None:
            return m[0, 2], m[1, 2]
        h, w = s.img.shape[:2]
        c = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], float).T
        q = m @ np.array([[1 / s.scale, 0, -s.ox / s.scale], [0, 1 / s.scale, -s.oy / s.scale], [0, 0, 1]]) @ c
        return (q[0].min() + q[0].max()) / 2, q[1].min(), q[0].min(), q[0].max(), q[1].max()

    def draw_bubble(self, f, b, u, cam):
        h = self.head_of(b["who"])
        if not h:
            return
        hx, hy, hl, hr, hb = h
        w, hh = b["wh"]
        U = self.U
        sd = b["side"]
        tx = hx + (.18 if sd == "right" else -.18 if sd == "left" else 0) * (hr - hl)
        ty = hy + 4 * U
        x = tx + (b["mid"][0] - b["tip"][0])
        y = ty + (b["mid"][1] - b["tip"][1])
        m = 26 * U
        x = min(max(x, w / 2 + m), self.W - w / 2 - m)
        top = hh / 2 + self.H * (.03 if not self.head else (.245 if self.f.tall else .30))
        if y < top:
            y = top
        p = min(1, (u - b["t0"]) / .18)
        out = min(1, (b["t1"] - u) / .08)
        k = (.35 + .65 * EASE["back"](p, 2.2)) * out
        r = random.Random(int(u * 5) + len(b["text"]))
        self.stick(f, b["img"], x, y, k, r.uniform(-.7, .7), b["mid"][0], b["mid"][1])

    def draw_emote(self, f, who, what, u, a, b, spr, cam):
        h = self.head_of(who)
        if not h:
            return
        hx, hy, hl, hr, hb = h
        q = u - a
        if what == "zzz":
            for i, (img, *_r) in enumerate(spr):
                p = (q * .7 + i * .33) % 1
                self.stick(f, img, hr + (10 + 60 * p) * self.U, hy + (30 - 170 * p) * self.U, min(1, p * 4) * (1 - max(0, p - .8) * 5), 12 * math.sin(p * 6 + i))
            return
        p = EASE["back"](min(1, q / .2)) * min(1, (b - u) / .08)
        y = hy - .055 * self.H + 6 * self.U * math.sin(u * 6)
        m = mat(hx + (hr - hl) * .34, max(y, .06 * self.H), 6 * math.sin(u * 5), p) @ mat(-spr.ox, -spr.oy)
        if spr.edge is not None:
            blit(f, spr.edge, m[:2])
        blit(f, spr.img, m[:2])

    def draw_bits(self, f, b, u):
        kind, a, e, at, n, sp, sprites, seed = b
        if not a <= u < e:
            return
        W, H = self.W, self.H
        step = int(u * POSE_FPS) / POSE_FPS
        q = step - a if kind != "rain" else u - a
        for i in range(n):
            r = random.Random(seed * 1009 + i)
            s = sprites[i % len(sprites)]
            if at:
                an, v = r.uniform(0, 6.283), r.uniform(.25, .75)
                x = at[0] * W + math.cos(an) * v * q * W * .75
                y = at[1] * H + (math.sin(an) * v * q * .42 - .16 * q + .62 * q * q) * H
                k = r.uniform(.8, 1.4) * max(0, 1 - max(0, q - .55) / .35)
                rot = r.uniform(-500, 500) * q
            else:
                x = r.uniform(-.05, 1.05) * W
                v = sp * r.uniform(.7, 1.35)
                span = 1.25
                if kind in ("rain", "snow", "leaves", "dust", "stars", "money"):
                    y = ((r.uniform(0, span) + v * q) % span - .12) * H
                elif v > 0:
                    y = (-.10 - r.uniform(0, .55) + v * q * 1.6) * H
                else:
                    y = ((1.1 + r.uniform(0, span) + v * q) % span - .1) * H
                if kind != "rain":
                    x += math.sin(q * r.uniform(1.5, 3) + i) * .03 * W
                k = r.uniform(.75, 1.3)
                rot = (r.uniform(-260, 260) * q + r.uniform(0, 360)) if kind not in ("rain", "hearts", "money") else (8 if kind == "rain" else 16 * math.sin(q * 2 + i))
            if k <= .02 or y > H * 1.1:
                continue
            fl = 1 if kind in ("rain", "hearts", "drops", "snow", "stars", "dust") else .35 + .65 * abs(math.cos(q * r.uniform(3, 7) + i))
            m = mat(x, y, rot, k, k * fl) @ mat(-s.ox, -s.oy)
            blit(f, s.img, m[:2])

    # ---- changing scenes

    def make_sheet(self):
        """The last picture of the scene before, as a loose sheet of paper."""
        W, H, U = self.W, self.H, self.H / 1920
        rng = np.random.default_rng(self.s.index + 50)
        how = self.s.enter_how
        out = []

        def piece(poly):
            pad = int(40 * U) + 4
            q = poly + pad
            m = np.zeros((H + 2 * pad, W + 2 * pad), np.uint8)
            cv2.fillPoly(m, [np.int32(q * 16)], 255, cv2.LINE_AA, 4)
            g = cv2.copyMakeBorder(self.old, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
            white = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(17 * U) | 1),) * 2))
            inside = cv2.merge([white] * 3)
            paper = np.full_like(g, (232, 244, 250))
            rgb = cv2.add(cv2.multiply(g, inside, scale=1 / 255), cv2.multiply(paper, 255 - inside, scale=1 / 255))
            rgb = cv2.multiply(rgb, cv2.merge([m] * 3), scale=1 / 255)
            small = cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
            sh = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(.8, 6 * U)), (m.shape[1], m.shape[0]))
            sh = cv2.convertScaleAbs(cv2.multiply(sh, 255 - m, scale=1 / 255), alpha=.55)
            return np.dstack([rgb, cv2.add(m, sh)]), pad

        def tear(n, x0, x1, y0, y1, amp):
            t = np.linspace(0, 1, n)
            return np.stack([x0 + (x1 - x0) * t + rng.normal(0, amp, n), y0 + (y1 - y0) * t + rng.normal(0, amp * .4, n)], 1)

        b = 30 * U
        if how == "rip":
            t = tear(46, W * .56, W * .42, -b, H + b, 11 * U).astype(np.float32)
            out.append(piece(np.concatenate([P((-b, -b)), t, P((-b, H + b))]).astype(np.float32)))
            out.append(piece(np.concatenate([P((W + b, -b)), t, P((W + b, H + b))]).astype(np.float32)))
        else:
            t = tear(46, W - 14 * U, W - 14 * U, -b, H + b, 5 * U) if how == "slide" else tear(30, W + b, -b, H - 14 * U, H - 14 * U, 5 * U)
            if how == "slide":
                q = np.concatenate([P((-b, -b)), t, P((-b, H + b))])
            else:
                q = np.concatenate([P((-b, -b), (W + b, -b)), t])
            out.append(piece(q.astype(np.float32)))
        return out

    def draw_old(self, f, t):
        W, H = self.W, self.H
        how = self.s.enter_how
        p = min(1, max(0, t / TRANS))
        e = EASE["inout"](p) ** 1.25
        if paper.FLAT:  # the light goes out and comes back
            if p < .5:
                cv2.convertScaleAbs(self.dim, f, alpha=1 - p * 2)
            else:
                cv2.convertScaleAbs(f, f, alpha=p * 2 - 1)
            return
        if how == "rip":
            for (img, pad), k in zip(self.sheet, (-1, 1)):
                m = mat(W / 2 + k * e * W * .86, H / 2 + e * e * H * .10, k * e * 13) @ mat(-W / 2 - pad, -H / 2 - pad)
                blit(f, img, m[:2])
            return
        img, pad = self.sheet[0]
        if how == "slide":
            m = mat(W / 2 - e * W * 1.16, H / 2 + e * H * .02, -e * 5) @ mat(-W / 2 - pad, -H / 2 - pad)
        elif how == "lift":
            m = mat(W / 2 + e * W * .04, H / 2 - e * H * 1.10, e * 4) @ mat(-W / 2 - pad, -H / 2 - pad)
        else:
            m = mat(W / 2, H / 2 + e * H * 1.10, e * 6) @ mat(-W / 2 - pad, -H / 2 - pad)
        blit(f, img, m[:2])

    def film_strip(self, n):
        """n frames as bytes. Puppets move on twos, so most frames are drawn once and used twice."""
        s = self.s
        last, key = None, None
        for i in range(n):
            t = i / FPS
            quick = (self.old is not None and t < TRANS + .06) or bool(s.shakes.at(t / s.k)) or self.camera_fast(t)
            k = i if quick else i // 2
            if (quick, k) != key:
                last, key = self.frame(t if quick else (i // 2) * 2 / FPS).tobytes(), (quick, k)
            yield last

    def camera_fast(self, t):
        if self.s.CZ is None:
            return False
        a, b = self.cam(t), self.cam(t + 1 / FPS)
        return float(np.abs(a - b)[:2, 2].max()) > 5 * self.H / 1920


TRANS = .40
