"""The cast: people, animals and birds as puppets, and how each of them moves."""
import inspect
import math

import numpy as np

from .faces import ANIMALS, Face, MOODS, MOOD_WORDS, animal_head, person_head, ribbon, ring
from .motion import Joint, Pose, Rig
from . import paper
from .paper import Cut, P, blob, circle, curve, ellipse, mirror, rect, rrect, scallop, tint, turn


def mood_name(m):
    m = str(m).lower().strip()
    m = MOOD_WORDS.get(m, m)
    if m not in MOODS:
        raise ValueError(f"I don't know the mood {m!r}. Use one of: {', '.join(MOODS)}")
    return m


class Puppet:
    """Base: a rig plus a face. st = what the actor is doing right now (see Actor.state in stage.py)."""

    gestures = ()
    facing = 1  # the way it is drawn
    walk_speed = 1.0

    def __init__(self, joints, tall, face=None, edge=9, wide=None, extra=()):
        self.face = face
        self.rig = Rig(joints, tall, edge, wide)
        self.hands = {}

    def pose(self, st):
        p = Pose()
        if self.face:
            self.face.pose(p, st.mood, st.look, st.talk, st.blink, st.turn)
        return p


# ---------------------------------------------------------------- people

WEAR = "gown shirt tshirt kurta suit saree dress uniform hoodie robe vest coat space armor fur apron stick".split()

GESTURES = dict(
    rest=((8, 7), (8, 7)), hips=((52, -104), (52, -104)), shrug=((34, 84), (34, 84)), cheer=((152, 16), (152, 16)),
    wave=((8, 7), (138, 28)), point=((8, 7), (88, 4)), point_up=((8, 7), (166, 6)), point_left=((88, 4), (8, 7)), stop=((8, 7), (62, 96)),
    give=((8, 7), (54, 30)), open=((46, 36), (46, 36)), run=((22, -70), (22, -70)), dance=((120, 40), (40, -80)), sit=((13, -30), (13, -30)),
)
STICK = dict(  # a stick figure has no shoulders, so the arms go wider past the big head
    rest=((24, 10), (24, 10)), wave=((24, 10), (112, 34)), cheer=((118, 26), (118, 26)), point_up=((24, 10), (128, 4)), hips=((58, -112), (58, -112)),
    open=((58, 30), (58, 30)), shrug=((44, 78), (44, 78)), point=((24, 10), (86, 2)), point_left=((86, 2), (24, 10)), give=((24, 10), (58, 24)), stop=((24, 10), (70, 62)),
)
REACH = dict(  # hand targets from the middle of the chest line, x outwards
    think=(None, (34, -78)), hold=((26, 96), (26, 96)), phone=(None, (58, 20)), call=(None, (172, -168)), eat=(None, (30, -96)),
    facepalm=(None, (44, -236)), cry=((58, -196), (58, -196)), namaste=((13, 44), (13, 44)), clap=((20, 40), (20, 40)),
    type=((46, 118), (46, 118)), write=((40, 128), (40, 128)), carry=((84, -300), (84, -300)), pray=((13, 44), (13, 44)),
    shy=((24, 118), (24, 118)), selfie=(None, (190, -196)), shout=((92, -86), (92, -86)), salute=(None, (150, -238)), hug=((10, 60), (30, 84)),
)


class Person(Puppet):
    gestures = tuple(GESTURES) + tuple(REACH) + ("stand", "sit_floor", "kneel")

    def __init__(self, skin=None, hair="short", hair_color="black", wear="shirt", top="tomato", bottom="navy", shoes="chocolate",
                 pattern=None, pattern_color=None, head=None, main=None, light=None, kid=False, old=False, big=1.0, pins=None, beard=None,
                 moustache=False, glasses=False, bindi=False, hat_color="red", tie=None, badge=None, lipstick=False, earrings=False, edge=9):
        if wear not in WEAR:
            raise ValueError(f"I don't know the clothes {wear!r}. Use one of: {', '.join(WEAR)}")
        ball = paper.LOOK["ball"]
        skin = skin or ("#FFFDF6" if ball else "skin")
        bottom, shoes = skin if bottom == "skin" else bottom, skin if shoes == "skin" else shoes  # bare legs
        pins = not paper.FLAT if pins is None else pins
        if head:
            got = animal_head(head, main, light)
            if not got:
                raise ValueError(f"I don't know the animal head {head!r}. Use one of: {', '.join(ANIMALS)}")
            hcut, back, over, face = got
            skin = {"rabbit": "white", "bunny": "white"}.get(head) or face.lid
            hk = .92
        else:
            hcut, back, over, face = person_head(skin, hair, "ash" if old and hair_color == "black" else hair_color, beard, moustache, glasses,
                                                 bindi, hat_color, lipstick, earrings, old)
            hk = 1.0
        if ball:
            legk, bodyk, headk, armk = (.50, .56, 1.06 * hk, .62) if kid else (.72, .72, 1.0 * hk, .80)
        else:
            legk, bodyk, headk, armk = (.66, .80, 1.06 * hk, .80) if kid else (1.0, 1.0, 1.0 * hk, 1.0)
        w = big * bodyk * (.92 if ball else 1)
        stick = wear == "stick"  # a plain stick figure: lines for the body, the arms and the legs
        if stick:
            legk, armk = legk * 1.06, armk * 1.06
        sh, hx = (4, 4) if stick else (101 * w, 46 * w)  # where the arms and legs start, from the middle
        sleeve = {"tshirt": .55, "vest": 0, "dress": .4, "uniform": .55, "saree": .42, "fur": 0}.get(wear, 1.0)
        jt = []
        self.legk, self.L = legk, (122 * armk, 118 * armk)
        shin_c, shins = bottom if wear not in ("dress",) else skin, {}
        for s, n in ((-1, "l"), (1, "r")):
            thigh = Cut().paper(blob((-37 * w, -18), (37 * w, -18), (33 * w, 80 * legk), (30 * w, 172 * legk), (-30 * w, 172 * legk), (-33 * w, 80 * legk)),
                                shin_c)
            shin = Cut()
            shin.paper(blob((-24, 96 * legk), (24, 96 * legk), (24, 150 * legk), (-24, 150 * legk)), skin)
            shin.paper(blob((-30 * w, -16), (30 * w, -16), (28 * w, 60 * legk), (31 * w, 128 * legk), (-31 * w, 128 * legk), (-28 * w, 60 * legk)), shin_c)
            shin.paper(blob((-37, 178 * legk), (-38, 146 * legk), (-14, 132 * legk), (18, 134 * legk), (38, 150 * legk), (40, 178 * legk)) + (s * 6, 0), shoes)
            if stick:
                thigh = Cut().paper(ribbon(P((0, -4), (s * 5, 80 * legk), (s * 5, 162 * legk)), 20), "ink", lift=.4)
                shin = Cut().paper(ribbon(P((s * 5, -6), (s * 5, 80 * legk), (s * 5, 160 * legk)), 19), "ink", lift=.4).paper(ellipse(s * 20, 168 * legk, 33, 12 * legk + 4), "ink", lift=.3)
            jt.append(Joint("leg_" + n, thigh, "hips", s * hx, 0, 1))
            jt.append(Joint("shin_" + n, shin, "leg_" + n, 0, 160 * legk, .9))
            shins[n] = shin
        hip_y = -(160 + 178) * legk
        jt.append(Joint("hips", None, None, 0, hip_y, 0))
        T = 312 * bodyk  # hip to shoulder line
        t = Cut()
        pc = pattern_color
        neck = blob((-30 * bodyk, -T - 48), (30 * bodyk, -T - 48), (36 * bodyk, -T + 18), (-36 * bodyk, -T + 18))
        hem = {"kurta": 128, "robe": 250, "coat": 96, "hoodie": 26, "dress": 40, "fur": 74, "apron": 30}.get(wear, 22) * legk
        body = blob((-86 * w, -T + 4), (0, -T - 8), (86 * w, -T + 4), (122 * w, -T + 74), (112 * w, -T * .45), (118 * w, 0), (124 * w, hem), (0, hem + 10),
                    (-124 * w, hem), (-118 * w, 0), (-112 * w, -T * .45), (-122 * w, -T + 74))
        if stick:
            t.paper(ribbon(P((0, -T - 40), (0, -T * .5), (0, 8)), 22), "ink", lift=.4)
            if tie:
                t.paper(P((-13, -T + 2), (13, -T + 2), (22, -T + 104), (0, -T + 136), (-22, -T + 104)), tie, lift=.6)
        else:
            t.paper(neck, tint(skin, -.10))
            t.paper(body, top, pattern, pc)
        dk = tint(top, -.24)
        if wear == "shirt":
            for s in (-1, 1):
                t.paper(P((0, -T + 40), (s * 14, -T - 22), (s * 62 * w, -T - 10), (s * 44 * w, -T + 38)), tint(top, .28), lift=.6)
            t.ink(P((0, -T + 44), (0, hem - 6)), dk, 4)
            for y in np.linspace(-T + 72, -20, 4):
                t.paper(circle(0, y, 8), "white", lift=.4)
        elif wear == "tshirt":
            t.paper(blob((-44, -T - 10), (0, -T + 26), (44, -T - 10), (52, -T + 6), (0, -T + 44), (-52, -T + 6)), dk, lift=.5)
        elif wear == "kurta":
            t.paper(rrect(-20, -T - 14, 40, 170 * bodyk, 6), tint(top, .30), lift=.5)
            for y in (-T + 34, -T + 78, -T + 122):
                t.paper(circle(0, y * 1.0, 7), "gold", lift=.4)
            t.ink(curve((-118 * w, hem - 16), (0, hem - 6), (118 * w, hem - 16)), tint(top, .35), 9)
            for s in (-1, 1):
                t.ink(P((s * 116 * w, 4), (s * 112 * w, 56 * legk)), dk, 4)
        elif wear in ("suit", "coat"):
            t.paper(P((-46 * w, -T - 6), (46 * w, -T - 6), (0, -T + 190 * bodyk)), "white", lift=.4)
            t.paper(P((-13, -T + 6), (13, -T + 6), (20, -T + 120), (0, -T + 158), (-20, -T + 120)), tie or "red", lift=.6)
            for s in (-1, 1):
                t.paper(P((s * 36 * w, -T - 14), (s * 78 * w, -T + 8), (s * 86 * w, -T + 70), (s * 58 * w, -T + 78), (s * 8, -T + 186 * bodyk)), dk, lift=.7)
            for y in (-T + 214, -T + 254):
                t.paper(circle(0, y * bodyk if kid else y, 8), "ink", lift=.4)
        elif wear == "uniform":
            for s in (-1, 1):
                t.paper(P((0, -T + 40), (s * 14, -T - 22), (s * 62 * w, -T - 10), (s * 44 * w, -T + 38)), tint(top, .35), lift=.6)
            t.paper(P((-11, -T + 28), (11, -T + 28), (17, -T + 128 * bodyk), (0, -T + 156 * bodyk), (-17, -T + 128 * bodyk)), tie or "navy", "stripes:26", on="gold", lift=.6)
            for s in (-1, 1):
                t.paper(P((s * 58 * w, -T - 4), (s * 88 * w, -T + 6), (s * 92 * w, 4), (s * 62 * w, 8)), bottom, lift=.6)
        elif wear == "hoodie":
            t.paper(blob((-70, -T - 24), (0, -T + 46), (70, -T - 24), (84, -T + 14), (0, -T + 84), (-84, -T + 14)), dk, lift=.7)
            for s in (-1, 1):
                t.ink(P((s * 18, -T + 66), (s * 20, -T + 130)), "white", 6)
            t.paper(blob((-66 * w, -96), (66 * w, -96), (84 * w, -14), (-84 * w, -14)), dk, lift=.5)
        elif wear == "robe":
            t.paper(P((-26, -T - 10), (26, -T - 10), (44, hem), (-44, hem)), tint(top, .45), "buti", on="gold", lift=.5)
            t.paper(rect(-122 * w, -66, 244 * w, 44), "gold", lift=.7).paper(circle(0, -44, 25), "red", lift=.5)
            t.ink(curve((-118 * w, hem - 14), (0, hem - 4), (118 * w, hem - 14)), "gold", 15)
            for s in (-1, 1):
                t.paper(blob((s * 26, -T - 26), (s * 96 * w, -T - 18), (s * 130 * w, -T + 36), (s * 60 * w, -T + 46)), "white", "dots:34", on="ink", lift=.7)
        elif wear == "vest":
            t.paper(blob((-40, -T - 14), (0, -T + 40), (40, -T - 14), (50, -T), (0, -T + 58), (-50, -T)), tint(skin, -.06), lift=.3)
        elif wear == "dress":
            t.paper(blob((-44, -T - 8), (0, -T + 26), (44, -T - 8), (52, -T + 8), (0, -T + 46), (-52, -T + 8)), "white", lift=.5)
            t.paper(rect(-114 * w, -34, 228 * w, 26), dk, lift=.5)
        elif wear == "space":  # a space suit
            t.paper(rrect(-74 * w, -T + 74, 148 * w, 92 * bodyk, 14), tint(top, -.14), lift=.5)
            for i, c_ in enumerate(("tomato", "teal", "yellow")):
                t.paper(circle((-40 + 40 * i) * w, -T + 74 + 34 * bodyk, 11), c_, lift=.4)
            t.paper(rrect(-90 * w, -T - 26, 180 * w, 38, 16), "tomato", lift=.5).paper(rect(-112 * w, -40, 224 * w, 24), "slate", lift=.4)
        elif wear == "armor":
            for y in (-T + 90 * bodyk, -T + 150 * bodyk, -T + 210 * bodyk):
                t.ink(curve((-108 * w, y - 6), (0, y + 12), (108 * w, y - 6)), dk, 7)
            t.ink(P((0, -T + 20), (0, -T + 230 * bodyk)), dk, 6).paper(rect(-114 * w, -42, 228 * w, 30), "brown", lift=.5).paper(rrect(-20, -46, 40, 38, 6), "gold", lift=.5)
        elif wear == "fur":  # one shoulder bare
            t.paper(blob((40 * w, -T - 8), (92 * w, -T + 4), (126 * w, -T + 76), (112 * w, -T * .50), (70 * w, -T * .56), (10 * w, -T + 70)), skin, lift=.3)
            for x, y, r_ in ((-60, -T * .62, 15), (-20, -T * .36, 18), (46, -T * .28, 14), (-64, -T * .12, 16), (26, 10, 15), (78, -T * .06, 12), (-24, 34, 12)):
                t.paper(ellipse(x * w, y, r_ * w * 1.2, r_ * .8), dk, lift=0)
            t.ink(P((-104 * w, -34), (112 * w, -30)), "brown", 15)
        elif wear == "apron":
            t.paper(blob((-56 * w, -T + 60), (56 * w, -T + 60), (96 * w, -T * .42), (104 * w, 96 * legk), (-104 * w, 96 * legk), (-96 * w, -T * .42)), "white", lift=.7)
            t.ink(P((-54 * w, -T + 62), (-40 * w, -T - 8)), "white", 11).ink(P((54 * w, -T + 62), (40 * w, -T - 8)), "white", 11)
        elif wear == "gown":  # an old white gown, a little torn
            t.ink(curve((-60 * w, -T + 6), (0, -T + 30), (60 * w, -T + 6)), dk, 6)
            for x, y0, y1 in ((-52, -T + 60, 10), (-10, -T + 90, 16), (44, -T + 70, 6)):
                t.ink(curve((x * w, y0), ((x + 8) * w, (y0 + y1) / 2), (x * 1.2 * w, y1)), dk, 4, .6)
        if badge:
            t.paper(rrect(26 * w, -T + 86, 66 * w, 42, 6), "white", lift=.5).text(str(badge)[:6], 59 * w, -T + 107, 24, "ink")
        if wear == "saree":
            t.paper(blob((-122 * w, -30), (-60 * w, -T + 30), (-20 * w, -T - 14), (66 * w, -T - 12), (40 * w, -T + 80), (-40 * w, -T * .45), (118 * w, 12), (124 * w, hem),
                         (-124 * w, hem)), bottom, "buti", on="gold", lift=.8)
        jt.append(Joint("torso", t, "hips", 0, 0, 2))
        if wear == "gown":
            sk, L = Cut(), 345 * legk
            hemline = [(158 * w * (1 - 2 * i / 12), L - (i % 2) * 26 - (18 if i in (3, 8) else 0)) for i in range(13)]
            sk.paper(P((-110 * w, -26), (110 * w, -26), (136 * w, L * .5), *hemline, (-136 * w, L * .5)), top)
            for x in (-78, -36, 10, 52, 88):
                sk.ink(P((x * .6 * w, 0), (x * 1.35 * w, L - 30)), tint(top, -.22), 5, .7)
            jt.append(Joint("skirt", sk, "hips", 0, 0, 1.5))
        if wear in ("saree", "dress"):
            sk = Cut()
            L = 330 * legk if wear == "saree" else 190 * legk
            sk.paper(blob((-116 * w, -26), (116 * w, -26), (138 * w, L * .5), (158 * w, L), (52 * w, L + 10), (-52 * w, L + 10), (-158 * w, L), (-138 * w, L * .5)),
                     bottom if wear == "saree" else top, "buti" if wear == "saree" else pattern, "gold" if wear == "saree" else pc)
            for x in (-70, -24, 24, 70):
                sk.ink(P((x * .6 * w, 0), (x * 1.3 * w, L - 6)), tint(bottom if wear == "saree" else top, -.2), 4, .8)
            if wear == "saree":
                sk.ink(curve((-150 * w, L - 22), (0, L - 12), (150 * w, L - 22)), "gold", 16)
            jt.append(Joint("skirt", sk, "hips", 0, 0, 1.5))
        # arms
        for s, n in ((-1, "l"), (1, "r")):
            up, lo = Cut(), Cut()
            aw = ((.62 if kid else .74) if ball else .88 if kid else 1.0) * (1 + (big - 1) * .5)
            up.paper(blob((-27 * aw, -22), (27 * aw, -22), (25 * aw, 60 * armk), (22 * aw, 134 * armk), (-22 * aw, 134 * armk), (-25 * aw, 60 * armk)), skin)
            if sleeve > 0:
                e = (134 if sleeve >= 1 else 134 * sleeve + 20) * armk
                up.paper(blob((-31 * aw, -26), (0, -36), (31 * aw, -26), (30 * aw, e * .6), (28 * aw, e), (-28 * aw, e), (-30 * aw, e * .6)), top, pattern, pc, lift=.5)
            hand = blob((-25, 104), (-6, 94), (20, 98), (32, 122), (22, 150), (-6, 158), (-28, 140)) * (1, 1)
            hand = hand * armk
            lo.paper(hand, skin).paper(blob((-20, 104), (-38, 112), (-42, 132), (-26, 134)) * armk * (s, 1), skin, lift=.4)
            lo.paper(blob((-21 * aw, -16), (21 * aw, -16), (18 * aw, 104 * armk), (-18 * aw, 104 * armk)), skin)
            if sleeve >= 1:
                lo.paper(blob((-26 * aw, -20), (26 * aw, -20), (25 * aw, 84 * armk), (-25 * aw, 84 * armk)), top, pattern, pc, lift=.5)
                lo.ink(P((-22 * aw, 74 * armk), (22 * aw, 74 * armk)), dk if wear not in ("suit",) else "white", 7)
            if pins:
                up.paper(circle(0, 0, 9), "gold", lift=.6)
                lo.paper(circle(0, 0, 8), "gold", lift=.6)
            if stick:
                up = Cut().paper(ribbon(P((0, -4), (0, 60 * armk), (0, 124 * armk)), 18), "ink", lift=.4)
                lo = Cut().paper(ribbon(P((0, -4), (0, 60 * armk), (0, 122 * armk)), 17), "ink", lift=.4).paper(circle(0, 126 * armk, 17), "ink", lift=.3)
            jt.append(Joint("arm_" + n, up, "torso", s * sh, -T + 32, 6))
            jt.append(Joint("fore_" + n, lo, "arm_" + n, 0, 122 * armk, 6.1))
            jt.append(Joint("hand_" + n, None, "fore_" + n, 0, 126 * armk, 6.2))
        cloth = top if wear in ("kurta", "robe", "coat", "dress", "gown") else shin_c  # what lies on the thighs of somebody who sits
        for s, n in ((-1, "l"), (1, "r")):  # the lap, seen from the front; only shown while sitting
            lap = Cut()
            if stick:
                lap.add(shin, s * 44, 34 * legk).paper(ribbon(P((-s * 40, -8), (0, 12), (s * 44, 34 * legk)), 20), "ink", lift=.4)
                jt.append(Joint("lap_" + n, lap, "hips", s * 40, 0, 2.6, show=False))
                continue
            if wear not in ("saree", "gown"):
                lap.add(shins[n], 0, 45 * legk)
            lap.paper(blob((-44 * w, -30), (0, -40), (44 * w, -30), (50 * w, 14 * legk), (36 * w, 64 * legk), (-36 * w, 64 * legk), (-50 * w, 14 * legk)), cloth,
                      "buti" if wear == "saree" else pattern if cloth is top else None, "gold" if wear == "saree" else pc, lift=.6)
            jt.append(Joint("lap_" + n, lap, "hips", s * 50 * w, 0, 2.6, show=False))
        self.long = {"saree": .64, "gown": .62, "dress": .55}.get(wear)
        jt.append(Joint("head", None, "torso", 0, -T - 6, 4))
        hh = Cut().add(hcut, 0, -150 * headk, headk)
        jt.append(Joint("skull", hh, "head", 0, 0, 4))
        if back:
            jt.append(Joint("hair_back", Cut().add(back, 0, -150 * headk, headk), "head", 0, 0, .5))
        jt.append(Joint("face", None, "head", 0, -150 * headk, 4))
        fj = face.joints(4.5, "face")
        jt += fj
        if over:
            jt.append(Joint("over", Cut().add(over, 0, -150 * headk, headk), "head", 0, 0, 4.9, edge=False))
        tall = -hip_y + T + 330 * headk
        super().__init__(jt, tall, face, edge, 330)
        self.headk, self.T, self.w, self.sh, self.stick = headk, T, w, sh, stick
        self.hands = {"right": "hand_r", "left": "hand_l"}

    def _reach(self, tx, ty):
        """Shoulder and elbow angles (outward is +) that put the hand at (tx, ty) from the shoulder."""
        a, b = self.L[0], self.L[1] + 6
        d = max(12.0, min(math.hypot(tx, ty), a + b - 2))
        base = math.degrees(math.atan2(tx, ty))
        c1 = math.degrees(math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))))
        c2 = math.degrees(math.acos(max(-1, min(1, (a * a + b * b - d * d) / (2 * a * b)))))
        return base + c1, -(180 - c2)

    def arm(self, g, side, t):
        """(upper, fore) angles for a gesture on one side: 0 = left, 1 = right"""
        k = self.T / 312
        if g in GESTURES:
            u, f = (STICK if self.stick else GESTURES).get(g, GESTURES[g])[side]
            if g == "wave" and side:
                f += 24 * math.sin(t * 11)
            elif g == "cheer":
                f += 14 * math.sin(t * 12 + side * 1.6)
                u += 6 * math.sin(t * 12 + side * 1.6)
            elif g == "dance":
                q = math.sin(t * 7)
                u, f = ((80 + 60 * q, 40) if side else (80 - 60 * q, 40))
            elif g == "stop":
                f += 3 * math.sin(t * 5)
            return u, f
        r = REACH.get(g)
        if not r or r[side] is None:
            if r and g in ("think",) and side == 0:
                return self._reach(14 - self.sh, 118 * k)
            return (STICK if self.stick else GESTURES)["rest"][side]
        x, y = r[side]
        if g == "clap":
            x += 26 * abs(math.sin(t * 13))
        elif g == "type":
            y += 7 * math.sin(t * 19 + side * 2.4)
        elif g == "write" and side:
            x += 10 * math.sin(t * 9)
        elif g == "eat" and side:
            y += 26 * (0.5 + 0.5 * math.sin(t * 5))
        elif g == "cry":
            y += 5 * math.sin(t * 14)
        elif g == "carry":
            y *= self.headk * .98
        return self._reach(x * k - self.sh, (y + 0) * k)

    def pose(self, st):
        p = super().pose(st)
        t = st.t
        g, q = st.gesture, st.gesture_mix
        for side, n, s in ((0, "l", 1), (1, "r", -1)):
            u1, f1 = self.arm(g, side, t)
            if q < 1:
                u0, f0 = self.arm(st.gesture_was, side, t)
                u1, f1 = u0 + (u1 - u0) * q, f0 + (f1 - f0) * q
            if st.walk and g in ("rest", "run"):  # swing against the legs
                a = math.sin(st.walk_phase) * (26 if g != "run" else 44) * (1 if side else -1) * st.facing_sign
                u1, f1 = u1 + (a if side else -a), f1 - (12 if g != "run" else 0)
            u1 += 1.6 * math.sin(t * 2.1 + side)
            p.set("arm_" + n, deg=s * u1)
            p.set("fore_" + n, deg=s * f1)
        if st.walk:
            a = math.sin(st.walk_phase)
            am = 30 if g != "run" else 44
            for n, v in (("l", a), ("r", -a)):
                p.set("leg_" + n, deg=-am * v * st.facing_sign * 1)
                p.set("shin_" + n, deg=max(0, 34 * v) * st.facing_sign)
            p.set("hips", dy=-abs(math.cos(st.walk_phase)) * 10, deg=2.5 * math.sin(st.walk_phase) + (6 if g == "run" else 0) * st.facing_sign)
        elif getattr(st, "sit", 0) > 0:  # on a chair, a bench or a bed, seen from the front: the thighs point at us, the shins hang down
            q = st.sit
            p.set("hips", dy=115 * self.legk * q)
            if self.long:
                p.set("skirt", ky=1 - (1 - self.long) * q)
            for n, s in (("l", 1), ("r", -1)):
                if q > .5:
                    p.hide |= {"leg_" + n, "shin_" + n}
                    p.set("lap_" + n, var="")
                else:
                    p.set("leg_" + n, ky=1 - .72 * q)
                    p.set("shin_" + n, ky=1 / (1 - .72 * q))
        elif g in ("sit_floor", "kneel"):
            m = q
            p.set("hips", dy=(250 if g == "sit_floor" else 120) * self.legk * m)
            for n, s in (("l", 1), ("r", -1)):
                p.set("leg_" + n, deg=s * 80 * m)
                p.set("shin_" + n, deg=-s * 148 * m)
        else:
            p.set("torso", deg=1.0 * math.sin(t * 1.9), ky=1 + .008 * math.sin(t * 3.4))
            if self.stick:  # feet apart
                p.set("leg_l", deg=9)
                p.set("leg_r", deg=-9)
                p.set("shin_l", deg=-5)
                p.set("shin_r", deg=5)
        nod = 4 * math.sin(t * 9) if st.talk_now else 0
        p.set("head", deg=1.6 * math.sin(t * 1.5 + 1) + st.head_tilt + nod * .5 + (7 if st.mood in ("sad", "tired", "sleeping") else 0) + st.turn * 3,
              dy=(10 if st.mood in ("sad", "tired", "sleeping") else 0) - abs(nod))
        return p


# ---------------------------------------------------------------- four legs

class Beast(Puppet):
    gestures = ("rest", "eat", "sit", "sleep", "jump", "roar", "beg")

    def __init__(self, kind="fox", main=None, light=None, edge=9, **kw):
        hcut, _, _, face = animal_head(kind, main, light)
        base = dict(fox="orange", wolf="grey", jackal="mud", lion="dust", lioness="dust", tiger="orange", cat="slate", kitten="slate", dog="dust",
                    puppy="dust", bear="brown", panda="white", monkey="brown", rabbit="white", bunny="white", hare="dust", mouse="ash", rat="grey",
                    elephant="#8FA3B0", cow="white", bull="white", buffalo="slate", goat="cream", donkey="grey", horse="brown", deer="mud",
                    sheep="cream", pig="pink", camel="sand", frog="leaf", owl="brown", chick="yellow")[kind]
        c = main or base
        k = dict(elephant=1.42, horse=1.22, cow=1.18, bull=1.2, buffalo=1.2, camel=1.3, lion=1.05, tiger=1.05, bear=1.18, panda=1.1, deer=1.1, donkey=1.1,
                 cat=.82, kitten=.66, puppy=.7, rabbit=.62, bunny=.62, hare=.66, mouse=.5, rat=.55, pig=.95, goat=.95, sheep=.98, frog=.6).get(kind, 1.0)
        lk = dict(horse=1.25, deer=1.25, camel=1.35, goat=1.08, pig=.62, rabbit=.6, bunny=.6, hare=.7, mouse=.45, rat=.45, cat=.85, elephant=.86, bear=.82, panda=.7,
                  frog=.35, sheep=.8, puppy=.7, kitten=.7).get(kind, 1.0)
        fat = dict(elephant=1.22, bear=1.22, panda=1.25, pig=1.22, sheep=1.18, cow=1.12, bull=1.12, buffalo=1.18, deer=.86, horse=.95, fox=.86, wolf=.9, cat=.9, goat=.92,
                   mouse=1.1, rabbit=1.15, bunny=1.15).get(kind, 1.0)
        self.kind = kind
        L = 176 * lk
        hy = -(L + 6)
        jt = [Joint("hips", None, None, 0, 0, 0)]
        lw = 1.0 * dict(elephant=1.5, bear=1.35, panda=1.35, deer=.62, goat=.7, horse=.78, camel=.75, mouse=.8).get(kind, 1.0)
        hoof = kind in ("cow", "bull", "buffalo", "goat", "donkey", "horse", "deer", "sheep", "pig", "camel")
        dark = "black" if kind == "panda" else c
        for n, x, z, sh in (("bl", -128, 1, -.16), ("fl", 118, 1, -.16), ("br", -158, 3, 0), ("fr", 146, 3, 0)):
            lc = tint(dark, sh) if sh else dark
            leg = Cut().paper(blob((-32 * lw, -34), (32 * lw, -34), (26 * lw, L * .45), (23 * lw, L - 6), (-23 * lw, L - 6), (-26 * lw, L * .45)), lc)
            leg.paper(blob((-27 * lw, L - 22), (24 * lw, L - 22), (36 * lw, L + 4), (-28 * lw, L + 6)), "chocolate" if hoof else ("white" if kind in ("fox", "cat") else lc), lift=.4)
            jt.append(Joint("leg_" + n, leg, "body", x, 78 * fat - 40, z))
        b = Cut()
        body = blob((-196, -22 * fat), (-150, -84 * fat), (-20, -92 * fat), (120, -96 * fat), (196, -60 * fat), (206, 14), (160, 72 * fat), (20, 86 * fat), (-130, 80 * fat), (-200, 40 * fat))
        if kind == "sheep":
            body = scallop(0, -4, 226, 118, 15, .08)
        if kind == "camel":
            b.paper(blob((-90, -70), (-20, -200), (56, -70)), c)
        b.paper(body, "white" if kind == "sheep" else c)
        if kind in ("fox", "wolf", "dog", "cat", "deer", "jackal", "lion", "lioness", "donkey", "puppy", "kitten"):
            b.paper(blob((40, 40), (150, 0), (196, -10), (186, 46), (130, 74 * fat), (20, 86 * fat), (-60, 80 * fat)), light or "cream", lift=.4)
        if kind == "tiger":
            for x in (-150, -100, -50, 0, 50, 100):
                b.fill(P((x - 13, -100 * fat), (x + 15, -100 * fat), (x + 6, 4)), "black")
                b.fill(P((x + 8, 92 * fat), (x + 28, 92 * fat), (x + 16, 26)), "black")
        if kind == "cow":
            b.paper(blob((-150, -60), (-70, -84), (-40, -20), (-100, 20), (-164, -4)), "brown", lift=.5).paper(blob((20, -90), (92, -80), (96, -20), (40, -10)), "brown", lift=.5)
        if kind == "panda":
            b.paper(blob((70, -94 * fat), (190, -62), (204, 20), (150, 74 * fat), (80, 88 * fat)), "black", lift=.5)
        if kind == "deer":
            for x, y in ((-130, -40), (-90, -58), (-50, -34), (-6, -56), (40, -36), (-106, -8), (-30, -4)):
                b.fill(circle(x, y, 9), "white")
        jt.append(Joint("body", b, "hips", 0, hy - 40, 2))
        tail = Cut()
        if kind in ("fox", "wolf", "jackal"):
            tail.paper(blob((14, -20), (-70, -46), (-170, -76), (-236, -58), (-250, -14), (-180, 22), (-80, 24), (10, 16)), c)
            tail.paper(blob((-196, -66), (-246, -52), (-254, -10), (-206, 12), (-186, -24)), "white", lift=.4)
        elif kind in ("lion", "lioness", "cow", "bull", "buffalo", "donkey", "elephant", "tiger", "cat", "kitten", "mouse", "rat", "camel", "monkey"):
            ln = 1.0 if kind != "elephant" else .7
            tail.paper(ribbon(curve((8, 0), (-60 * ln, -30), (-116 * ln, 10), (-150 * ln, 72)), 22 if kind in ("tiger", "cat", "kitten", "monkey") else 14), "pink" if kind in ("mouse", "rat") else c)
            if kind in ("lion", "cow", "bull", "buffalo", "donkey", "elephant", "camel"):
                tail.paper(blob((-138 * ln, 58), (-116 * ln, 84), (-140 * ln, 128), (-172 * ln, 96)), light or ("brown" if kind in ("lion", "cow") else "slate"), lift=.5)
        elif kind == "horse":
            tail.paper(blob((10, -16), (-60, -10), (-104, 70), (-96, 170), (-60, 176), (-50, 80), (0, 26)), light or "chocolate")
        elif kind in ("dog", "puppy"):
            tail.paper(ribbon(curve((8, 4), (-54, -20), (-88, -84)), 32, 18), light or "chocolate")
        else:
            tail.paper(circle(-16, -4, 34 if kind != "deer" else 24), "white" if kind in ("rabbit", "bunny", "sheep", "deer", "hare") else c)
        jt.append(Joint("tail", tail, "body", -190, -48 * fat, 1.8))
        hk = dict(elephant=1.05, horse=.92, camel=.8, deer=.82, donkey=.92, mouse=1.35, rat=1.2, rabbit=1.16, bunny=1.16, hare=1.05, kitten=1.3, puppy=1.25, cat=1.1, frog=1.25).get(kind, 1.0)
        nx, ny = dict(horse=(196, -190), camel=(230, -230), deer=(178, -190), elephant=(196, -70), goat=(186, -130), donkey=(186, -150), giraffe=(180, -300)).get(kind, (176, -112))
        if kind in ("horse", "camel", "deer", "goat", "donkey", "cow", "bull"):
            nk = Cut().paper(ribbon(P((120, -30), (nx, ny + 20)), 128 if kind != "camel" else 92, 92 if kind != "camel" else 76), c)
            jt.append(Joint("neck", nk, "body", 0, 0, 2.2))
        jt.append(Joint("head", None, "body", nx, ny, 5))
        jt.append(Joint("skull", Cut().add(hcut, 0, -20 * hk, hk), "head", 0, 0, 5))
        jt.append(Joint("face", None, "head", 0, -20 * hk, 5))
        f2 = Face(**face.__dict__)
        for a in ("eyes",):
            f2.eyes = tuple((x * hk, y * hk) for x, y in face.eyes)
        f2.eye, f2.pupil, f2.mouth, f2.mouth_k = (face.eye[0] * hk, face.eye[1] * hk), face.pupil * hk, (face.mouth[0] * hk, face.mouth[1] * hk), face.mouth_k * hk
        f2.brow_y, f2.brow_len = face.brow_y * hk, face.brow_len * hk
        jt += f2.joints(5.5, "face")
        if kind == "elephant":
            for i in range(5):
                w0, w1 = 74 - i * 9, 66 - i * 9
                seg = Cut().paper(blob((-w0 / 2, -14), (w0 / 2, -14), (w1 / 2, 62), (-w1 / 2, 62)), c)
                for y in (12, 36):
                    seg.ink(curve((-w0 * .34, y), (0, y + 6), (w0 * .34, y)), tint(c, -.18), 4)
                jt.append(Joint("trunk%d" % i, seg, "trunk%d" % (i - 1) if i else "face", 0, 52 if i else 40, 6 - i * .01))
        super().__init__(jt, (L + 6 + 130 * fat + 200), f2, edge, 560)
        self.rig.tall *= 1.0
        self.k, self.L = k, L
        self.size_hint = k
        self.hands = {"right": "face", "left": "face", "mouth": "face"}

    def pose(self, st):
        p = super().pose(st)
        t, g, q = st.t, st.gesture, st.gesture_mix
        dyb = 0
        head = 2.4 * math.sin(t * 1.7) + st.head_tilt
        if st.walk:
            a = math.sin(st.walk_phase)
            b = math.sin(st.walk_phase + math.pi)
            am = 27
            for n, v in (("fr", a), ("bl", a), ("fl", b), ("br", b)):
                p.set("leg_" + n, deg=-am * v)
            dyb = -abs(math.cos(st.walk_phase)) * 9
            head += 3 * math.sin(st.walk_phase * 2)
        if g == "sit":
            p.set("body", deg=-24 * q, dy=36 * q)
            for n in ("br", "bl"):
                p.set("leg_" + n, deg=-52 * q)
            for n in ("fr", "fl"):
                p.set("leg_" + n, deg=24 * q)
            head += 20 * q
        elif g == "sleep":
            p.set("body", dy=(self.L * .82) * q)
            for n, a in (("br", 82), ("bl", 74), ("fr", -80), ("fl", -72)):
                p.set("leg_" + n, deg=-a * q, dy=-20 * q)
            head += 14 * q
            p.set("head", dy=70 * q)
        elif g == "eat":
            p.set("head", dy=(self.L * .9 + 20 * math.sin(t * 8)) * q)
        elif g == "roar":
            head -= 12 * q
        elif g == "beg":
            p.set("body", deg=-42 * q, dy=-6 * q)
            for n in ("br", "bl"):
                p.set("leg_" + n, deg=30 * q)
            for n in ("fr", "fl"):
                p.set("leg_" + n, deg=(-30 + 10 * math.sin(t * 9)) * q)
            head += 36 * q
        elif not st.walk:
            p.set("body", ky=1 + .012 * math.sin(t * 3.2))
        if g not in ("sleep",):
            p.set("tail", deg=(18 if self.kind in ("dog", "puppy") and st.mood in ("happy", "excited", "laughing") else 7) * math.sin(t * (13 if self.kind in ("dog", "puppy") else 2.6)))
        if dyb:
            p.set("body", dy=dyb + p.dy.get("body", 0))
        nod = 4 * math.sin(t * 9) if st.talk_now else 0
        p.set("head", deg=head + nod * .6, dy=p.dy.get("head", 0) + (12 if st.mood in ("sad", "tired") else 0) - abs(nod))
        for i in range(5):
            if self.kind == "elephant":
                p.set("trunk%d" % i, deg=(5 * math.sin(t * 2 + i * .7) + i * 5) if g != "roar" else (-26 * q))
        return p


# ---------------------------------------------------------------- birds

BIRDS = dict(
    crow=dict(main="#2E2C38", neck="#77757F", beak="#23212A", legs="#3A3843", tail=1.0),
    sparrow=dict(main="brown", neck="cream", beak="slate", legs="mud", tail=.7), parrot=dict(main="leaf", neck="red", beak="red", legs="mud", tail=1.5, hook=True),
    pigeon=dict(main="#8794A5", neck="#4C8A83", beak="slate", legs="rose", tail=.8), eagle=dict(main="chocolate", neck="white", beak="marigold", legs="marigold", tail=.9, hook=True),
    hen=dict(main="brick", neck="orange", beak="marigold", legs="marigold", tail=.6, comb="red"), rooster=dict(main="brick", neck="marigold", beak="marigold", legs="marigold", tail=1.3, comb="red", tail_c="teal"),
    chick=dict(main="yellow", neck="lemon", beak="orange", legs="orange", tail=.35), duck=dict(main="white", neck="white", beak="orange", legs="orange", tail=.5, flat=True), crane=dict(main="white", neck="white", beak="slate", legs="slate", tail=.6, tall=True),
    peacock=dict(main="blue", neck="teal", beak="slate", legs="slate", tail=1.6, tail_c="green", crest=True), swan=dict(main="white", neck="white", beak="orange", legs="slate", tail=.6, tall=True),
)


class Bird(Puppet):
    gestures = ("rest", "peck", "fly", "sleep", "drink", "wings")

    def __init__(self, kind="crow", main=None, light=None, scarf=None, glasses=False, edge=9, **kw):
        o = dict(BIRDS[kind])
        c, nc = main or o["main"], light or o["neck"]
        dk, lt = tint(c, -.28), tint(c, .16)
        lg = 190 if o.get("tall") else 128
        up = 110 if o.get("tall") else 0
        jt = [Joint("hips", None, None, 0, 0, 0), Joint("body", None, "hips", 0, -lg - 92, 2)]
        for n, x, z in (("l", -26, 1), ("r", 22, 1.1)):
            leg = Cut().paper(ribbon(P((0, -20), (4, lg - 6)), 15, 12), o["legs"])
            for a in (-46, 0, 44):
                leg.paper(turn(ribbon(P((0, 0), (0, 52)), 13, 8), a - 90 if a else -90, 0, 0) + (4, lg - 8), o["legs"], lift=.4)
            leg.paper(ribbon(P((4, lg - 8), (-26, lg - 2)), 12, 8), o["legs"], lift=.4)
            jt.append(Joint("leg_" + n, leg, "body", x, 84, z))
        tl = Cut()
        tc = o.get("tail_c", c)
        for i, a in enumerate((-13, 0, 13)):
            tl.paper(turn(blob((16, -22), (-120 * o["tail"], -30), (-196 * o["tail"], -4), (-120 * o["tail"], 26), (16, 22)), a), tint(tc, (-.18, .10, -.08)[i]), lift=.7)
        jt.append(Joint("tail", tl, "body", -138, 16, 1.5))
        b = Cut()
        b.paper(blob((84, -132 - up * .4), (136, -66), (134, 18), (76, 86), (-20, 104), (-110, 74), (-168, 18), (-150, -20), (-70, -64), (0, -112)), c)
        if kind != "crow":
            b.paper(blob((92, -84), (134, -40), (130, 22), (76, 82), (0, 98), (20, 40), (70, 0)), nc, lift=.5)
        else:
            for x, y in ((92, 10), (64, 40), (100, 44), (30, 66), (74, 70)):
                b.ink(curve((x - 15, y), (x, y + 12), (x + 15, y)), lt, 5)
        jt.append(Joint("trunk", b, "body", 0, 0, 2))
        nk = Cut()
        nk.paper(blob((34, -150 - up), (100, -146 - up), (142, -70), (110, -26), (44, -34), (4, -84)), nc)
        jt.append(Joint("neck", nk, "body", 0, 0, 2.3))
        h = Cut()
        h.paper(blob((0, -118), (62, -112), (104, -66), (102, -6), (56, 38), (-6, 42), (-56, 12), (-70, -46), (-46, -98)), c if kind not in ("eagle", "parrot") or kind == "parrot" else nc)
        if kind == "crow":
            h.paper(blob((-58, -30), (-40, -96), (-74, -112), (-52, -60), (-88, -70), (-64, -20)), dk, lift=.4)
        if o.get("comb"):
            h.paper(blob((-30, -100), (-40, -150), (-6, -132), (8, -170), (34, -132), (62, -152), (56, -100)), "red").paper(blob((66, 26), (92, 20), (96, 74), (70, 78)), "red", lift=.6)
        if o.get("crest"):
            for a in (-26, 0, 26):
                h.paper(turn(ribbon(P((0, -100), (0, -168)), 6), a, 0, -90), "teal").paper(turn(circle(0, -176, 13), a, 0, -90), "marigold", lift=.5)
        jt.append(Joint("head", None, "body", 62, -122 - up, 4))
        jt.append(Joint("skull", h, "head", 0, 0, 4))
        L = 1.0 if kind in ("crow", "crane", "swan", "eagle") else .62
        if o.get("flat"):
            bu = Cut().paper(blob((0, -22), (70, -14), (118, 6), (110, 20), (0, 14)), o["beak"])
            bl = Cut().paper(blob((0, -4), (96, 10), (92, 22), (0, 22)), tint(o["beak"], -.16))
        elif o.get("hook"):
            bu = Cut().paper(blob((0, -34), (56, -30), (92, 6), (84, 48), (62, 20), (0, 18)), o["beak"])
            bl = Cut().paper(blob((0, 0), (52, 8), (46, 30), (0, 24)), tint(o["beak"], -.16))
        else:
            bu = Cut().paper(blob((0, -36), (70 * L, -30), (142 * L, -2), (168 * L, 20), (80 * L, 12), (0, 12)), o["beak"])
            bu.ink(P((36 * L, -14), (56 * L, -10)), tint(o["beak"], .3), 5)
            bl = Cut().paper(blob((0, -6), (80 * L, 6), (138 * L, 16), (70 * L, 30), (0, 24)), tint(o["beak"], .10))
        jt.append(Joint("beak_low", bl, "head", 92, -20, 3.8))
        jt.append(Joint("beak", bu, "head", 88, -34, 4.2))
        w = Cut()
        w.paper(blob((36, -30), (30, 26), (-30, 58), (-120, 74), (-212, 70), (-170, 36), (-196, 20), (-130, 2), (-60, -34), (0, -46)), dk)
        w.paper(blob((36, -30), (22, 16), (-40, 36), (-124, 40), (-92, 10), (-40, -26), (0, -44)), lt, lift=.6)
        sp = Cut()  # spread wing, pointing up
        for i, a in enumerate((-62, -44, -26, -8, 10)):
            sp.paper(turn(blob((-20, 10), (-34, -120), (-20, -232 + i * 12), (6, -250 + i * 12), (28, -226 + i * 12), (34, -110), (20, 10)), a), tint(c, (-.30, -.10, -.26, -.06, -.20)[i]), lift=.7)
        sp.paper(blob((-50, 20), (-96, -70), (-60, -130), (10, -136), (52, -70), (40, 16)), lt, lift=.7)
        jt.append(Joint("wing", None, "body", 12, -42, 3, variants={"fold": w, "spread": sp}))
        jt.append(Joint("wing2", None, "body", 34, -52, 1.2, variants={"spread": Cut().add(sp)}, show=False))
        if scarf:
            sc = Cut().paper(blob((4, -104), (60, -84), (130, -88), (138, -58), (70, -46), (0, -66)), scarf, "stripes:30", on=tint(scarf, .4))
            jt.append(Joint("scarf", sc, "body", 0, 0, 3.4))
            jt.append(Joint("scarf_end", Cut().paper(blob((-16, -8), (18, -8), (26, 86), (4, 96), (-22, 88)), scarf, "bands:30", on=tint(scarf, .4)), "body", 34, -62, 3.5))
        lid = c if kind != "eagle" else nc
        f = Face(((40, -48),), (30, 33), 14, (0, 0), 1, -46, tint(c, .35) if kind == "crow" else tint(c, -.4), 44, lid)
        fj = [j for j in f.joints(5, "head") if j.name != "mouth"]
        jt += fj
        if glasses:
            g = Cut().paper(blob((-12, -72), (30, -78), (84, -74), (84, -30), (46, -18), (6, -28)), "black", lift=.7).fill(P((22, -68), (36, -68), (22, -34), (12, -40)), "white", .5)
            g.paper(ribbon(P((-2, -56), (-58, -62)), 9), "black", lift=.4)
            jt.append(Joint("shades", g, "head", 0, 0, 6, edge=False))
        super().__init__(jt, lg + 92 + 122 + 118 + up, f, edge, 420)
        self.kind = kind
        self.hands = {"right": "beak", "left": "beak", "mouth": "beak"}

    def pose(self, st):
        p = Pose()
        self.face.pose(p, st.mood, st.look, None, st.blink, 0)
        p.var.pop("mouth", None)
        t, g, q = st.t, st.gesture, st.gesture_mix
        head = 3 * math.sin(t * 1.6) + st.head_tilt
        # quick bird-like head turns
        k = int(t * 1.4)
        head += 6 * math.sin(k * 12.9898) * (1 if st.mood not in ("tired", "sad", "sleeping") else .3)
        opening = 0
        if st.talk_now:
            opening = 15 + 13 * math.sin(t * 21)
        elif st.mood in ("tired", "shocked", "scared", "laughing", "excited"):
            opening = 11
        body = 0
        if g == "fly" or st.fly:
            f = math.sin(t * 17)
            p.set("wing", deg=-28 - 62 * f, var="spread", ky=1 - .10 * f)
            p.set("wing2", deg=4 - 58 * f, var="spread", ky=.96)
            for n in ("l", "r"):
                p.set("leg_" + n, deg=66, ky=.8)
            body = -12
            p.set("body", dy=10 * f)
            p.set("tail", deg=4)
        elif g == "wings":
            f = math.sin(t * 9)
            p.set("wing", deg=(-40 - 18 * f) * q, var="spread")
            p.set("wing2", deg=(20 - 18 * f) * q, var="spread")
        elif g in ("peck", "drink"):
            d = 1 if g == "drink" else .5 + .5 * math.sin(t * 10)
            body = 34 * q * (0.7 + .3 * d)
            head += 40 * q * d
        elif g == "sleep":
            head += 34 * q
            p.set("body", dy=60 * q)
            for n in ("l", "r"):
                p.set("leg_" + n, ky=1 - .5 * q)
        else:
            p.set("tail", deg=5 * math.sin(t * 2.2))
            p.set("trunk", ky=1 + .012 * math.sin(t * 3.6))
        if st.walk and not st.fly:
            a = math.sin(st.walk_phase)
            p.set("leg_l", deg=28 * a)
            p.set("leg_r", deg=-28 * a)
            head += 7 * math.cos(st.walk_phase * 2)
        if st.mood in ("tired", "sad", "sleeping") and g not in ("peck", "drink"):
            head += 16
            body += 6
        p.set("head", deg=head)
        p.set("body", deg=body)
        for n in ("l", "r"):
            if g != "fly" and not st.fly:
                p.set("leg_" + n, deg=p.deg.get("leg_" + n, 0) - body)
        p.set("beak_low", deg=max(0, opening))
        p.set("scarf_end", deg=8 * math.sin(t * 2.6) - body)
        return p


# ---------------------------------------------------------------- others

class Owl(Puppet):
    """Stands up and faces you; its wings are its arms. scarf= and dot_eyes=True give it more character."""

    gestures = ("rest", "wave", "point", "point_left", "cheer", "open", "think", "clap", "hold", "shrug", "sleep")

    def __init__(self, main=None, light=None, scarf=None, dot_eyes=False, beak="marigold", glasses=False, edge=9, **kw):
        c, lt = main or "brown", light or "cream"
        dk = tint(c, -.18)
        jt = [Joint("hips", None, None, 0, 0, 0), Joint("body", None, "hips", 0, -20, 1)]
        for n, x in (("l", -62), ("r", 62)):
            ft = Cut()
            for a in (-24, 0, 24):
                ft.paper(turn(ribbon(P((0, -26), (0, 14)), 22, 16), a), "marigold" if beak else "sand", lift=.5)
            jt.append(Joint("foot_" + n, ft, "hips", x, -10, .8))
        jt.append(Joint("tail", Cut().paper(blob((-60, -20), (60, -20), (46, 36), (16, 22), (0, 46), (-16, 22), (-46, 36)), dk), "hips", 0, -22, .5))
        b = Cut().paper(blob((0, -330), (150, -318), (212, -220), (196, -90), (110, -12), (0, 0), (-110, -12), (-196, -90), (-212, -220), (-150, -318)), c)
        b.paper(blob((0, -318), (104, -300), (146, -200), (128, -86), (70, -26), (0, -16), (-70, -26), (-128, -86), (-146, -200), (-104, -300)), lt, lift=.6)
        for y, xs in ((-196, (-72, -24, 24, 72)), (-146, (-50, 0, 50)), (-100, (-72, -24, 24, 72)), (-60, (-26, 26))):
            for x in xs:
                b.fill(turn(ellipse(x, y, 5, 13), x * .2, x, y), tint(lt, -.34))
        jt.append(Joint("trunk", b, "body", 0, 0, 2))
        for n, s in (("l", -1), ("r", 1)):
            w = Cut().paper(blob((-30, -26), (0, -42), (34, -22), (46, 70), (30, 170), (0, 214), (-24, 176), (-40, 80)) * (s, 1), dk)
            w.paper(blob((-20, -14), (4, -28), (24, -8), (30, 60), (8, 116), (-16, 90), (-26, 40)) * (s, 1), c, lift=.5)
            jt.append(Joint("wing_" + n, w, "body", s * 186, -262, 3))
            jt.append(Joint("hand_" + n, None, "wing_" + n, 0, 176, 3.1))
        jt.append(Joint("head", None, "body", 0, -296, 4))
        h = Cut()
        for s in (-1, 1):
            for a, k in ((52, .8), (34, 1.0), (16, .8)):
                h.paper(turn(blob((-16, 10), (-20, -44), (0, -92 * k), (20, -44), (16, 10)), a * s) + (s * 150, -226), dk, lift=.6)
        h.paper(blob((0, -300), (128, -274), (206, -176), (212, -60), (150, 26), (0, 44), (-150, 26), (-212, -60), (-206, -176), (-128, -274)), c)
        h.paper(blob((0, -196), (54, -232), (128, -222), (174, -140), (164, -40), (96, 20), (0, 32), (-96, 20), (-164, -40), (-174, -140), (-128, -222), (-54, -232)), lt, lift=.6)
        for s in (-1, 1):
            h.fill(ellipse(s * 118, -62, 34, 22), "#EF7F5F", .55)
        if beak:
            h.paper(blob((-20, -86), (0, -94), (20, -86), (0, -46)), beak, lift=.7)
        jt.append(Joint("skull", h, "head", 0, 0, 4))
        f = Face(((-78, -124), (78, -124)), (32, 36), 20 if dot_eyes else 16, (0, -24 if beak else -56), .62, -58, tint(c, -.35), 44, lt, dot=dot_eyes)
        jt += f.joints(4.5, "head")
        if glasses:
            g = Cut()
            for s in (-1, 1):
                g.paper(ring(s * 78, -124, 60, 58, 11), "black", cut=0, lift=.6)
            jt.append(Joint("over", g.paper(ribbon(P((-20, -128), (20, -128)), 9), "black", cut=0, lift=.4), "head", 0, 0, 4.9, edge=False))
        if scarf:
            sc = Cut().paper(blob((-206, -330), (0, -296), (206, -330), (214, -272), (0, -228), (-214, -272)), scarf, "stripes:16", on=tint(scarf, .14))
            sc.ink(curve((-200, -306), (0, -270), (200, -306)), tint(scarf, -.18), 5, .8)
            jt.append(Joint("scarf", sc, "body", 0, 0, 4.95))
            e = Cut().paper(blob((-38, -14), (38, -14), (44, 112), (34, 134), (-36, 134), (-42, 112)), scarf, "stripes:16", on=tint(scarf, .14))
            for x in (-26, -9, 9, 26):
                e.ink(P((x, 112), (x, 134)), tint(scarf, -.25), 5)
            jt.append(Joint("scarf_end", e, "body", 76, -262, 5))
        super().__init__(jt, 640, f, edge, 440)
        self.hands = {"right": "hand_r", "left": "hand_l", "mouth": "skull"}

    def pose(self, st):
        p = super().pose(st)
        t, q = st.t, st.gesture_mix

        def wings(g):
            f = math.sin(t * 10)
            return dict(rest=(5, 5), wave=(5, 138 + 20 * f), point=(5, 96), point_left=(96, 5), cheer=(146 + 14 * f, 146 - 14 * f), open=(62, 62), think=(18, 160),
                        clap=(-16 - 14 * f, -16 - 14 * f), hold=(-20, -20), shrug=(40, 40), sleep=(0, 0)).get(g, (5, 5))

        (l1, r1), (l0, r0) = wings(st.gesture), wings(st.gesture_was)
        k = 2 * math.sin(t * 2.2)
        p.set("wing_l", deg=l0 + (l1 - l0) * q + k)
        p.set("wing_r", deg=-(r0 + (r1 - r0) * q + k))
        if st.walk:
            p.set("body", deg=6 * math.sin(st.walk_phase), dy=-abs(math.cos(st.walk_phase)) * 12)
            p.set("foot_l", dy=-max(0, math.sin(st.walk_phase)) * 22)
            p.set("foot_r", dy=-max(0, -math.sin(st.walk_phase)) * 22)
        else:
            p.set("trunk", ky=1 + .010 * math.sin(t * 3))
        nod = 4 * math.sin(t * 9) if st.talk_now else 0
        p.set("head", deg=2.4 * math.sin(t * 1.4) + st.head_tilt + nod * .5, dy=-abs(nod) * .7 + (14 if st.mood in ("sad", "tired", "sleeping") else 0))
        p.set("scarf_end", deg=4 * math.sin(t * 2.3))
        return p


class Frog(Puppet):
    gestures = ("rest", "sleep")

    def __init__(self, main=None, light=None, edge=9, **kw):
        c, lt = main or "leaf", light or "lime"
        dk = tint(c, -.18)
        hc, _, _, face = animal_head("frog", c, lt)
        jt = [Joint("hips", None, None, 0, 0, 0), Joint("body", None, "hips", 0, 0, 1)]
        for n, s in (("l", -1), ("r", 1)):
            leg = Cut().paper(blob((s * 40, -150), (s * 170, -160), (s * 226, -70), (s * 190, -10), (s * 90, -20)), dk).paper(blob((s * 90, -34), (s * 214, -30), (s * 268, -4), (s * 80, 4)), c, lift=.5)
            jt.append(Joint("leg_" + n, leg, "hips", 0, 0, .8))
            jt.append(Joint("arm_" + n, Cut().paper(blob((-20, -10), (22, -10), (18, 100), (44, 124), (-36, 124), (-16, 100)), dk), "body", s * 70, -122, 3))
        jt.append(Joint("trunk", Cut().paper(blob((0, -250), (110, -220), (140, -110), (90, -14), (-90, -14), (-140, -110), (-110, -220)), c).paper(blob((0, -190), (70, -170), (90, -90), (56, -20), (-56, -20), (-90, -90), (-70, -170)), lt, lift=.5), "body", 0, 0, 2))
        jt.append(Joint("head", None, "body", 0, -262, 4))
        jt.append(Joint("skull", hc, "head", 0, 0, 4))
        jt += face.joints(5, "head")
        super().__init__(jt, 420, face, edge, 560)
        self.hands = {"right": "arm_r", "left": "arm_l", "mouth": "skull"}

    def pose(self, st):
        p = super().pose(st)
        p.set("trunk", ky=1 + .02 * math.sin(st.t * 4))
        p.set("head", deg=2.4 * math.sin(st.t * 1.6) + st.head_tilt)
        return p


class Tortoise(Puppet):
    gestures = ("rest", "hide", "sleep")

    def __init__(self, main=None, light=None, cap=None, edge=9, **kw):
        c, sh = light or "leaf", main or "olive"
        jt = [Joint("hips", None, None, 0, 0, 0), Joint("body", None, "hips", 0, -78, 2)]
        for n, x, z, d in (("bl", -96, 1, -.18), ("fl", 104, 1, -.18), ("br", -128, 3, 0), ("fr", 76, 3, 0)):
            jt.append(Joint("leg_" + n, Cut().paper(blob((-32, -20), (32, -20), (32, 56), (44, 80), (-34, 80), (-30, 50)), tint(c, d) if d else c), "body", x, 0, z))
        s = Cut()
        s.paper(blob((-214, 6), (-190, 24), (0, 34), (190, 24), (214, 6), (190, -12), (-190, -12)), "sand")
        s.paper(blob((-196, 2), (-184, -92), (-104, -176), (0, -200), (104, -176), (184, -92), (196, 2), (0, 14)), sh)
        lt = tint(sh, .24)
        for q in (P((-38, -166), (38, -166), (62, -112), (36, -62), (-36, -62), (-62, -112)), P((-150, -112), (-70, -160), (-78, -104), (-108, -54), (-168, -54)),
                  P((150, -112), (70, -160), (78, -104), (108, -54), (168, -54)), P((-94, -40), (-30, -44), (-26, -4), (-110, -4)), P((94, -40), (30, -44), (26, -4), (110, -4))):
            s.paper(q, lt, lift=.6)
        jt.append(Joint("shell", s, "body", 0, -6, 2.5))
        jt.append(Joint("tail", Cut().paper(P((10, -14), (-52, 6), (10, 14)), c), "body", -186, 0, 1.4))
        nk = Cut().paper(ribbon(curve((-60, 34), (20, 10), (64, -46)), 74, 62), c)
        jt.append(Joint("neck", nk, "body", 168, -24, 2.2))
        jt.append(Joint("head", None, "neck", 66, -60, 4))
        h = Cut().paper(blob((-54, -40), (-6, -76), (58, -66), (98, -22), (92, 26), (36, 46), (-32, 38), (-62, 6)), c)
        h.fill(ellipse(52, 18, 16, 10), "rose", .5)
        jt.append(Joint("skull", h, "head", 0, 0, 4))
        f = Face(((18, -24),), (25, 28), 12, (66, 16), .42, -42, tint(c, -.35), 38, c)
        jt += f.joints(5, "head")
        if cap:
            k = Cut().paper(blob((-62, -44), (-40, -98), (14, -112), (62, -82), (72, -50), (0, -58)), cap).paper(blob((40, -66), (112, -56), (116, -42), (46, -46)), tint(cap, -.2), lift=.5)
            jt.append(Joint("cap", k, "head", 0, 0, 6))
        super().__init__(jt, 330, f, edge, 560)
        self.hands = {"right": "skull", "left": "skull", "mouth": "skull"}

    def pose(self, st):
        p = super().pose(st)
        p.set("mouth", dx=0)
        p.set("eye0", dx=0)
        t, g, q = st.t, st.gesture, st.gesture_mix
        if st.walk:
            a = math.sin(st.walk_phase * .8)
            for n, v in (("fr", a), ("bl", a), ("fl", -a), ("br", -a)):
                p.set("leg_" + n, deg=-22 * v)
            p.set("body", deg=1.6 * a)
        if g in ("hide", "sleep"):
            p.set("neck", dx=-150 * q, dy=26 * q)
            p.set("body", dy=48 * q)
            for n in ("fr", "bl", "fl", "br"):
                p.set("leg_" + n, ky=1 - .7 * q)
        else:
            p.set("neck", deg=3 * math.sin(t * 1.4), dx=5 * math.sin(t * 1.1))
        p.set("head", deg=4 * math.sin(t * 1.2) + st.head_tilt + (12 if st.mood in ("tired", "sad", "sleeping") else 0))
        return p


class Croc(Puppet):
    gestures = ("rest", "bite", "sleep")

    def __init__(self, main=None, light=None, edge=9, **kw):
        c, lt = main or "olive", light or "lime"
        dk = tint(c, -.2)
        jt = [Joint("hips", None, None, 0, 0, 0), Joint("body", None, "hips", 0, -96, 2)]
        tl = Cut().paper(blob((40, -64), (-120, -44), (-300, 22), (-330, 46), (-120, 54), (30, 58)), c)
        for i in range(5):
            tl.paper(P((-30 - i * 46, -56 + i * 13), (-52 - i * 46, -92 + i * 16), (-74 - i * 46, -46 + i * 13)), dk, lift=.4)
        jt.append(Joint("tail", tl, "body", -160, 6, 1.8))
        for n, x, z in (("bl", -110, 1), ("fl", 110, 1), ("br", -140, 3), ("fr", 84, 3)):
            jt.append(Joint("leg_" + n, Cut().paper(blob((-30, -20), (32, -20), (30, 58), (58, 76), (62, 94), (-30, 94)), c if z == 3 else dk), "body", x, 6, z))
        b = Cut()
        for i in range(8):
            b.paper(P((-180 + i * 46, -58), (-158 + i * 46, -104), (-134 + i * 46, -58)), dk)
        b.paper(blob((-210, -40), (-120, -74), (60, -78), (190, -56), (206, 16), (150, 62), (-100, 66), (-206, 40)), c).paper(blob((-170, 30), (0, 38), (190, 10), (150, 62), (-100, 66)), lt, lift=.4)
        jt.append(Joint("trunk", b, "body", 0, 0, 2))
        jt.append(Joint("head", None, "body", 176, -22, 4))
        lo = Cut().paper(blob((-30, 6), (60, 14), (250, 12), (276, 30), (240, 46), (0, 52), (-36, 34)), lt)
        for x in range(60, 260, 34):
            lo.paper(P((x, 14), (x + 11, -12), (x + 22, 14)), "white", lift=.4)
        up = Cut().paper(blob((-44, 10), (-40, -58), (16, -84), (62, -66), (90, -36), (230, -34), (280, -24), (284, 6), (240, 14), (60, 12)), c)
        for x in range(70, 268, 34):
            up.paper(P((x, 8), (x + 11, 34), (x + 22, 8)), "white", lift=.4)
        up.fill(circle(262, -20, 6), "chocolate")
        jt += [Joint("jaw", lo, "head", 0, 10, 3.8), Joint("skull", up, "head", 0, 0, 4)]
        f = Face(((22, -56),), (24, 27), 12, (0, 0), 1, -38, dk, 36, c)
        jt += [j for j in f.joints(5, "head") if j.name != "mouth"]
        super().__init__(jt, 230, f, edge, 900)
        self.hands = {"right": "skull", "left": "skull", "mouth": "skull"}

    def pose(self, st):
        p = Pose()
        self.face.pose(p, st.mood, st.look, None, st.blink, 0)
        p.var.pop("mouth", None)
        t, g, q = st.t, st.gesture, st.gesture_mix
        o = 5 + 3 * math.sin(t * 2)
        if st.talk_now:
            o = 12 + 10 * math.sin(t * 17)
        if g == "bite":
            o = 30 * abs(math.sin(t * 7)) * q
        p.set("skull", deg=-o * .7)
        p.set("jaw", deg=o * .5)
        for n in ("eye0", "brow0"):
            p.set(n, dy=p.dy.get(n, 0) - o * .3)
        p.set("tail", deg=6 * math.sin(t * 2.4))
        if st.walk:
            a = math.sin(st.walk_phase)
            for n, v in (("fr", a), ("bl", a), ("fl", -a), ("br", -a)):
                p.set("leg_" + n, deg=-22 * v)
        return p


class Snake(Puppet):
    def __init__(self, main=None, light=None, edge=9, **kw):
        c = main or "green"
        jt = [Joint("hips", None, None, 0, -34, 0)]
        N = 9
        self.N = N
        for i in range(N):
            w = 62 - abs(i - 3) * 5 if i else 26
            cut = Cut().paper(ribbon(P((0, 0), (62, 0)), w * .92 + 6, 62 - abs(i + 1 - 3) * 5 + 4), c if i % 2 else tint(c, -.14))
            cut.fill(circle(31, 0, 9), "lemon")
            jt.append(Joint("s%d" % i, cut, "s%d" % (i - 1) if i else "hips", 58 if i else -250, 0, 1 + i * .1))
        jt.append(Joint("head", None, "s%d" % (N - 1), 60, 0, 4))
        h = Cut().paper(ribbon(curve((60, 12), (92, 14), (112, 4)), 7), "red").paper(blob((-34, -30), (20, -54), (78, -30), (84, 14), (30, 36), (-30, 28)), c)
        jt.append(Joint("skull", h, "head", 0, -8, 4))
        f = Face(((22, -24),), (21, 24), 11, (50, 10), .4, -34, tint(c, -.35), 32, c)
        jt += f.joints(5, "head")
        super().__init__(jt, 250, f, edge, 640)
        self.hands = {"right": "skull", "left": "skull", "mouth": "skull"}

    def pose(self, st):
        p = super().pose(st)
        t = st.t * (2.2 if st.walk else 1.0)
        tot = 0
        for i in range(self.N):
            a = 26 * math.sin(t * 3 - i * .9) * (1 - i / (self.N * 1.6))
            if i >= self.N - 3:
                a = (-32, -28, -10)[i - self.N + 3]
            tot += a
            p.set("s%d" % i, deg=a)
        p.set("head", deg=-tot + 4 * math.sin(st.t * 2) + st.head_tilt)
        return p


class Fish(Puppet):
    def __init__(self, main=None, light=None, edge=9, **kw):
        c, lt = main or "orange", light or "white"
        jt = [Joint("body", None, None, 0, -110, 2)]
        jt.append(Joint("tail", Cut().paper(blob((14, -22), (-70, -92), (-104, -70), (-74, 0), (-104, 70), (-70, 92), (14, 22)), tint(c, -.15)), "body", -128, 0, 1))
        jt.append(Joint("fin_top", Cut().paper(blob((-60, 10), (-30, -66), (40, -40), (56, 10)), tint(c, -.15)), "body", 0, -84, 1))
        b = Cut().paper(blob((-150, 0), (-80, -72), (20, -100), (120, -62), (158, 0), (120, 62), (20, 100), (-80, 72)), c)
        b.paper(blob((44, -92), (76, -84), (70, 84), (38, 94), (54, 0)), lt, lift=.5)
        for x, y in ((-60, -24), (-20, -46), (-20, 0), (-60, 22), (-20, 46)):
            b.ink(curve((x, y - 15), (x - 13, y), (x, y + 15)), tint(c, -.22), 5)
        jt.append(Joint("trunk", b, "body", 0, 0, 2))
        jt.append(Joint("fin", Cut().paper(blob((10, -18), (-70, -10), (-84, 40), (-10, 30)), tint(c, -.15)), "body", 6, 24, 3))
        f = Face(((102, -18),), (24, 27), 12, (134, 26), .4, -38, tint(c, -.35), 34, c)
        jt += f.joints(4, "body")
        super().__init__(jt, 220, f, edge, 420)

    def pose(self, st):
        p = super().pose(st)
        p.set("tail", kx=.72 + .28 * math.sin(st.t * 9), deg=8 * math.sin(st.t * 9))
        p.set("fin", deg=20 * math.sin(st.t * 5))
        p.set("body", dy=8 * math.sin(st.t * 2.2), deg=3 * math.sin(st.t * 1.7))
        return p


class Bug(Puppet):
    """ant, bee, butterfly, grasshopper, ladybird"""

    def __init__(self, kind="ant", main=None, light=None, edge=8, **kw):
        c = main or dict(ant="brick", bee="yellow", butterfly="purple", grasshopper="leaf", ladybird="red")[kind]
        self.kind = kind
        jt = [Joint("body", None, None, 0, -120, 2)]
        for i, x in enumerate((-60, -10, 40)):
            for n, z in (("a", 1), ("b", 3)):
                k = 1.9 if kind == "grasshopper" and i == 0 else 1
                if kind != "butterfly":
                    jt.append(Joint("leg%d%s" % (i, n), Cut().paper(ribbon(curve((0, 0), (-16 * k, 34), (8, 74), (22, 116)), 13, 9), tint(c, -.3) if kind not in ("bee", "ladybird") else "ink"), "body", x + (8 if n == "a" else 0), 6, z))
        b = Cut()
        if kind == "ant":
            b.paper(ellipse(-104, 0, 74, 52), c).paper(ellipse(-10, 6, 44, 30), c)
        elif kind == "bee":
            b.paper(P((-128, -10), (-168, 6), (-128, 20)), "ink").paper(ellipse(-50, 0, 92, 62), c)
            for x in (-96, -44, 6):
                b.fill(rect(x, -70, 24, 140), "ink")
        elif kind == "butterfly":
            b.paper(ribbon(P((-30, 60), (26, -50)), 26, 32), "chocolate")
        elif kind == "ladybird":
            b.paper(blob((-140, 30), (-126, -40), (-50, -84), (30, -60), (52, 30)), c).ink(P((-60, -84), (-40, 30)), "ink", 6)
            for x, y in ((-100, -14), (-70, -48), (-14, -36), (0, 6), (-60, 6)):
                b.fill(circle(x, y, 11), "ink")
        else:
            b.paper(blob((-190, 6), (-110, -32), (20, -34), (50, 0), (0, 28), (-100, 26)), c).paper(blob((-200, -8), (-90, -44), (10, -34), (-60, -4)), tint(c, .25), lift=.6)
        jt.append(Joint("trunk", b, "body", 0, 0, 2))
        if kind in ("bee", "butterfly"):
            if kind == "bee":
                wg = Cut().paper(blob((0, 10), (-56, -60), (-40, -140), (16, -146), (34, -60)), "white")
            else:
                wg = Cut().paper(blob((0, 6), (-120, -50), (-170, -150), (-90, -190), (0, -110)), c).paper(blob((0, 0), (-100, 30), (-110, 100), (-46, 116), (0, 40)), tint(c, .25))
                wg.paper(circle(-104, -122, 26), "marigold", lift=.5).paper(circle(-66, 66, 16), "pink", lift=.5)
            jt.append(Joint("wing", wg, "body", -30 if kind == "bee" else 0, -40 if kind == "bee" else 0, 3))
            jt.append(Joint("wing2", Cut().add(wg), "body", -12 if kind == "bee" else 10, -44 if kind == "bee" else 0, 1))
        jt.append(Joint("head", None, "body", 78 if kind != "butterfly" else 34, -20 if kind != "butterfly" else -70, 4))
        h = Cut()
        for a in (-18, 16):
            h.paper(turn(ribbon(curve((0, -40), (10, -80), (34, -104)), 8, 6), a, 0, -30), "ink").paper(turn(circle(36, -108, 10), a, 0, -30), "ink", lift=.4)
        h.paper(ellipse(6, -6, 58, 54), c if kind not in ("bee", "butterfly", "ladybird") else ("#3A322F" if kind != "butterfly" else "brown"))
        jt.append(Joint("skull", h, "head", 0, 0, 4))
        f = Face(((-10, -14), (34, -14)), (19, 22), 10, (14, 20), .45, -30, None, 24, c)
        jt += f.joints(5, "head")
        super().__init__(jt, 250, f, edge, 360)
        self.hands = {"right": "skull", "left": "skull", "mouth": "skull"}

    def pose(self, st):
        p = super().pose(st)
        t = st.t
        if self.kind in ("bee", "butterfly"):
            f = math.sin(t * (30 if self.kind == "bee" else 8))
            p.set("wing", kx=.62 + .38 * f if self.kind == "butterfly" else 1, deg=18 * f if self.kind == "bee" else 0)
            p.set("wing2", kx=-(.62 + .38 * f) if self.kind == "butterfly" else 1, deg=-18 * f if self.kind == "bee" else 0)
            p.set("body", dy=12 * math.sin(t * 4))
        if st.walk or self.kind == "ant" and st.walk:
            for i in range(3):
                p.set("leg%da" % i, deg=18 * math.sin(st.walk_phase * 1.6 + i * 2))
                p.set("leg%db" % i, deg=18 * math.sin(st.walk_phase * 1.6 + i * 2 + 3))
        p.set("head", deg=4 * math.sin(t * 2) + st.head_tilt)
        return p


# ---------------------------------------------------------------- who is who

PEOPLE = dict(
    ghost=dict(hair="ghost", wear="gown", top="#DAD6CE", bottom="#DAD6CE", skin="#AEB4B0"),
    dadi=dict(hair="ghoonghat", hat_color="#E9E4D8", wear="saree", top="#E9E4D8", bottom="#8C9A8E", old=True, bindi=True, hair_color="ash"),
    churail=dict(hair="ghost", wear="saree", top="#A3182A", bottom="#7E1220", skin="#AEB4B0"),
    dulhan=dict(hair="ghoonghat", hat_color="#B01C2E", wear="saree", top="#B01C2E", bottom="#8A1424", skin="#B7ADA2", bindi=True, earrings=True, lipstick=True),
    man=dict(), boy=dict(kid=True, hair="spiky", wear="tshirt", top="teal", bottom="navy"), girl=dict(kid=True, hair="bob", wear="dress", top="rose", bottom="rose"),
    woman=dict(hair="long", wear="kurta", top="rose", bottom="plum", bindi=True, earrings=True, lipstick=True),
    mother=dict(hair="bun", wear="saree", top="marigold", bottom="rose", bindi=True, earrings=True, lipstick=True),
    father=dict(hair="side", wear="shirt", top="sky", bottom="slate", moustache=True, glasses=True),
    grandfather=dict(hair="grey_sides", wear="kurta", top="cream", bottom="cream", old=True, moustache=True, glasses=True, hair_color="ash"),
    grandmother=dict(hair="bun", wear="saree", top="white", bottom="mint", old=True, bindi=True, glasses=True, hair_color="ash"),
    farmer=dict(hair="turban", hat_color="red", wear="kurta", top="white", bottom="cream", moustache=True), king=dict(hair="crown", wear="robe", top="purple", beard=True, moustache=True, big=1.12),
    queen=dict(hair="long", wear="saree", top="purple", bottom="red", bindi=True, earrings=True, lipstick=True), student=dict(kid=True, hair="side", wear="uniform", top="white", bottom="slate"),
    schoolgirl=dict(kid=True, hair="bob", wear="uniform", top="white", bottom="navy"), boss=dict(hair="side", wear="suit", top="slate", bottom="slate", big=1.15, glasses=True),
    office_worker=dict(hair="short", wear="shirt", top="sky", bottom="slate", badge="ID"), engineer=dict(hair="curly", wear="hoodie", top="plum", bottom="navy", glasses=True),
    teacher=dict(hair="bun", wear="saree", top="teal", bottom="marigold", glasses=True, bindi=True), doctor=dict(hair="side", wear="coat", top="white", bottom="slate", tie="teal"),
    police=dict(hair="cap", hat_color="#7A6640", wear="shirt", top="#B79A5B", bottom="#8E7443", moustache=True, big=1.1), chaiwala=dict(hair="short", wear="vest", top="white", bottom="blue", moustache=True),
    shopkeeper=dict(hair="grey_sides", wear="kurta", top="mint", bottom="white", moustache=True, big=1.16), delivery=dict(hair="helmet", hat_color="tomato", wear="tshirt", top="tomato", bottom="slate"),
    pirate=dict(hair="pirate", hat_color="#23252D", hair_color="#4A2E1F", wear="coat", top="#274C86", bottom="#5B4636", tie="red", beard=True, moustache=True),
    pilot=dict(hair="pilot", hat_color="navy", wear="suit", top="navy", bottom="navy", tie="ink"), astronaut=dict(hair="astronaut", wear="space", top="#F1F3F5", bottom="#F1F3F5", shoes="slate", big=1.12),
    knight=dict(hair="knight", hat_color="#A9B4BE", wear="armor", top="#A9B4BE", bottom="#7F8B97", shoes="slate", big=1.1), soldier=dict(hair="soldier", hat_color="#5C6B45", wear="uniform", top="#76865A", bottom="#5C6B45", tie="ink"),
    caveman=dict(hair="wild", hair_color="#5A3A24", beard=True, wear="fur", top="#C08A4E", bottom="skin", shoes="skin"), scientist=dict(hair="wild", hair_color="ash", wear="coat", top="white", bottom="slate", glasses=True, moustache=True, tie="purple"),
    chef=dict(hair="chef", wear="apron", top="#E9EDF0", bottom="slate", moustache=True), thief=dict(hair="beanie", hat_color="ink", wear="tshirt", top="white", pattern="stripes:44", pattern_color="ink", bottom="ink"),
    gentleman=dict(hair="tophat", hat_color="ink", wear="suit", top="#3A3340", bottom="slate", moustache=True), graduate=dict(hair="graduate", hat_color="ink", wear="robe", top="ink", bottom="ink"),
    wizard=dict(hair="wizard", hat_color="purple", hair_color="ash", wear="robe", top="purple", beard="ash", moustache=True), cowboy=dict(hair="cowboy", hat_color="#9A6A3C", wear="shirt", top="tomato", bottom="blue"),
    pharaoh=dict(hair="pharaoh", wear="robe", top="#F3E6C2", bottom="gold", shoes="gold"), worker=dict(hair="hardhat", hat_color="yellow", wear="vest", top="orange", bottom="blue"),
    station_master=dict(hair="cap", hat_color="navy", wear="suit", top="white", bottom="white", tie="ink", moustache=True),
    stickman=dict(hair="bald", wear="stick", top="ink"), stickwoman=dict(hair="long", wear="stick", top="ink"), stickboy=dict(kid=True, hair="spiky", wear="stick", top="ink"),
    stickgirl=dict(kid=True, hair="bob", wear="stick", top="ink"), stickboss=dict(hair="side", wear="stick", top="ink", tie="red", glasses=True),
    grandpa=None, grandma=None,
)
PEOPLE["grandpa"], PEOPLE["grandma"] = PEOPLE["grandfather"], PEOPLE["grandmother"]
BUGS = ("ant", "bee", "butterfly", "grasshopper", "ladybird")


def kind(name):
    """The function that makes this character, or None if there is no such character."""
    k = name.lower().replace(" ", "_")
    if k in PEOPLE or k == "person":
        def person(**look):
            return Person(**{**(PEOPLE.get(k) or {}), **look})
        person.__signature__ = inspect.signature(Person.__init__)
        return person
    if k in ("owl", "frog"):
        def small(stands=False, **look):
            if stands or "wear" in look or "top" in look:
                return Person(head=k, **look)
            return (Owl if k == "owl" else Frog)(**look)
        small.__signature__ = inspect.signature((Owl if k == "owl" else Frog).__init__)
        return small
    if k in ANIMALS:
        def animal(stands=False, **look):
            if stands or "wear" in look or "top" in look:
                return Person(head=k, **look)
            return Beast(k, **look)
        animal.__signature__ = inspect.signature(Person.__init__)
        return animal
    for group, cls in ((BIRDS, Bird), (BUGS, Bug)):
        if k in group:
            return lambda cls=cls, **look: cls(k, **look)
    return {"tortoise": Tortoise, "turtle": Tortoise, "crocodile": Croc, "croc": Croc, "snake": Snake, "fish": Fish}.get(k)


def make(name, **look):
    fn = kind(name)
    return fn(**look) if fn else None


def names():
    return dict(people=sorted(PEOPLE), animals=sorted(set(ANIMALS)) + ["tortoise", "crocodile", "snake", "fish"], birds=sorted(BIRDS), bugs=list(BUGS))
