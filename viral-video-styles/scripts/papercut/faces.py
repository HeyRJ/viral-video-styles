"""Heads and faces: people and animals. Every head is drawn around (0, 0), about 300 units wide."""
import math

import numpy as np

from . import paper
from .motion import Joint
from .paper import (Cut, P, blob, circle, curve, ellipse, mirror, rect, rrect, scallop, shift, star, strip, tint, turn)


ribbon = strip


def ring(x, y, rx, ry, w):
    a, b = ellipse(x, y, rx, ry), ellipse(x, y, rx - w, ry - w)
    return np.concatenate([a, a[:1], b[:1], b[::-1]]).astype(np.float32)


# ---------------------------------------------------------------- eyes and mouths, shared by everybody

MOUTHS = "smile laugh talk_a talk_o talk_e flat sad o grit smirk wavy small teeth scream".split()


def mouths(k=1.0, lip="#6E1F1E"):
    """All mouth shapes, about 100 units wide at k=1."""
    m = {}
    m["smile"] = Cut().paper(ribbon(curve((-50, -10), (-26, 14), (0, 20), (26, 14), (50, -10)), 11), lip, lift=.5)
    m["laugh"] = (Cut().paper(blob((-58, -22), (0, -30), (58, -22), (44, 26), (0, 46), (-44, 26)), lip, lift=.6)
                  .fill(blob((-34, 34), (0, 12), (34, 34), (0, 56)), "#E8707A")
                  .fill(P((-52, -26), (52, -26), (44, -8), (-44, -8)), "white"))
    m["talk_a"] = (Cut().paper(blob((-38, -14), (0, -22), (38, -14), (28, 22), (0, 32), (-28, 22)), lip, lift=.6)
                   .fill(blob((-20, 26), (0, 8), (20, 26), (0, 40)), "#E8707A"))
    m["talk_o"] = Cut().paper(ellipse(0, 3, 19, 23), lip, lift=.6)
    m["talk_e"] = (Cut().paper(blob((-44, -10), (0, -15), (44, -10), (34, 12), (0, 17), (-34, 12)), lip, lift=.6)
                   .fill(P((-38, -13), (38, -13), (34, -3), (-34, -3)), "white"))
    m["flat"] = Cut().paper(ribbon(P((-32, 2), (-10, 3), (10, 1), (32, 3)), 10), lip, lift=.5)
    m["small"] = Cut().paper(ribbon(curve((-20, -2), (0, 6), (20, -2)), 10), lip, lift=.5)
    m["sad"] = Cut().paper(ribbon(curve((-42, 20), (-22, 0), (0, -6), (22, 0), (42, 20)), 11), lip, lift=.5)
    m["o"] = Cut().paper(ellipse(0, 6, 27, 34), lip, lift=.6).fill(ellipse(0, 26, 17, 13), "#E8707A")
    m["grit"] = (Cut().paper(rrect(-48, -20, 96, 42, 15), lip, lift=.6).fill(rrect(-41, -13, 82, 28, 9), "white")
                 .ink(P((-41, 1), (41, 1)), lip, 4).ink(P((-20, -13), (-20, 15)), lip, 4).ink(P((0, -13), (0, 15)), lip, 4)
                 .ink(P((20, -13), (20, 15)), lip, 4))
    m["smirk"] = Cut().paper(ribbon(curve((-36, 10), (-8, 14), (22, 4), (42, -16)), 11), lip, lift=.5)
    m["wavy"] = Cut().paper(ribbon(curve((-44, 4), (-28, -8), (-12, 6), (4, -8), (20, 6), (34, -6), (46, 4)), 10), lip, lift=.5)
    up, low = (lambda x: -8 - 36 * (x / 90) ** 2), (lambda x: 50 - 94 * (x / 90) ** 2)  # far too wide, far too many teeth
    xs = np.linspace(-90, 90, 25)
    t = Cut().paper(P(*[(x, up(x)) for x in xs], *[(x, low(x)) for x in xs[::-1]]), "#1A0507", lift=.6)
    q = np.linspace(-76, 76, 11)
    for a, b in zip(q[:-1], q[1:]):
        ma, mb = (up(a) + low(a)) / 2, (up(b) + low(b)) / 2
        t.fill(P((a + 1.4, up(a) + 3), (b - 1.4, up(b) + 3), (b - 1.4, mb - 1.2), (a + 1.4, ma - 1.2)), "#E9DFC4")
        t.fill(P((a + 1.4, ma + 1.6), (b - 1.4, mb + 1.6), (b - 1.4, low(b) - 3), (a + 1.4, low(a) - 3)), "#DDD0B0")
    m["teeth"] = t
    m["scream"] = Cut().paper(ellipse(0, 36, 36, 70), "#12060A", lift=.6).fill(ellipse(0, 78, 22, 22), "#6B1620")
    if k != 1.0:
        m = {n: Cut().add(c, k=k) for n, c in m.items()}
    return m


def eye_set(r=(27, 31), lid="skin", ink="#241C1A"):
    """Eye whites and what replaces them for each mood."""
    a, b = r
    e = {}
    e["open"] = Cut().paper(ellipse(0, 0, a, b), "white", lift=.7)
    e["wide"] = Cut().paper(ellipse(0, -2, a * 1.16, b * 1.2), "white", lift=.7)
    e["half"] = (Cut().paper(ellipse(0, 0, a, b), "white", lift=.7))
    line = curve((-a, -3), (-a * .5, b * .30), (0, b * .42), (a * .5, b * .30), (a, -3))
    e["closed"] = Cut().paper(ribbon(line, 9), ink, lift=.4)
    e["happy"] = Cut().paper(ribbon(curve((-a, 9), (-a * .5, -b * .34), (0, -b * .5), (a * .5, -b * .34), (a, 9)), 10), ink, lift=.4)
    x = Cut().paper(ribbon(P((-a * .8, -a * .8), (a * .8, a * .8)), 11), ink, lift=.4)
    e["x"] = x.paper(ribbon(P((-a * .8, a * .8), (a * .8, -a * .8)), 11), ink, lift=.4)
    h = blob((0, b * .9), (-a * 1.1, -b * .05), (-a * .95, -b * .75), (-a * .4, -b * .85), (0, -b * .4), (a * .4, -b * .85),
             (a * .95, -b * .75), (a * 1.1, -b * .05))
    e["heart"] = Cut().paper(h, "red", lift=.7)
    e["star"] = Cut().paper(star(0, 0, a * 1.35, 5, .5), "marigold", lift=.7)
    e["hollow"] = (Cut().paper(ellipse(0, 0, a * 1.3, b * 1.42), "#0B0608", lift=.4)
                   .ink(curve((-2, b * 1.2), (-6, b * 2.1), (-1, b * 3.0)), "#1A0D10", 7, .8))
    e["money"] = Cut().paper(ellipse(0, 0, a * 1.1, b * 1.05), "marigold", lift=.7).text("₹", 0, 0, b * 1.5, "chocolate")
    return e


PUPIL_FOR = ("open", "wide", "half")

# mood: eyes, pupil size, mouth, brow height, brow tilt (inner end up is +), lid drop
MOODS = dict(
    neutral=("open", 1.0, "small", 0, 0, 0), happy=("open", 1.0, "smile", -8, 4, 0),
    laughing=("happy", 1.0, "laugh", -12, 4, 0), sad=("open", 1.0, "sad", 2, 20, .22),
    crying=("closed", 1.0, "wavy", 0, 24, 0), angry=("open", .85, "grit", 14, -22, .16),
    annoyed=("half", .9, "flat", 12, -10, .42), shocked=("wide", .62, "o", -26, 6, 0),
    scared=("wide", .5, "wavy", -14, 22, 0), thinking=("open", 1.0, "small", -8, 0, .1),
    sly=("half", 1.0, "smirk", 8, -12, .42), tired=("half", 1.0, "wavy", 6, 12, .5),
    sleeping=("closed", 1.0, "small", 6, 6, 0), love=("heart", 1.0, "smile", -10, 6, 0),
    excited=("star", 1.0, "laugh", -16, 6, 0), greedy=("money", 1.0, "laugh", -10, 4, 0),
    dizzy=("x", 1.0, "wavy", 0, 10, 0), proud=("closed", 1.0, "smile", -10, 2, 0),
    grin=("wide", .36, "teeth", -4, -16, 0), hollow=("hollow", 1.0, "scream", -26, 22, 0), stare=("wide", .34, "flat", -2, 0, 0),
)
MOOD_WORDS = dict(surprised="shocked", worried="sad", hopeful="happy", smug="sly", confused="thinking", exhausted="tired",
                  thirsty="tired", bored="annoyed", asleep="sleeping", dead="dizzy", rich="greedy", cry="crying", laugh="laughing",
                  smile="happy", fear="scared", serious="annoyed", evil="grin", creepy="grin", screaming="hollow", blank="stare", cool="sly", calm="neutral")


class Face:
    """Where the features sit on a head."""

    def __init__(self, eyes=((-52, -6), (52, -6)), eye=(27, 31), pupil=13, mouth=(0, 76), mouth_k=1.0, brow_y=-54, brow="black",
                 brow_len=44, lid="skin", lip="#6E1F1E", dot=False):
        self.eyes, self.eye, self.pupil, self.mouth, self.mouth_k, self.brow_y = eyes, eye, pupil, mouth, mouth_k, brow_y
        self.brow, self.brow_len, self.lid, self.lip, self.dot = brow, brow_len, lid, lip, dot  # dot = black button eyes

    def joints(self, z=10, parent="head"):
        out = []
        for i, (x, y) in enumerate(self.eyes):
            n = "eye%d" % i
            shapes = eye_set(self.eye)
            if self.dot:
                shapes.update(open=None, wide=None, half=None)
            out.append(Joint(n, None, parent, x, y, z, edge=False, variants=shapes))
            if self.dot:
                p = Cut().paper(ellipse(0, 0, self.pupil, self.pupil * 1.42), "#1D1716", lift=.3).fill(ellipse(-self.pupil * .28, -self.pupil * .62, self.pupil * .30, self.pupil * .36), "white")
                out.append(Joint("pupil%d" % i, p, n, 0, 0, z + .1, edge=False))
            else:
                out.append(Joint("pupil%d" % i, Cut().paper(circle(0, 0, self.pupil), "#1D1716", lift=.3)
                                 .fill(circle(-self.pupil * .32, -self.pupil * .36, self.pupil * .30), "white"), n, 0, 0, z + .1, edge=False))
            a, b = self.eye
            lid = Cut().paper(np.concatenate([ellipse(0, 0, a + 3, b + 3, 0, 180, 360), P((a + 3, 0), (-a - 3, 0))]), self.lid, lift=.3)
            out.append(Joint("lid%d" % i, lid, n, 0, 0, z + .2, edge=False, show=False))
            w = self.brow_len
            s = 1 if x >= 0 else -1
            if self.brow:
                out.append(Joint("brow%d" % i, Cut().paper(ribbon(curve((-w / 2, 5), (0, -5), (w / 2, 4)), 13, 10), self.brow, lift=.5),
                                 parent, x + s * 2, y + self.brow_y, z + .3, edge=False))
        out.append(Joint("mouth", None, parent, *self.mouth, z + .05, edge=False, variants=mouths(self.mouth_k, self.lip)))
        return out

    def pose(self, p, mood, look, talk, blink, turn_x=0.0):
        """Set eyes, brows and mouth. look = (-1..1, -1..1); talk = mouth shape or None."""
        eye, pk, mouth, by, bt, lid = MOODS[mood]
        lx, ly = look
        if mood == "thinking" and look == (0, 0):
            lx, ly = .7, -.8
        a, b = self.eye
        for i, (x, y) in enumerate(self.eyes):
            e = "closed" if (blink or (self.dot and lid > .45)) and eye in PUPIL_FOR else eye
            sx = turn_x * 16 * (1 if (x >= 0) == (turn_x > 0) else .75)
            p.set("eye%d" % i, var=e, dx=sx)
            if e in PUPIL_FOR:
                p.set("pupil%d" % i, dx=lx * (a - self.pupil) * .92, dy=ly * (b - self.pupil) * .9 + b * lid * .4, k=pk if not self.dot else .75 + .25 * pk)
                if lid > .05 and not self.dot:
                    p.set("lid%d" % i, var="", dy=-b + b * lid * 1.1, ky=1.0)
            else:
                p.hide.add("pupil%d" % i)
            if self.brow:
                s = 1 if x >= 0 else -1
                tilt = bt * (1 if s > 0 else -1) if len(self.eyes) > 1 else bt
                if mood == "thinking":
                    tilt, dy = (-10, -14) if s > 0 else (4, 6)
                else:
                    dy = by
                p.set("brow%d" % i, deg=tilt, dy=dy, dx=sx)
        p.set("mouth", var=talk or mouth, dx=turn_x * 15)


# ---------------------------------------------------------------- people

HAIR = ("ghost ghoonghat short side curly long bun bob spiky bald grey_sides cap turban topi helmet crown scarf "
        "wild pirate tophat chef graduate pilot soldier knight astronaut wizard cowboy beanie pharaoh hardhat").split()


def person_head(skin="skin", hair="short", hair_color="black", beard=None, moustache=False, glasses=False, bindi=False,
                hat_color="red", lipstick=False, earrings=False, old=False):
    """(front head Cut, back hair Cut or None, over-face Cut or None, Face)"""
    h, back, top = Cut(), None, Cut()
    dark = tint(skin, -.17)
    ball = paper.LOOK["ball"]
    if ball:
        head = ellipse(0, -8, 143, 143)
    else:
        head = blob((0, -152), (78, -140), (128, -84), (136, -6), (118, 70), (72, 128), (0, 150), (-72, 128), (-118, 70), (-136, -6),
                    (-128, -84), (-78, -140))
        for s in (-1, 1):
            h.paper(ellipse(s * 137, 8, 24, 34), skin).ink(curve((s * 132, -8), (s * 146, 4), (s * 136, 22)), dark, 5)
    if beard:
        bc = hair_color if beard is True else beard
        h.paper(blob((-138, -10), (-132, 92), (-86, 158), (-30, 186), (30, 186), (86, 158), (132, 92), (138, -10), (112, 10), (100, 60),
                     (0, 92), (-100, 60), (-112, 10)), bc)
    h.paper(head, skin)
    if beard:
        bc = hair_color if beard is True else beard
        h.paper(blob((-136, -4), (-126, 86), (-84, 146), (0, 178), (84, 146), (126, 86), (136, -4), (112, 30), (80, 40), (44, 38),
                     (0, 34), (-44, 38), (-80, 40), (-112, 30)) if ball else
                blob((-132, -12), (-126, 86), (-84, 146), (0, 182), (84, 146), (126, 86), (132, -12), (108, 22), (84, 44), (44, 50),
                     (0, 46), (-44, 50), (-84, 44), (-108, 22)), bc, lift=.7)
    for s in (-1, 1):
        if ball:
            h.fill(ellipse(s * 88, 34, 24, 15), "#F08A7A", .30)
        else:
            h.fill(ellipse(s * 84, 44, 27, 20), "#E4664F", .22)
    if old:
        for y in (-88, -72):
            h.ink(curve((-46, y), (0, y - 7), (46, y)), dark, 4, .8)
        for s in (-1, 1):
            h.ink(curve((s * 92, 2), (s * 104, 10), (s * 100, 24)), dark, 4, .8)
    hc = hair_color
    fringe = blob((-142, -4), (-146, -96), (-92, -166), (0, -186), (92, -166), (146, -96), (142, -4), (122, -62), (74, -92), (18, -84),
                  (-28, -106), (-78, -84), (-118, -56))
    side = blob((-143, 2), (-148, -92), (-96, -164), (-6, -188), (92, -168), (148, -96), (143, 2), (124, -54), (106, -86), (20, -72),
                (-56, -106), (-86, -96), (-120, -52))
    if hair == "ghost":  # long wet hair that hides the face
        back = Cut().paper(blob((0, -200), (126, -158), (176, -20), (186, 190), (168, 400), (96, 470), (0, 452), (-96, 470), (-168, 400),
                                (-186, 190), (-176, -20), (-126, -158)), hc)
        top.paper(blob((-150, 20), (-146, -96), (-92, -170), (10, -192), (6, -120), (-6, -30), (-22, 60), (-14, 170), (-44, 300), (-58, 392),
                       (-84, 300), (-96, 408), (-126, 290), (-150, 380), (-166, 180)), hc)
        top.paper(blob((150, 20), (146, -96), (92, -170), (4, -192), (24, -120), (70, -40), (96, 60), (88, 190), (104, 310), (120, 398), (138, 280),
                       (156, 360), (168, 170)), hc)
        for x0, x1 in ((-120, -104), (-84, -66), (-50, -34), (112, 128)):
            top.ink(curve((x0 * .8, -120), (x0, 40), (x1, 250)), tint(hc, .16), 5, .7)
    elif hair == "ghoonghat":  # the end of a saree over the head
        back = Cut().paper(blob((0, -214), (140, -168), (190, -20), (206, 190), (190, 330), (100, 360), (-100, 360), (-190, 330), (-206, 190),
                                (-190, -20), (-140, -168)), hat_color)
        for s_ in (-1, 1):
            h.paper(blob((0, -178), (s_ * 88, -160), (s_ * 146, -88), (s_ * 146, 16), (s_ * 122, -30), (s_ * 84, -84), (0, -122)), hc)
        top.paper(blob((-186, 210), (-196, 0), (-150, -160), (0, -222), (150, -160), (196, 0), (186, 210), (140, 120), (136, -20), (96, -104),
                       (0, -140), (-96, -104), (-136, -20), (-140, 120)), hat_color)
        top.ink(curve((-140, 116), (-136, -20), (-96, -104), (0, -140), (96, -104), (136, -20), (140, 116)), "tomato", 12)
    elif hair == "short":
        h.paper(fringe, hc)
    elif hair == "side":
        h.paper(side, hc)
    elif hair == "spiky":
        pts = [(-142, -10)]
        for i, x in enumerate(np.linspace(-150, 150, 8)):
            pts += [(x, -120 - 88 * (1 - (x / 170) ** 2)), (x + 22, -92 - 60 * (1 - (x / 170) ** 2))]
        pts += [(142, -10), (118, -62), (62, -92), (0, -80), (-62, -96), (-118, -60)]
        h.paper(P(*pts), hc)
    elif hair == "curly":
        h.paper(np.concatenate([scallop(0, -92, 160, 106, 13, .10)]), hc)
        h.paper(blob((-112, -44), (-70, -78), (0, -66), (70, -78), (112, -44), (104, 40), (0, 60), (-104, 40)), skin, lift=.5)
        for s in (-1, 1):
            h.fill(ellipse(s * 88, 34, 24, 15), "#F08A7A", .30)
    elif hair in ("long", "bun", "bob", "scarf"):
        if hair == "long":
            back = Cut().paper(blob((0, -190), (118, -150), (166, -20), (170, 160), (146, 282), (70, 262), (0, 276), (-70, 262), (-146, 282),
                                    (-170, 160), (-166, -20), (-118, -150)), hc)
        elif hair == "bob":
            back = Cut().paper(blob((0, -190), (120, -150), (168, -20), (162, 110), (110, 134), (0, 120), (-110, 134), (-162, 110),
                                    (-168, -20), (-120, -150)), hc)
        elif hair == "bun":
            back = Cut().paper(circle(0, -204, 60), hc).paper(ellipse(0, -160, 46, 13), "red", lift=.6)
        else:
            back = Cut().paper(blob((0, -204), (134, -160), (178, -20), (166, 150), (120, 236), (0, 210), (-120, 236), (-166, 150),
                                    (-178, -20), (-134, -160)), hat_color, "dots", on=tint(hat_color, .5))
        for s in (-1, 1):
            h.paper(blob((0, -178), (s * 88, -160), (s * 146, -88), (s * 146, 16), (s * 122, -30), (s * 84, -84), (0, -122)), hc)
        h.ink(P((0, -176), (0, -124)), tint(hc, .25), 5)
        if hair == "scarf":
            h.paper(blob((-150, 40), (-156, -90), (-98, -176), (0, -200), (98, -176), (156, -90), (150, 40), (134, -60), (84, -134),
                         (0, -156), (-84, -134), (-134, -60)), hat_color, "dots", on=tint(hat_color, .5))
    elif hair == "grey_sides":
        for s in (-1, 1):
            h.paper(blob((s * 112, -96), (s * 150, -70), (s * 158, -8), (s * 140, 44), (s * 122, 10), (s * 118, -46)), "ash")
    elif hair == "cap":
        h.paper(blob((-134, -44), (-144, -20), (-150, -60), (-120, -40)), hc)
        h.paper(blob((-146, -74), (-118, -160), (0, -192), (118, -160), (146, -74), (0, -98)), hat_color)
        h.paper(blob((-128, -86), (0, -112), (128, -86), (164, -52), (0, -76), (-164, -52)), tint(hat_color, -.22))
        h.paper(circle(0, -190, 14), tint(hat_color, -.22), lift=.6)
    elif hair == "helmet":
        h.paper(blob((-162, 26), (-168, -80), (-108, -180), (0, -210), (108, -180), (168, -80), (162, 26), (132, 26), (122, -62), (0, -84),
                     (-122, -62), (-132, 26)), hat_color)
        h.paper(blob((-34, -206), (34, -206), (28, -84), (-28, -84)), "white", lift=.4)
    elif hair == "topi":
        h.paper(blob((-140, -30), (-146, -84), (-120, -120), (0, -112), (120, -120), (146, -84), (140, -30), (118, -76), (-118, -76)), hc)
        h.paper(blob((-132, -92), (-96, -176), (0, -196), (96, -176), (132, -92), (0, -116)), hat_color)
    elif hair == "turban":
        for i, (dy, k) in enumerate(((0, 1), (-28, .93), (-58, .80))):
            c = tint(hat_color, (0, -.12, .10)[i])
            h.paper(blob((-150 * k, -70 + dy), (-162 * k, -110 + dy), (-90 * k, -160 + dy), (30 * k, -168 + dy), (140 * k, -140 + dy),
                         (160 * k, -96 + dy), (146 * k, -66 + dy), (60 * k, -94 + dy), (-60 * k, -90 + dy)), c)
        h.paper(blob((-20, -96), (18, -130), (56, -100), (18, -66)), "gold", lift=.7).paper(circle(18, -98, 10), "red", lift=.4)
    elif hair == "crown":
        h.paper(fringe, hc)
        pts = [(-118, -112), (-132, -212), (-78, -162), (-48, -236), (0, -172), (48, -236), (78, -162), (132, -212), (118, -112), (0, -132)]
        h.paper(P(*pts), "gold")
        for x, y, c in ((-60, -138, "red"), (0, -148, "teal"), (60, -138, "red")):
            h.paper(circle(x, y, 11), c, lift=.4)
    elif hair == "wild":
        pts = []
        for i in range(23):
            a = math.radians(196 + 148 * i / 22)
            r_ = 206 if i % 2 else 158
            pts.append((r_ * math.cos(a), -8 + r_ * math.sin(a)))
        h.paper(P(*pts, (128, -54), (70, -88), (0, -78), (-70, -88), (-128, -54)), hc)
    elif hair == "pirate":
        for s in (-1, 1):
            h.paper(blob((s * 118, -84), (s * 152, -40), (s * 156, 44), (s * 132, 66), (s * 126, -10)), hc)
        h.paper(blob((-204, -92), (-150, -132), (-92, -214), (0, -232), (92, -214), (150, -132), (204, -92), (120, -70), (0, -92), (-120, -70)), hat_color)
        h.ink(curve((-196, -92), (-120, -78), (0, -98), (120, -78), (196, -92)), "gold", 11)
        h.paper(circle(0, -158, 25), "white", lift=.3).paper(circle(-9, -160, 6), "ink", lift=0, cut=0).paper(circle(9, -160, 6), "ink", lift=0, cut=0).ink(P((-8, -143), (8, -143)), "ink", 5)
    elif hair == "tophat":
        h.paper(blob((-134, -40), (-144, -20), (-150, -66), (-120, -50)), hc).paper(blob((134, -40), (144, -20), (150, -66), (120, -50)), hc)
        h.paper(P((-92, -104), (-104, -268), (104, -268), (92, -104)), hat_color).paper(P((-94, -108), (-97, -146), (97, -146), (94, -108)), "red", lift=.3)
        h.paper(ellipse(0, -102, 158, 24), hat_color)
    elif hair == "chef":
        h.paper(blob((-108, -96), (-126, -168), (-166, -214), (-112, -266), (-52, -262), (0, -290), (54, -262), (114, -266), (166, -214), (126, -168), (108, -96)), "white")
        h.paper(rrect(-116, -138, 232, 54, 12), "white", lift=.4)
    elif hair == "graduate":
        h.paper(fringe, hc)
        h.paper(P((-104, -92), (-96, -150), (96, -150), (104, -92), (0, -110)), hat_color).paper(P((0, -224), (186, -164), (0, -108), (-186, -164)), hat_color)
        h.ink(curve((0, -166), (90, -150), (140, -128), (144, -60)), "gold", 9).paper(rrect(134, -66, 22, 42, 6), "gold", lift=.4)
    elif hair == "pilot":
        h.paper(blob((-134, -44), (-144, -16), (-150, -60), (-120, -40)), hc).paper(blob((134, -44), (144, -16), (150, -60), (120, -40)), hc)
        h.paper(blob((-122, -108), (-172, -164), (-90, -212), (0, -222), (90, -212), (172, -164), (122, -108)), "white")
        h.paper(P((-126, -124), (126, -124), (122, -82), (-122, -82)), hat_color, lift=.4).paper(blob((-112, -84), (112, -84), (134, -54), (0, -44), (-134, -54)), "ink", lift=.5)
        h.paper(star(0, -148, 26), "gold", lift=.4)
    elif hair == "soldier":
        h.paper(blob((-160, -44), (-158, -110), (-100, -192), (0, -214), (100, -192), (158, -110), (160, -44), (0, -70)), hat_color)
        h.ink(curve((-150, -62), (0, -88), (150, -62)), tint(hat_color, -.3), 8)
    elif hair == "knight":
        h.paper(blob((0, -190), (30, -262), (92, -292), (128, -250), (84, -210), (30, -176)), "red")
        h.paper(blob((-156, 60), (-162, -90), (-104, -186), (0, -210), (104, -186), (162, -90), (156, 60), (118, 70), (112, -48), (0, -66), (-112, -48), (-118, 70)), hat_color)
        h.ink(P((0, -204), (0, -72)), tint(hat_color, -.35), 8)
        for s in (-1, 1):
            h.paper(circle(s * 138, -44, 13), "gold", lift=.4)
    elif hair == "astronaut":
        h.paper(fringe, hc)
        top.fill(circle(0, -10, 186), "#BFE6FF", .20)
        top.fill(turn(ellipse(-104, -86, 18, 52), 38, -104, -86), "white", .75)
        top.paper(ring(0, -10, 196, 196, 26), "white", lift=.5)
        for s in (-1, 1):
            top.paper(rrect(s * 196 - 20, -46, 40, 76, 14), "tomato", lift=.4)
    elif hair == "wizard":
        h.paper(P((-122, -96), (-30, -330), (22, -292), (122, -96)), hat_color).paper(ellipse(0, -98, 176, 28), hat_color)
        for x, y, r_ in ((-34, -160, 17), (30, -206, 13), (52, -138, 12)):
            h.paper(star(x, y, r_), "yellow", lift=.3)
    elif hair == "cowboy":
        h.paper(blob((-86, -104), (-104, -196), (-44, -232), (0, -206), (44, -232), (104, -196), (86, -104)), hat_color)
        h.paper(blob((-214, -128), (-130, -98), (0, -88), (130, -98), (214, -128), (150, -66), (0, -58), (-150, -66)), hat_color).ink(P((-88, -116), (88, -116)), "red", 14)
    elif hair == "hardhat":
        h.paper(blob((-140, -74), (-128, -150), (-70, -204), (0, -216), (70, -204), (128, -150), (140, -74)), hat_color)
        h.paper(blob((-22, -88), (-26, -206), (0, -226), (26, -206), (22, -88)), tint(hat_color, .28), lift=.5)
        h.paper(blob((-150, -92), (150, -92), (182, -66), (120, -56), (0, -66), (-120, -56), (-182, -66)), tint(hat_color, -.10), lift=.6)
    elif hair == "beanie":
        h.paper(blob((-138, -62), (-134, -128), (-74, -186), (0, -200), (74, -186), (134, -128), (138, -62)), hat_color).paper(rrect(-146, -96, 292, 46, 20), tint(hat_color, .18), lift=.4)
    elif hair == "pharaoh":
        for s in (-1, 1):
            h.paper(blob((s * 96, -150), (s * 158, -84), (s * 196, 90), (s * 170, 176), (s * 112, 176), (s * 128, 20), (s * 112, -80)), "gold", "stripes:34", on="#1F5FA8")
        h.paper(blob((-128, -70), (-120, -146), (0, -196), (120, -146), (128, -70), (0, -104)), "gold", "stripes:34", on="#1F5FA8")
        h.paper(blob((-14, -122), (-20, -176), (0, -206), (20, -176), (14, -122)), "teal", lift=.5)
    elif hair != "bald":
        raise ValueError(f"I don't know the hair {hair!r}. Use one of: {', '.join(HAIR)}")
    if bindi:
        h.paper(circle(0, -52, 9), "red", lift=.3)
    if earrings:
        for s in (-1, 1):
            h.paper(circle(s * 140, 50, 11), "gold", lift=.5)
    if not ball:
        h.paper(blob((-14, 26), (0, 8), (16, 26), (12, 40), (-10, 40)), tint(skin, -.10), lift=.6)  # the nose
    if moustache:
        top.paper(blob((0, 44), (-34, 38), (-70, 52), (-96, 40), (-78, 70), (-36, 70), (0, 58), (36, 70), (78, 70), (96, 40), (70, 52), (34, 38)),
                  hc if hair not in ("turban", "crown", "cap", "helmet") else (hc or "black"), lift=.7)
    if glasses:
        for s in (-1, 1):
            top.paper(ring(s * 53, -6, 47, 45, 9), "black", cut=0, lift=.6)
        top.paper(ribbon(curve((-9, -12), (0, -17), (9, -12)), 8), "black", cut=0, lift=.4)
    kw = dict(mouth=(0, 74 if moustache else 58), dot=True, eyes=((-46, -8), (46, -8)), eye=(26, 30), pupil=13, mouth_k=.78, brow_y=-46, brow_len=42
              ) if ball else dict(mouth=(0, 88 if moustache else 80))
    f = Face(lid=skin, brow="ash" if old or hair_color in ("ash", "white") else ("black" if hair_color == "black" else tint(hair_color, -.2)),
             lip="#A3262A" if lipstick else "#6E1F1E", **kw)
    return h, back, (top if top.ops else None), f


# ---------------------------------------------------------------- animals, seen from the front

def _ears(h, pts, c, inner=None, k=.6):
    for s in (-1, 1):
        q = np.array(pts, np.float32) * (s, 1)
        h.paper(blob(*q) if len(pts) > 4 else P(*q), c)
        if inner:
            m = q.mean(0)
            h.paper((blob(*((q - m) * k + m)) if len(pts) > 4 else P(*((q - m) * k + m))), inner, lift=.4)


def animal_head(kind, main=None, light=None):
    h = Cut()
    f = None
    if kind in ("fox", "wolf", "jackal"):
        a, b = {"fox": ("orange", "white"), "wolf": ("grey", "ash"), "jackal": ("mud", "cream")}[kind]
        a, b = main or a, light or b
        _ears(h, [(58, -96), (146, -206), (142, -46)], a, "chocolate", .52)
        h.paper(blob((0, -112), (74, -104), (138, -36), (168, 40), (110, 72), (48, 126), (0, 150), (-48, 126), (-110, 72), (-168, 40), (-138, -36),
                     (-74, -104)), a)
        for s in (-1, 1):
            h.paper(blob((s * 14, 128), (s * 30, 62), (s * 84, 18), (s * 158, 40), (s * 108, 74), (s * 50, 122)), b, lift=.6)
        h.paper(blob((-26, 96), (0, 88), (26, 96), (12, 122), (-12, 122)), "black")
        f = Face(((-56, -8), (56, -8)), (25, 28), 12, (0, 142), .62, -46, tint(a, -.4), 38, a)
    elif kind in ("lion", "lioness"):
        a, b = main or "dust", light or "brown"
        if kind == "lion":
            h.paper(scallop(0, 0, 214, 214, 15, .07), b).paper(scallop(0, 4, 178, 178, 13, .06, .3), tint(b, .16))
        _ears(h, [(84, -118), (116, -156), (150, -128), (132, -82), (100, -84)], a, "peach", .55)
        h.paper(blob((0, -140), (84, -124), (138, -52), (134, 40), (84, 116), (0, 140), (-84, 116), (-134, 40), (-138, -52), (-84, -124)), a)
        for s in (-1, 1):
            h.paper(ellipse(s * 34, 66, 46, 38), "cream", lift=.6)
            for i in range(3):
                h.fill(circle(s * (26 + i * 13), 58 + (i % 2) * 13, 3.4), "chocolate", .7)
        h.paper(blob((-34, 14), (0, 8), (34, 14), (12, 46), (-12, 46)), "chocolate")
        f = Face(((-54, -26), (54, -26)), (26, 30), 12, (0, 98), .72, -48, b, 42, a)
    elif kind == "tiger":
        a = main or "orange"
        _ears(h, [(78, -112), (112, -158), (150, -128), (134, -76), (100, -78)], a, "white", .5)
        h.paper(blob((0, -140), (88, -124), (146, -46), (144, 46), (88, 118), (0, 140), (-88, 118), (-144, 46), (-146, -46), (-88, -124)), a)
        for s in (-1, 1):
            for y, w in ((-20, 46), (14, 54), (46, 44)):
                h.fill(P((s * 150, y - 9), (s * (150 - w), y + 6), (s * 150, y + 11)), "black")
            h.fill(P((s * 14, -142), (s * 26, -142), (s * 14, -92)), "black").fill(P((s * 44, -138), (s * 58, -132), (s * 40, -96)), "black")
            h.paper(ellipse(s * 38, 70, 50, 40), "white", lift=.6)
        h.fill(P((-5, -145), (5, -145), (0, -86)), "black")
        h.paper(blob((-30, 22), (0, 16), (30, 22), (10, 50), (-10, 50)), "rose")
        f = Face(((-56, -18), (56, -18)), (27, 30), 12, (0, 102), .72, -48, "black", 40, a)
    elif kind in ("cat", "kitten"):
        a, b = main or "slate", light or "white"
        _ears(h, [(42, -104), (130, -196), (142, -50)], a, "pink", .5)
        h.paper(blob((0, -120), (84, -110), (146, -40), (146, 40), (88, 108), (0, 126), (-88, 108), (-146, 40), (-146, -40), (-84, -110)), a)
        h.paper(blob((0, 20), (54, 34), (70, 74), (36, 108), (0, 114), (-36, 108), (-70, 74), (-54, 34)), b, lift=.5)
        h.paper(blob((-16, 30), (0, 26), (16, 30), (0, 48)), "pink", lift=.6)
        for s in (-1, 1):
            for dy in (-8, 8):
                h.ink(P((s * 44, 62 + dy * .5), (s * 118, 56 + dy * 2)), "white" if b != "white" else "ash", 4)
        f = Face(((-58, -14), (58, -14)), (28, 32), 14, (0, 76), .62, -52, tint(a, -.4), 36, a)
    elif kind in ("dog", "puppy"):
        a, b = main or "dust", light or "chocolate"
        h.paper(blob((0, -134), (84, -118), (134, -50), (130, 40), (80, 116), (0, 136), (-80, 116), (-130, 40), (-134, -50), (-84, -118)), a)
        h.paper(blob((10, -128), (84, -114), (126, -50), (112, 22), (56, 26), (16, -30)), b, lift=.5)
        for s in (-1, 1):
            h.paper(blob((s * 88, -122), (s * 142, -112), (s * 182, -20), (s * 176, 70), (s * 140, 78), (s * 118, 10), (s * 104, -60)), b)
        h.paper(blob((0, 18), (60, 32), (78, 78), (40, 118), (0, 126), (-40, 118), (-78, 78), (-60, 32)), "cream", lift=.6)
        h.paper(blob((-32, 32), (0, 24), (32, 32), (14, 62), (-14, 62)), "black")
        f = Face(((-52, -20), (52, -20)), (26, 30), 13, (0, 92), .72, -50, "chocolate", 38, a)
    elif kind in ("bear", "panda"):
        a, b = (main or "brown", light or "dust") if kind == "bear" else ("white", "white")
        e = a if kind == "bear" else "black"
        _ears(h, [(82, -110), (102, -160), (152, -156), (164, -108), (128, -74)], e, b if kind == "bear" else None, .5)
        h.paper(blob((0, -140), (96, -122), (154, -40), (150, 50), (92, 122), (0, 142), (-92, 122), (-150, 50), (-154, -40), (-96, -122)), a)
        if kind == "panda":
            for s in (-1, 1):
                h.paper(ellipse(s * 60, -8, 44, 54, s * 24), "black", lift=.5)
        h.paper(ellipse(0, 72, 62, 50), b if kind == "bear" else "cream", lift=.6)
        h.paper(blob((-28, 36), (0, 30), (28, 36), (10, 62), (-10, 62)), "black")
        f = Face(((-56, -12), (56, -12)), (24, 27), 12, (0, 92), .62, -48, tint(a, -.4) if kind == "bear" else None, 38, a if kind == "bear" else "black")
    elif kind == "monkey":
        a, b = main or "brown", light or "peach"
        for s in (-1, 1):
            h.paper(circle(s * 146, 0, 48), a).paper(circle(s * 146, 2, 28), b, lift=.5)
        h.paper(blob((0, -146), (90, -128), (142, -46), (136, 40), (84, 116), (0, 134), (-84, 116), (-136, 40), (-142, -46), (-90, -128)), a)
        h.paper(blob((0, -38), (44, -86), (102, -62), (108, 0), (84, 34), (102, 74), (62, 118), (0, 128), (-62, 118), (-102, 74), (-84, 34), (-108, 0),
                     (-102, -62), (-44, -86)), b, lift=.7)
        for s in (-1, 1):
            h.fill(ellipse(s * 9, 38, 5, 7), "chocolate")
        h.paper(blob((-26, -140), (0, -186), (10, -148), (34, -176), (30, -130)), a, lift=.6)
        f = Face(((-46, -16), (46, -16)), (26, 30), 13, (0, 80), .92, -50, "chocolate", 38, b)
    elif kind in ("rabbit", "hare", "bunny"):
        a, b = main or ("white" if kind != "hare" else "dust"), light or "pink"
        for s in (-1, 1):
            h.paper(turn(ellipse(s * 52, -226, 34, 124), s * 9, s * 52, -110), a).paper(turn(ellipse(s * 52, -218, 17, 92), s * 9, s * 52, -110), b, lift=.4)
        h.paper(blob((0, -124), (84, -110), (136, -34), (138, 48), (88, 116), (0, 132), (-88, 116), (-138, 48), (-136, -34), (-84, -110)), a)
        for s in (-1, 1):
            h.paper(ellipse(s * 28, 62, 36, 28), tint(a, .5) if a != "white" else "cream", lift=.5)
            h.fill(ellipse(s * 96, 44, 24, 18), "pink", .5)
        h.paper(blob((-15, 32), (0, 28), (15, 32), (0, 50)), "rose", lift=.6)
        h.paper(rrect(-16, 84, 32, 34, 6), "white", lift=.5).ink(P((0, 86), (0, 114)), "ash", 3)
        f = Face(((-56, -14), (56, -14)), (27, 32), 14, (0, 82), .6, -52, tint(a, -.45), 34, a)
    elif kind in ("mouse", "rat"):
        a, b = main or "ash", light or "pink"
        for s in (-1, 1):
            h.paper(circle(s * 122, -104, 74), a).paper(circle(s * 122, -100, 48), b, lift=.5)
        h.paper(blob((0, -112), (78, -98), (126, -30), (112, 52), (56, 116), (0, 140), (-56, 116), (-112, 52), (-126, -30), (-78, -98)), a)
        h.paper(circle(0, 106, 19), "rose", lift=.7)
        for s in (-1, 1):
            for dy in (-10, 6):
                h.ink(P((s * 30, 92 + dy * .4), (s * 104, 80 + dy * 1.6)), "slate", 3.4)
        f = Face(((-48, -6), (48, -6)), (25, 29), 14, (0, 68), .55, -46, None, 34, a)
    elif kind == "elephant":
        a = main or "#8FA3B0"
        for s in (-1, 1):
            h.paper(blob((s * 96, -120), (s * 190, -168), (s * 262, -92), (s * 254, 30), (s * 182, 96), (s * 116, 58)), a)
            h.paper(blob((s * 122, -90), (s * 186, -124), (s * 228, -72), (s * 220, 14), (s * 172, 58), (s * 132, 34)), "pink", lift=.5)
        h.paper(blob((0, -160), (92, -142), (136, -60), (124, 34), (70, 96), (0, 108), (-70, 96), (-124, 34), (-136, -60), (-92, -142)), a)
        for s in (-1, 1):
            h.paper(blob((s * 44, 74), (s * 76, 66), (s * 96, 142), (s * 78, 150), (s * 56, 116)), "white", lift=.7)
        f = Face(((-62, -34), (62, -34)), (24, 28), 12, (0, 96), .0001, -46, tint(a, -.35), 38, a)
    elif kind in ("cow", "bull", "buffalo", "goat", "donkey", "horse", "deer", "sheep", "pig", "camel"):
        a, b = {"cow": ("white", "brown"), "bull": ("white", "slate"), "buffalo": ("slate", "slate"), "goat": ("cream", "brown"),
                "donkey": ("grey", "ash"), "horse": ("brown", "chocolate"), "deer": ("mud", "cream"), "sheep": ("cream", "white"),
                "pig": ("pink", "rose"), "camel": ("sand", "mud")}[kind]
        a, b = main or a, light or b
        if kind in ("cow", "bull", "buffalo"):
            for s in (-1, 1):
                h.paper(blob((s * 50, -118), (s * 94, -146), (s * 136, -206), (s * 154, -222), (s * 158, -160), (s * 118, -98), (s * 74, -84)), "sand")
        if kind == "goat":
            for s in (-1, 1):
                h.paper(blob((s * 30, -110), (s * 48, -190), (s * 100, -226), (s * 86, -178), (s * 74, -104)), "mud")
        if kind == "deer":
            for s in (-1, 1):
                h.paper(ribbon(curve((s * 40, -110), (s * 62, -180), (s * 120, -230), (s * 126, -290)), 20, 11), "chocolate")
                h.paper(ribbon(curve((s * 66, -186), (s * 60, -236), (s * 74, -276)), 16, 9), "chocolate")
        if kind in ("donkey", "horse"):
            k = 1.25 if kind == "donkey" else .72
            for s in (-1, 1):
                h.paper(turn(ellipse(s * 62, -110 - 66 * k, 26, 74 * k), s * 14, s * 62, -110), a).paper(
                    turn(ellipse(s * 62, -110 - 62 * k, 12, 52 * k), s * 14, s * 62, -110), "peach", lift=.4)
        elif kind == "pig":
            _ears(h, [(60, -104), (134, -160), (140, -70)], a, b, .55)
        else:
            for s in (-1, 1):
                h.paper(blob((s * 96, -84), (s * 150, -108), (s * 206, -78), (s * 194, -46), (s * 142, -40), (s * 104, -44)), a if kind != "cow" else b)
        w = {"pig": 1.12, "sheep": .92, "camel": .84, "horse": .84, "donkey": .88, "deer": .82, "goat": .84}.get(kind, 1.0)
        h.paper(blob((0, -138), (82 * w, -124), (126 * w, -58), (112 * w, 30), (90 * w, 112), (0, 136), (-90 * w, 112), (-112 * w, 30), (-126 * w, -58),
                     (-82 * w, -124)), a)
        if kind == "cow":
            h.paper(blob((14, -134), (82, -120), (122, -56), (104, 14), (40, 0), (22, -60)), b, lift=.5)
        if kind == "sheep":
            h.paper(scallop(0, -104, 124, 66, 9, .12), "white")
        if kind in ("horse", "donkey"):
            h.paper(blob((-26, -168), (20, -172), (34, -110), (16, -44), (-12, -70), (-30, -110)), b if kind == "horse" else "slate", lift=.7)
        m = {"cow": "pink", "bull": "pink", "buffalo": "ash", "goat": "white", "donkey": "ash", "horse": "dust", "deer": "cream", "sheep": "peach",
             "pig": "rose", "camel": "cream"}[kind]
        if kind == "pig":
            h.paper(ellipse(0, 52, 56, 42), m)
            for s in (-1, 1):
                h.fill(ellipse(s * 19, 52, 9, 14), "brick")
        else:
            h.paper(ellipse(0, 82, 88 * w, 56), m, lift=.7)
            for s in (-1, 1):
                h.fill(ellipse(s * 34 * w, 64, 9, 12), "chocolate", .8)
        if kind == "goat":
            h.paper(blob((-22, 128), (22, 128), (10, 200), (-6, 206)), "white")
        f = Face(((-54 * w, -28), (54 * w, -28)), (25, 29), 13, (0, 100 if kind != "pig" else 108), .72, -48, tint(b, -.35), 36, a)
    elif kind in ("frog", "owl", "chick"):
        if kind == "frog":
            a = main or "leaf"
            for s in (-1, 1):
                h.paper(circle(s * 78, -96, 56), a)
            h.paper(blob((0, -104), (110, -84), (172, 0), (144, 84), (0, 118), (-144, 84), (-172, 0), (-110, -84)), a)
            h.paper(blob((-150, 26), (0, 46), (150, 26), (120, 88), (0, 112), (-120, 88)), "lime", lift=.5)
            f = Face(((-78, -100), (78, -100)), (34, 36), 16, (0, 34), 1.35, -58, None, 40, a)
        elif kind == "owl":
            a, b = main or "brown", light or "cream"
            _ears(h, [(56, -120), (140, -196), (138, -76)], a)
            h.paper(blob((0, -136), (92, -124), (148, -40), (144, 56), (88, 124), (0, 138), (-88, 124), (-144, 56), (-148, -40), (-92, -124)), a)
            for s in (-1, 1):
                h.paper(circle(s * 60, -14, 66), b, lift=.7)
            h.paper(P((-22, 12), (22, 12), (0, 62)), "marigold")
            f = Face(((-60, -14), (60, -14)), (44, 46), 20, (0, 84), .5, -72, tint(a, -.3), 46, b)
        else:
            h.paper(blob((0, -130), (90, -110), (130, -10), (96, 96), (0, 126), (-96, 96), (-130, -10), (-90, -110)), main or "yellow")
            h.paper(blob((-14, -120), (-30, -168), (0, -146), (22, -176), (16, -120)), main or "yellow", lift=.5)
            h.paper(P((-30, 14), (30, 14), (0, 52)), "orange")
            f = Face(((-52, -14), (52, -14)), (22, 26), 12, (0, 72), .4, -44, None, 30, main or "yellow")
    else:
        return None
    return h, None, None, f


ANIMALS = ("fox wolf jackal lion lioness tiger cat kitten dog puppy bear panda monkey rabbit hare bunny mouse rat elephant cow bull buffalo goat "
           "donkey horse deer sheep pig camel frog owl").split()
