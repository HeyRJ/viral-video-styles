"""Things: props and pieces of scenery. Standing things have their base at (0, 0); things you hold or that fly are centred."""
import math

import numpy as np

from .faces import ribbon, ring
from .paper import (Cut, P, blob, circle, curve, ellipse, rect, rrect, scallop, shift, star, tint, turn)

PROPS = {}


def prop(tall, center=False, names=()):
    """Register a prop: tall = its height in units."""
    def deco(fn):
        for n in (fn.__name__.strip("_"),) + tuple(names):
            PROPS[n] = (fn, tall, center)
        return fn
    return deco


# ------------------------------------------------ nature

@prop(900)
def tree(c="leaf", trunk="brown", kind="round", fruit=None):
    t = Cut()
    if kind == "pine":
        t.paper(P((-26, 0), (26, 0), (20, -260), (-20, -260)), trunk)
        for i, (w, y) in enumerate(((230, -160), (190, -340), (145, -510), (95, -660))):
            pts = [(-w, y)] + [(-w + (k + .5) * w * 2 / 6, y + (26 if k % 2 else 0)) for k in range(6)] + [(w, y), (0, y - 260)]
            t.paper(P(*pts), tint(c, (-.22, -.08, .04, .14)[i]))
        return t
    if kind == "palm":
        t.paper(ribbon(curve((-20, 0), (16, -260), (-6, -520), (40, -720)), 54, 30), trunk)
        for y in range(-60, -700, -70):
            t.ink(curve((-24 + 0, y), (4, y + 10), (30, y)), tint(trunk, -.25), 5, .7)
        for a in (-165, -140, -112, -70, -38, -12, 14, 192):
            t.paper(turn(blob((0, -16), (130, -52), (270, 0), (330, 80), (230, 44), (120, 26), (0, 18)), a, 0, 0) + (40, -720), tint(c, (a % 5) * .06 - .14))
        for x, y in ((14, -690), (58, -684), (38, -664)):
            t.paper(circle(x, y, 26), "chocolate")
        return t
    if kind == "bare":
        t.paper(blob((-50, 0), (50, 0), (30, -200), (34, -420), (-24, -420), (-24, -200)), trunk)
        for p, w in ((((0, -300), (-120, -460), (-230, -540)), 34), (((6, -360), (100, -520), (210, -600)), 34), (((0, -400), (-30, -620), (-90, -780)), 34),
                     (((10, -420), (50, -640), (40, -820)), 30), (((-110, -450), (-130, -580), (-190, -660)), 20), (((90, -500), (150, -640), (130, -720)), 20)):
            t.paper(ribbon(curve(*p), w, 9), trunk, lift=.5)
        return t
    t.paper(blob((-64, 0), (-34, -60), (-30, -300), (-40, -420), (44, -420), (32, -300), (38, -60), (70, 0)), trunk)
    t.paper(ribbon(curve((0, -300), (-70, -400), (-140, -470)), 32, 18), trunk, lift=.5).paper(ribbon(curve((6, -330), (90, -430), (150, -500)), 30, 16), trunk, lift=.5)
    for i, (x, y, r) in enumerate(((-170, -520, 150), (170, -540, 150), (0, -470, 150), (-90, -680, 160), (100, -700, 155), (0, -790, 120))):
        t.paper(scallop(x, y, r, r * .88, 9, .08, i), tint(c, (-.20, -.14, -.05, .02, .08, .17)[i]))
    if fruit:
        for x, y in ((-190, -480), (-80, -430), (60, -450), (180, -500), (-120, -640), (90, -640), (0, -560), (150, -680), (-30, -760)):
            t.paper(circle(x, y, 22), fruit, lift=.7)
    return t


@prop(260)
def bush(c="leaf", flowers=None):
    t = Cut()
    for i, (x, y, r) in enumerate(((-130, -80, 90), (130, -84, 92), (0, -120, 118))):
        t.paper(scallop(x, y, r, r * .85, 8, .09, i), tint(c, (-.16, -.08, .08)[i]))
    t.paper(blob((-210, 0), (-180, -50), (180, -50), (210, 0)), tint(c, -.2), lift=.3)
    if flowers:
        for x, y in ((-140, -100), (-60, -150), (30, -110), (90, -160), (150, -90), (-10, -190)):
            t.paper(scallop(x, y, 20, 20, 5, .2), flowers, lift=.5).paper(circle(x, y, 7), "lemon", lift=.3)
    return t


@prop(300)
def flower(c="rose", middle="marigold"):
    t = Cut().paper(ribbon(curve((0, 0), (10, -110), (0, -200)), 14), "green")
    t.paper(blob((4, -80), (60, -130), (100, -120), (60, -80)), "leaf").paper(blob((4, -60), (-60, -100), (-96, -84), (-54, -52)), "leaf")
    for a in range(0, 360, 60):
        t.paper(turn(ellipse(0, -254, 30, 48), a, 0, -210), c, lift=.6)
    return t.paper(circle(0, -210, 28), middle)


@prop(170, names=("rock",))
def stone(c="grey"):
    return Cut().paper(blob((-130, 0), (-140, -60), (-80, -130), (10, -160), (100, -120), (140, -50), (130, 0)), c).paper(
        blob((-80, -120), (6, -152), (60, -128), (-20, -96)), tint(c, .25), lift=.4)


@prop(60, center=True)
def pebble(c="grey"):
    return Cut().paper(blob((-34, 4), (-24, -22), (8, -28), (34, -8), (28, 20), (-10, 26)), c).fill(ellipse(-4, -12, 12, 6), "white", .35)


@prop(240, names=("grapes",))
def _grapes(c="purple"):
    t = Cut().paper(ribbon(curve((0, 0), (6, 40)), 12), "brown")
    rows = ((-66, -22, 22, 66), (-44, 0, 44), (-22, 22), (0,))
    for j, r in enumerate(rows):
        for i, x in enumerate(r):
            t.paper(circle(x, 78 + j * 42, 28), tint(c, ((i + j) % 3) * .10 - .08), lift=.7).fill(circle(x - 8, 70 + j * 42, 6), "white", .5)
    return t.paper(blob((0, 24), (50, -20), (110, 4), (90, 44), (40, 56)), "leaf")


@prop(150, center=True)
def mango(c="marigold"):
    return Cut().paper(blob((-20, -66), (40, -54), (66, 0), (30, 58), (-30, 66), (-62, 20), (-50, -40)), c).fill(ellipse(22, -18, 22, 30), "tomato", .35).paper(
        blob((-14, -60), (20, -96), (64, -92), (30, -62)), "leaf", lift=.6)


@prop(150, center=True)
def apple(c="red"):
    return Cut().paper(ribbon(curve((0, -40), (8, -76)), 12), "brown").paper(blob((0, -46), (44, -60), (68, -14), (46, 48), (0, 58), (-46, 48), (-68, -14), (-44, -60)), c).fill(
        ellipse(-30, -16, 10, 20, 20), "white", .4).paper(blob((6, -60), (40, -92), (66, -80), (36, -58)), "leaf", lift=.6)


@prop(360, center=True)
def sun(c="yellow", rays=True, face=False):
    t = Cut()
    if rays:
        for a in range(0, 360, 24):
            t.paper(turn(P((-20, -118), (20, -118), (0, -186)), a), "marigold" if a % 48 else "orange", lift=.7)
    t.paper(circle(0, 0, 122), c)
    return t


@prop(300, center=True)
def moon(c="lemon"):
    a = ellipse(0, 0, 140, 140, 0, 60, 300)
    b = ellipse(64, 0, 116, 122, 0, 292, 68)
    return Cut().paper(np.concatenate([a, b]), c)


@prop(200, center=True)
def cloud(c="white"):
    return Cut().paper(blob((-210, 50), (-226, 4), (-170, -34), (-120, -30), (-86, -86), (-10, -98), (46, -56), (104, -72), (160, -30), (214, -16), (222, 36), (190, 56)), c)


@prop(130, center=True)
def star_(c="yellow"):
    return Cut().paper(star(0, 0, 64, 5, .48), c)


@prop(130, center=True)
def heart(c="red"):
    return Cut().paper(blob((0, 58), (-54, 8), (-62, -30), (-34, -58), (0, -34), (34, -58), (62, -30), (54, 8)), c)


@prop(110, center=True)
def drop(c="sky"):
    return Cut().paper(blob((0, -56), (30, -6), (34, 26), (0, 52), (-34, 26), (-30, -6)), c).fill(ellipse(-12, 16, 6, 13, 20), "white", .6)


@prop(150, center=True)
def fire(c="tomato"):
    return Cut().paper(blob((0, -90), (30, -40), (58, -56), (66, 20), (36, 66), (-36, 66), (-66, 20), (-50, -30), (-24, -20)), c).paper(
        blob((0, -30), (28, 14), (24, 54), (-24, 54), (-30, 14)), "marigold", lift=.6).paper(blob((0, 10), (12, 34), (0, 54), (-12, 34)), "lemon", lift=.4)


# ------------------------------------------------ kitchen and home

@prop(430)
def pot(c="brick", water=None, band="sand", cutaway=False):
    """A clay matka. water = 0..1 shows how full it is, through a cut-away."""
    t = Cut()
    body = blob((-86, -330), (-170, -270), (-206, -160), (-160, -44), (-70, 0), (70, 0), (160, -44), (206, -160), (170, -270), (86, -330))
    t.paper(blob((-104, -346), (-80, -392), (80, -392), (104, -346), (84, -318), (-84, -318)), tint(c, -.12))
    t.paper(body, c)
    if water is not None or cutaway:
        ins = body * (.84, .82) + (0, -30)
        t.paper(ins, tint(c, -.52), lift=.2)
        lv = float(water or 0)
        if lv > 0:
            y0, y1 = ins[:, 1].min() + 6, ins[:, 1].max()
            top = y1 - (y1 - y0) * lv
            q = np.array([p if p[1] > top else (p[0], top) for p in ins], np.float32)
            t.paper(q, "sky", lift=.2).ink(P((q[q[:, 1] <= top + 2][:, 0].min() + 8, top + 3), (q[q[:, 1] <= top + 2][:, 0].max() - 8, top + 3)), "white", 7, .8)
        rim = np.concatenate([body, body[:1], ins[:1], ins[::-1]])
        t.paper(rim, c, cut=0, lift=.5)
    else:
        t.paper(blob((-200, -190), (0, -170), (200, -190), (204, -150), (0, -128), (-204, -150)), band, "scribble:14", on=tint(c, -.1), lift=.4)
        t.fill(ellipse(-96, -236, 20, 44, 28), "white", .22)
    t.paper(blob((-108, -388), (0, -402), (108, -388), (96, -362), (0, -354), (-96, -362)), tint(c, .12), lift=.7)
    return t


@prop(220, center=True, names=("water_glass",))
def glass(c="sky", level=.8):
    t = Cut().paper(P((-62, -100), (62, -100), (48, 100), (-48, 100)), "#E4F1F4")
    y = 92 - 184 * level
    w = 48 + 14 * (92 - y) / 192
    return t.paper(P((-w + 5, y), (w - 5, y), (43, 92), (-43, 92)), c, lift=.3).fill(P((-44, -88), (-32, -88), (-28, 84), (-36, 84)), "white", .6)


@prop(300, center=True)
def bottle(c="sky", label=None, cap="blue"):
    t = Cut().paper(rrect(-24, -150, 48, 40, 8), cap).paper(blob((-22, -112), (22, -112), (30, -80), (56, -50), (58, 130), (40, 148), (-40, 148), (-58, 130), (-56, -50), (-30, -80)), tint(c, .35))
    t.fill(blob((-52, -34), (52, -34), (54, 128), (38, 144), (-38, 144), (-54, 128)), c, .75)
    t.paper(rect(-58, -6, 116, 74), "white", lift=.4)
    if label:
        t.text(label, 0, 30, 96 / max(2.4, len(label) * .62), "navy")
    return t.fill(P((-42, -40), (-32, -40), (-32, 120), (-42, 120)), "white", .5)


@prop(130, center=True, names=("tea", "chai"))
def cup(c="brick", drink="#C58B55", steam=True):
    t = Cut()
    if steam:
        for x in (-16, 14):
            t.paper(ribbon(curve((x, -58), (x + 10, -84), (x - 6, -108), (x + 8, -134)), 9, 5), "white", lift=.4)
    t.paper(P((-52, -50), (52, -50), (36, 60), (-36, 60)), c).paper(ellipse(0, -50, 52, 13), tint(c, .15), lift=.3).fill(ellipse(0, -50, 43, 9), drink)
    return t


@prop(140, center=True)
def plate(food="roti"):
    t = Cut().paper(ellipse(0, 10, 150, 54), "ash").paper(ellipse(0, 4, 122, 40), "white", lift=.4)
    if food == "roti":
        t.paper(ellipse(-20, -6, 78, 26), "sand").fill(ellipse(-40, -8, 12, 4), "brown", .5).fill(ellipse(0, -2, 9, 3), "brown", .5).paper(ellipse(66, -2, 32, 16), "marigold")
    elif food:
        t.paper(blob((-70, 0), (-40, -50), (30, -56), (70, 0), (0, 16)), food)
    return t


@prop(360)
def table(c="mud", w=460):
    return Cut().paper(rect(-w / 2 + 26, -210, 36, 210), tint(c, -.2)).paper(rect(w / 2 - 62, -210, 36, 210), tint(c, -.2)).paper(rect(-w / 2, -250, w, 46), c, "wood")


@prop(420)
def chair(c="mud"):
    return Cut().paper(rect(-96, -420, 28, 420), tint(c, -.15)).paper(rect(-90, -400, 24, 190), c).paper(rrect(-110, -400, 40, 180, 8), c, "wood").paper(rect(70, -200, 26, 200), tint(c, -.15)).paper(
        rect(-110, -216, 220, 36), c, "wood")


@prop(300)
def bed(c="teal"):
    return Cut().paper(rect(-330, -290, 40, 290), "brown", "wood").paper(rect(300, -180, 36, 180), "brown", "wood").paper(rrect(-300, -140, 610, 80, 14), "white").paper(
        rrect(-280, -196, 150, 66, 24), "lemon").paper(blob((-130, -176), (300, -160), (308, -52), (-140, -52)), c, "checks:50", on=tint(c, .3))


@prop(330, center=True)
def clock(h=10, m=10, c="red"):
    t = Cut().paper(circle(0, 0, 160), c).paper(circle(0, 0, 134), "white")
    for i in range(12):
        t.fill(turn(rect(-5, -122, 10, 22 if i % 3 else 32), i * 30), "ink")
    t.paper(turn(ribbon(P((0, 14), (0, -66)), 18), h * 30 + m * .5), "ink", lift=.5).paper(turn(ribbon(P((0, 18), (0, -104)), 12), m * 6), "ink", lift=.6)
    return t.paper(circle(0, 0, 13), c, lift=.4)


@prop(230, center=True, names=("idea",))
def bulb(on=True):
    c = "yellow" if on else "ash"
    t = Cut()
    if on:
        for a in range(-100, 101, 40):
            t.paper(turn(ribbon(P((0, -132), (0, -170)), 13), a, 0, -30), "marigold", lift=.5)
    t.paper(blob((0, -120), (74, -94), (90, -22), (46, 38), (40, 66), (-40, 66), (-46, 38), (-90, -22), (-74, -94)), c)
    t.ink(curve((-22, 60), (-20, 6), (-34, -26), (0, -6), (34, -26), (20, 6), (22, 60)), "orange", 7)
    for i in range(3):
        t.paper(rrect(-36 + i * 4, 62 + i * 20, 72 - i * 8, 18, 8), "slate", lift=.4)
    return t


@prop(560)
def door(c="teal"):
    return Cut().paper(rect(-160, -560, 320, 560), tint(c, -.35)).paper(rect(-136, -536, 272, 536), c, "wood").paper(rect(-104, -496, 208, 190), tint(c, .15), lift=.5).paper(
        rect(-104, -260, 208, 210), tint(c, .15), lift=.5).paper(circle(104, -270, 15), "gold")


# ------------------------------------------------ gadgets, money, work

@prop(330, center=True, names=("mobile",))
def phone(screen="sky", text=None, c="black", icon=None, back=False):
    t = Cut().paper(rrect(-82, -160, 164, 320, 26), c)
    if back:
        return t.paper(rrect(-60, -138, 54, 70, 16), "slate", lift=.5).paper(circle(-33, -120, 14), "ink", lift=.4).paper(circle(-33, -88, 14), "ink", lift=.4)
    t.paper(rrect(-70, -140, 140, 280, 16), screen, lift=.3).fill(rrect(-22, -136, 44, 10, 5), c)
    if text:
        for i, line in enumerate(str(text).split("\n")):
            n = len(str(text).split("\n"))
            t.text(line, 0, (i - (n - 1) / 2) * 46, 120 / max(2.6, len(line) * .56), "ink" if sum(_rgb(screen)) > 330 else "white")
    return t


def _rgb(c):
    from .paper import color
    return [float(v) for v in color(c)]


@prop(300, center=True)
def laptop(screen="sky", text=None):
    t = Cut().paper(rrect(-190, -170, 380, 246, 16), "slate").paper(rrect(-172, -152, 344, 210, 8), screen, lift=.3).paper(P((-196, 76), (196, 76), (236, 122), (-236, 122)), "ash")
    t.fill(P((-160, 84), (160, 84), (174, 102), (-174, 102)), "slate", .6)
    if text:
        lines = str(text).split("\n")
        for i, line in enumerate(lines):
            t.text(line, 0, -48 + (i - (len(lines) - 1) / 2) * 56, 300 / max(4.6, len(line) * .56), "ink" if sum(_rgb(screen)) > 330 else "white")
    return t


@prop(260, center=True)
def book(c="red", text=None):
    t = Cut().paper(rect(-92, -122, 196, 250), "white").paper(rrect(-104, -130, 196, 250, 8), c).fill(rect(-84, -130, 8, 250), tint(c, -.3))
    t.paper(rect(-54, -88, 122, 70), "cream", lift=.4)
    if text:
        t.text(text, 7, -54, 150 / max(3, len(text) * .62), "ink")
    return t


@prop(120, center=True)
def money(text="₹500", c="mint"):
    return Cut().paper(rect(-120, -56, 240, 112), c).ink(np.concatenate([rect(-108, -44, 216, 88), rect(-108, -44, 1, 1)[:1]]), tint(c, -.4), 5).paper(circle(-58, 0, 30), tint(c, .4), lift=.3).text(
        text, 38, 0, 52, tint(c, -.65))


@prop(120, center=True)
def coin(text="₹"):
    return Cut().paper(circle(0, 0, 60), "gold").paper(circle(0, 0, 46), "marigold", lift=.4).text(text, 0, 0, 66, "chocolate")


@prop(330)
def money_bag(text="₹"):
    return Cut().paper(blob((-60, -240), (-90, -310), (-30, -290), (0, -326), (30, -290), (90, -310), (60, -240)), "mud").paper(
        blob((-56, -240), (56, -240), (150, -130), (140, -20), (60, 0), (-60, 0), (-140, -20), (-150, -130)), "dust").paper(rrect(-70, -262, 140, 30, 12), "red", lift=.6).text(text, 0, -110, 150, "chocolate")


@prop(240)
def box(c="kraft", text=None, tape="sand"):
    t = Cut().paper(rect(-140, -230, 280, 230), c).paper(rect(-26, -230, 52, 230), tape, lift=.3).paper(P((-140, -230), (140, -230), (118, -262), (-118, -262)), tint(c, .16), lift=.3)
    if text:
        t.paper(rect(-110, -150, 220, 84), "white", lift=.5).text(text, 0, -108, 250 / max(4, len(text) * .6), "ink")
    return t


@prop(260)
def gift(c="red", ribbon_c="yellow"):
    return Cut().paper(rect(-116, -190, 232, 190), c, "dots:40", on=tint(c, .35)).paper(rect(-130, -232, 260, 52), tint(c, -.1)).paper(rect(-20, -232, 40, 232), ribbon_c, lift=.5).paper(
        blob((0, -232), (-70, -300), (-104, -262), (-50, -230)), ribbon_c).paper(blob((0, -232), (70, -300), (104, -262), (50, -230)), ribbon_c)


@prop(330)
def trophy(c="gold", text="1"):
    t = Cut()
    for s in (-1, 1):
        t.paper(ribbon(curve((s * 90, -290), (s * 160, -270), (s * 130, -190), (s * 70, -170)), 22), tint(c, -.15))
    return t.paper(rect(-20, -140, 40, 80), tint(c, -.2)).paper(blob((-104, -320), (104, -320), (92, -210), (30, -128), (-30, -128), (-92, -210)), c).paper(rect(-84, -66, 168, 66), "chocolate").text(text, 0, -236, 90, "chocolate")


@prop(170, center=True)
def letter(c="white", seal="red"):
    return Cut().paper(rect(-130, -80, 260, 160), c).paper(P((-130, -80), (130, -80), (0, 26)), tint(c, -.06), lift=.8).paper(circle(0, 20, 22), seal, lift=.6)


@prop(200, center=True)
def key(c="gold"):
    return Cut().paper(ring(-60, 0, 46, 46, 20), c, cut=0).paper(ribbon(P((-18, 0), (110, 0)), 24), c, lift=.2).paper(rect(70, 6, 20, 34), c, lift=.2).paper(rect(98, 6, 18, 26), c, lift=.2)


@prop(230, center=True)
def lock(c="gold", open_=False):
    return Cut().paper(ribbon(curve((-54, -20), (-54, -90), (0, -122), (54, -90), (54, -20 if not open_ else -70)), 24), "slate").paper(rrect(-84, -26, 168, 134, 18), c).paper(circle(0, 28, 17), "ink", lift=.2).paper(
        rect(-7, 30, 14, 44), "ink", lift=.1)


@prop(240, center=True)
def umbrella(c="red"):
    return Cut().paper(ribbon(curve((0, -100), (0, 110), (-26, 128), (-44, 104)), 13), "brown").paper(
        np.concatenate([ellipse(0, -14, 160, 110, 0, 180, 360), P((120, -34), (80, -14), (40, -34), (0, -14), (-40, -34), (-80, -14), (-120, -34))]), c).paper(
        P((-42, -26), (0, -124), (42, -26), (0, -14)), tint(c, .35), lift=.4)


@prop(300, center=True)
def balloon(c="red"):
    return Cut().paper(ribbon(curve((0, 60), (14, 120), (-8, 180)), 6), "white").paper(P((-14, 70), (14, 70), (0, 50)), c).paper(blob((0, -110), (66, -86), (82, -10), (0, 62), (-82, -10), (-66, -86)), c).fill(
        ellipse(-32, -50, 12, 24, 24), "white", .5)


@prop(280, center=True)
def kite(c="rose", c2="yellow"):
    return Cut().paper(ribbon(curve((0, 130), (30, 190), (-20, 240), (20, 300)), 8), c).paper(P((0, -140), (110, 0), (0, 130), (-110, 0)), c).paper(P((0, -140), (110, 0), (0, 0)), c2, lift=.3).paper(P((0, 130), (-110, 0), (0, 0)), c2, lift=.3)


@prop(120, center=True)
def ball(c="red", kind="cricket"):
    t = Cut().paper(circle(0, 0, 58), c)
    if kind == "cricket":
        t.ink(curve((-22, -52), (-8, 0), (-22, 52)), "white", 5).ink(curve((8, -56), (22, 0), (8, 56)), "white", 5)
    return t


@prop(420, center=True)
def bat(c="sand"):
    return Cut().paper(ribbon(P((0, -210), (0, -90)), 26), "red").paper(blob((-38, -92), (38, -92), (46, -50), (46, 190), (0, 212), (-46, 190), (-46, -50)), c, "wood")


@prop(520)
def sign(text="STOP", c="mud", board="cream"):
    lines = str(text).split("\n")
    w = max(300, max(len(x) for x in lines) * 48)
    t = Cut().paper(rect(-18, -330, 36, 330), c, "wood").paper(rect(-w / 2, -520, w, 90 + 90 * len(lines)), board, "wood", on=tint(board, -.08))
    for i, line in enumerate(lines):
        t.text(line, 0, -520 + 90 + i * 90, 80, "ink")
    return t


@prop(260, center=True)
def question(c="red"):
    return Cut().paper(ribbon(curve((-60, -64), (-44, -116), (10, -126), (56, -90), (44, -34), (2, 0), (0, 40)), 40), c).paper(circle(0, 100, 26), c)


@prop(260, center=True)
def exclaim(c="red"):
    return Cut().paper(P((-32, -130), (32, -130), (18, 50), (-18, 50)), c).paper(circle(0, 104, 27), c)


@prop(200, center=True)
def tick(c="green"):
    return Cut().paper(ribbon(P((-80, 4), (-24, 62), (84, -66)), 40), c)


@prop(200, center=True)
def cross(c="red"):
    return Cut().paper(ribbon(P((-66, -66), (66, 66)), 40), c).paper(ribbon(P((-66, 66), (66, -66)), 40), c, lift=.4)


@prop(170, center=True)
def arrow(c="red"):
    return Cut().paper(P((-140, -30), (30, -30), (30, -80), (140, 0), (30, 80), (30, 30), (-140, 30)), c)


@prop(200)
def cursor(c="black"):
    """A mouse pointer; its tip is the point you place."""
    return Cut().paper(P((0, 0), (0, 168), (40, 132), (68, 194), (100, 180), (72, 120), (126, 116)), c)


@prop(280, center=True)
def shades(c="black"):
    return Cut().paper(blob((-140, -30), (-20, -30), (-26, 30), (-80, 46), (-130, 24)), c).paper(blob((140, -30), (20, -30), (26, 30), (80, 46), (130, 24)), c).paper(rect(-30, -26, 60, 14), c)


@prop(330)
def treasure(c="brown"):
    t = Cut().paper(blob((-170, -190), (-170, -280), (-120, -330), (120, -330), (170, -280), (170, -190)), tint(c, -.1), "wood")
    for x in range(-120, 121, 48):
        t.paper(circle(x, -196 - (abs(x) % 5) * 5, 34), "gold", lift=.7)
    return t.paper(rect(-180, -180, 360, 180), c, "wood").paper(rect(-180, -180, 360, 26), "gold").paper(rrect(-32, -196, 64, 76, 10), "gold").paper(circle(0, -152, 12), "ink", lift=.2)


@prop(420)
def net(c="brown"):
    """A rope net to catch someone: put it over them with a higher z."""
    t = Cut()
    inside = lambda x, y: (x / 290) ** 2 + ((y + 6) / 414) ** 2 <= 1 and y <= 0
    for k in range(-7, 8):
        for d in (1, -1):
            q = [(k * 112 + d * y * .8, y) for y in range(-414, 1, 8)]
            q = [v for v in q if inside(*v)]
            if len(q) > 2:
                t.ink(P(*q), c, 8)
    e = np.concatenate([ellipse(0, -6, 290, 410, 0, 180, 360), P((290, 0), (-290, 0))])
    return t.ink(e, tint(c, -.25), 15, closed=True)


@prop(200, center=True)
def rope(c="dust"):
    return Cut().ink(curve((-150, 40), (-90, -30), (-20, 30), (50, -40), (150, 10)), c, 15)


@prop(320, center=True)
def stick(c="brown"):
    return Cut().paper(ribbon(curve((-130, 90), (0, 6), (140, -110)), 26, 18), c)


@prop(330, center=True)
def axe(c="slate"):
    return Cut().paper(ribbon(P((0, 160), (0, -150)), 26), "brown", "wood").paper(blob((-10, -150), (96, -170), (130, -96), (96, -30), (-10, -60)), c)


@prop(260)
def cake(c="pink", candles=3):
    t = Cut()
    for i in range(candles):
        x = (i - (candles - 1) / 2) * 62
        t.paper(rect(x - 8, -262, 16, 62), "sky").paper(blob((x, -304), (x + 13, -274), (x, -262), (x - 13, -274)), "marigold")
    t.paper(rrect(-150, -110, 300, 110, 14), "chocolate").paper(rrect(-118, -206, 236, 100, 14), c)
    return t.paper(blob((-118, -206), (118, -206), (120, -166), (84, -146), (46, -170), (4, -144), (-40, -170), (-82, -148), (-120, -166)), "white", lift=.6)


@prop(300, center=True)
def newspaper(text="NEWS"):
    return Cut().paper(rect(-150, -140, 300, 280), "white", "news:18", on="ash").paper(rect(-134, -126, 268, 70), "white", lift=.2).text(text, 0, -92, 250 / max(4, len(text) * .62), "ink").paper(rect(-134, -40, 120, 100), "ash", lift=.3)


@prop(330)
def tv(text=None, screen="sky"):
    t = Cut().paper(rect(-60, -60, 120, 60), "slate").paper(rrect(-230, -330, 460, 280, 18), "black").paper(rrect(-210, -312, 420, 244, 8), screen, lift=.3)
    return t.text(text, 0, -190, 380 / max(4, len(text) * .6), "ink" if sum(_rgb(screen)) > 330 else "white") if text else t


@prop(260, center=True)
def mic(c="slate"):
    return Cut().paper(rrect(-22, -10, 44, 150, 12), "ink").paper(circle(0, -62, 60), c, "grid:16", on="ash").paper(rrect(-46, -22, 92, 24, 8), "gold", lift=.5)


@prop(240, center=True)
def camera(c="slate"):
    return Cut().paper(rrect(-60, -110, 90, 50, 10), c).paper(rrect(-140, -78, 280, 180, 22), c).paper(circle(0, 12, 72), "ink").paper(circle(0, 12, 48), "sky", lift=.4).fill(circle(-14, -4, 13), "white", .8).paper(circle(106, -48, 13), "red", lift=.4)


@prop(230, center=True)
def medal(text="1", c="gold"):
    return Cut().paper(P((-60, -120), (-16, -120), (22, 6), (-20, 6)), "red").paper(P((60, -120), (16, -120), (-22, 6), (20, 6)), "blue").paper(circle(0, 56, 62), c).paper(circle(0, 56, 46), tint(c, .2), lift=.4).text(text, 0, 56, 66, "chocolate")


@prop(220)
def basket(goods="red"):
    t = Cut()
    if goods:
        for x, y in ((-80, -130), (0, -146), (80, -130), (-40, -160), (42, -164)):
            t.paper(circle(x, y, 44), goods)
    return t.paper(P((-150, -130), (150, -130), (112, 0), (-112, 0)), "sand", "checks:34", on="mud").paper(rrect(-160, -150, 320, 34, 14), "mud")


@prop(130, center=True)
def cheese(c="yellow"):
    return Cut().paper(P((-110, 50), (110, 50), (110, -10), (-60, -62)), c).fill(circle(-10, 14, 14), tint(c, -.2)).fill(circle(50, 26, 10), tint(c, -.2)).fill(circle(58, -6, 8), tint(c, -.2))


@prop(120, center=True)
def bone(c="cream"):
    t = Cut()
    for x in (-84, 84):
        for y in (-20, 20):
            t.paper(circle(x, y, 26), c, lift=.2)
    return t.paper(rrect(-84, -18, 168, 36, 12), c, lift=.2)


@prop(520)
def ladder(c="mud"):
    t = Cut()
    for y in range(-470, -20, 72):
        t.paper(rect(-70, y, 140, 22), c, "wood")
    return t.paper(rect(-84, -520, 24, 520), c, "wood").paper(rect(60, -520, 24, 520), c, "wood")


@prop(230)
def fence(c="mud"):
    t = Cut()
    for x in range(-240, 241, 96):
        t.paper(P((x - 22, 0), (x - 22, -190), (x, -224), (x + 22, -190), (x + 22, 0)), c, "wood")
    return t.paper(rect(-280, -160, 560, 26), tint(c, -.12), "wood").paper(rect(-280, -80, 560, 26), tint(c, -.12), "wood")


# ------------------------------------------------ vehicles

def _wheel(t, x, y, r, c="black"):
    t.paper(circle(x, y, r), c).paper(circle(x, y, r * .52), "ash", lift=.5).paper(circle(x, y, r * .18), "slate", lift=.3)


@prop(480)
def scooter(c="teal", box_c=None, text=None):
    t = Cut()
    if box_c:
        t.paper(rrect(-290, -420, 200, 190, 12), box_c)
        if text:
            t.paper(rect(-274, -360, 168, 74), "white", lift=.4).text(text, -190, -323, 190 / max(3.4, len(text) * .6), "ink")
    t.paper(ribbon(P((150, -60), (110, -390)), 28), "slate")
    _wheel(t, -190, -64, 64)
    _wheel(t, 180, -64, 64)
    t.paper(blob((-280, -120), (-250, -210), (-120, -236), (-40, -210), (-20, -110), (80, -104), (120, -230), (160, -230), (150, -70), (60, -60), (-120, -60), (-200, -140)), c)
    t.paper(blob((-270, -226), (-250, -262), (-90, -262), (-50, -232), (-60, -212), (-250, -210)), "chocolate")
    t.paper(blob((78, -390), (128, -420), (160, -380), (150, -290), (112, -290)), c).paper(circle(154, -344, 20), "lemon", lift=.5)
    t.paper(ribbon(P((108, -400), (52, -424)), 18), "black")
    return t


@prop(560)
def auto(c="green", top="yellow"):
    t = Cut()
    _wheel(t, -190, -62, 62)
    _wheel(t, 250, -58, 58)
    t.paper(blob((-310, -110), (-316, -300), (-280, -500), (-200, -540), (150, -540), (220, -470), (290, -270), (330, -210), (330, -90), (-300, -80)), top)
    t.paper(blob((-312, -250), (-60, -250), (-30, -140), (90, -140), (130, -250), (290, -262), (330, -206), (330, -86), (-300, -80), (-314, -120)), c)
    t.paper(P((-230, -470), (-60, -480), (-40, -262), (-240, -262)), tint("night", .1), lift=.2).paper(P((0, -482), (130, -478), (206, -280), (120, -264), (20, -264)), tint("sky", .3), lift=.2)
    return t.paper(circle(312, -180, 24), "lemon", lift=.5).paper(rect(-300, -112, 620, 18), "black", lift=.3)


@prop(420)
def car(c="red"):
    t = Cut()
    t.paper(blob((-190, -210), (-130, -350), (90, -356), (180, -220)), tint(c, -.1)).paper(P((-150, -222), (-108, -326), (-14, -330), (-14, -222)), tint("sky", .3), lift=.2).paper(
        P((8, -222), (8, -330), (80, -330), (136, -222)), tint("sky", .3), lift=.2)
    t.paper(blob((-330, -90), (-320, -200), (-180, -222), (190, -226), (310, -196), (336, -90)), c).paper(circle(312, -156, 20), "lemon", lift=.5)
    _wheel(t, -190, -66, 66)
    _wheel(t, 196, -66, 66)
    return t


@prop(620)
def bus(c="orange", text="BUS"):
    t = Cut().paper(rrect(-460, -600, 920, 520, 40), c).paper(rect(-460, -250, 920, 34), "white", lift=.3)
    for x in range(-420, 260, 132):
        t.paper(rrect(x, -530, 110, 150, 12), tint("sky", .3), lift=.3)
    t.paper(rrect(290, -530, 140, 370, 12), tint("sky", .15), lift=.3).paper(rect(-300, -350, 420, 76), "white", lift=.4).text(text, -90, -312, 70, "ink")
    _wheel(t, -270, -70, 70)
    _wheel(t, 240, -70, 70)
    return t


@prop(540)
def train(c="blue", coaches=2, engine="red", text="EXPRESS", driver=False):
    """A train that goes to the right. engine=None leaves the engine out. driver=True puts a happy driver in its window."""
    t, W = Cut(), 900
    x = -(coaches * (W + 40) - 40 + (640 if engine else 0)) / 2
    for i in range(coaches):
        if i or engine:
            t.paper(rect(x + W - 10 if engine or i < coaches - 1 else x - 40, -140, 70, 24), "black", cut=0, lift=.2)
        t.paper(rect(x + 30, -130, W - 60, 40), "slate", lift=.2)
        for w in (150, 275, W - 275, W - 150):
            _wheel(t, x + w, -58, 58)
        t.paper(rrect(x, -510, W, 400, 26), c).paper(rect(x, -262, W, 36), "cream", lift=.2).paper(rrect(x - 6, -532, W + 12, 44, 20), tint(c, -.28), lift=.4)
        for j in range(6):
            t.paper(rrect(x + 134 + j * 108, -436, 80, 128, 10), tint("sky", .35), lift=.3).ink(P((x + 134 + j * 108, -372), (x + 214 + j * 108, -372)), tint(c, -.3), 6)
        for d in (22, W - 102):
            t.paper(rrect(x + d, -446, 80, 330, 8), tint(c, -.16), lift=.3).paper(rrect(x + d + 18, -420, 44, 90, 8), tint("sky", .35), lift=.2)
        x += W + 40
    if engine:
        t.paper(rect(x + 20, -130, 560, 40), "slate", lift=.2)
        for w in (120, 240, 380, 500):
            _wheel(t, x + w, -58, 58)
        t.paper(P((x, -510), (x + 440, -510), (x + 540, -400), (x + 606, -270), (x + 612, -112), (x, -112)), engine).paper(rect(x, -262, 604, 36), "cream", lift=.2)
        t.paper(P((x + 330, -470), (x + 428, -470), (x + 510, -376), (x + 552, -300), (x + 330, -300)), tint("sky", .35), lift=.3)
        if driver:
            t.paper(circle(x + 420, -366, 52), "#FFFDF6", lift=.4).paper(blob((x + 366, -386), (x + 374, -424), (x + 420, -436), (x + 466, -424), (x + 474, -386), (x + 494, -378), (x + 420, -384)), "navy", lift=.4)
            for e in (412, 442):
                t.paper(circle(x + e, -366, 6), "ink", cut=0, lift=0)
            t.ink(curve((x + 404, -346), (x + 426, -332), (x + 446, -346)), "#6E1F1E", 6)
        t.paper(circle(x + 566, -190, 26), "lemon", lift=.5).text(text, x + 160, -385, 62, "cream")
    return t


@prop(640)
def last_coach(c="blue", mark=True, lv=True, lamp=False):
    """The back of the last coach of an Indian train, with its big yellow X (mark). lamp=True: the red tail lamp is on."""
    t = Cut()
    for s in (-1, 1):
        t.paper(rrect(s * 150 - 36, -110, 72, 110, 14), "black", lift=.3)
    t.paper(rect(-236, -132, 472, 44), "slate", lift=.4)
    for s in (-1, 1):
        t.paper(circle(s * 150, -112, 36), "ash", lift=.6).paper(circle(s * 150, -112, 18), "slate", lift=.2)
    t.paper(blob((-250, -126), (-262, -470), (-216, -580), (0, -632), (216, -580), (262, -470), (250, -126), (0, -120)), c)
    t.paper(rrect(-82, -524, 164, 400, 8), tint(c, -.18), lift=.4).paper(rrect(-50, -494, 100, 116, 10), tint("sky", .35), lift=.3)
    for s in (-1, 1):
        t.paper(rrect(s * 170 - 46, -494, 92, 116, 10), tint("sky", .35), lift=.3)
    if mark:
        for s in (-1, 1):
            t.paper(ribbon(P((-s * 112, -346), (0, -250), (s * 112, -154)), 40), "yellow", lift=.5)
    if lv:
        t.paper(rrect(132, -252, 100, 72, 8), "yellow", lift=.6).text("LV", 182, -215, 52, "ink")
    t.paper(circle(-186, -216, 27), "slate", lift=.5).paper(circle(-186, -216, 19), "#FF3B30" if lamp else "#8E2A24", lift=.2)
    return t


@prop(660)
def train_front(c="red", text="12301"):
    """An engine that comes straight at us."""
    t = Cut()
    for s in (-1, 1):
        t.paper(rrect(s * 150 - 36, -110, 72, 110, 14), "black", lift=.3)
    t.paper(P((-240, -150), (240, -150), (196, -34), (-196, -34)), "slate", lift=.5)
    for s in (-1, 1):
        t.paper(circle(s * 150, -128, 36), "ash", lift=.6).paper(circle(s * 150, -128, 18), "slate", lift=.2)
    t.paper(blob((-250, -140), (-262, -440), (-206, -600), (0, -650), (206, -600), (262, -440), (250, -140), (0, -132)), c)
    t.paper(P((-196, -430), (-170, -556), (170, -556), (196, -430)), tint("sky", .35), lift=.4).ink(P((0, -556), (0, -430)), tint(c, -.35), 12)
    t.paper(P((-256, -372), (256, -372), (254, -318), (-254, -318)), "yellow", lift=.3)
    t.paper(circle(0, -612, 22), "lemon", lift=.5)
    for s in (-1, 1):
        t.paper(circle(s * 170, -238, 40), "white", lift=.5).paper(circle(s * 170, -238, 27), "lemon", lift=.3)
    return t.paper(rect(-92, -272, 184, 66), "white", lift=.4).text(text, 0, -238, 54, "ink")


@prop(560)
def truck(c="tomato", box_c="cream", text="HORN OK"):
    t = Cut().paper(rect(-430, -140, 860, 34), "slate", lift=.2)
    t.paper(rrect(-440, -540, 560, 420, 14), box_c).paper(rect(-440, -200, 560, 30), c, lift=.2).text(text, -160, -372, 88, c if c != box_c else "ink")
    t.paper(blob((140, -128), (140, -440), (170, -470), (330, -470), (372, -440), (420, -300), (440, -270), (440, -128)), c)
    t.paper(P((196, -430), (322, -430), (376, -300), (196, -300)), tint("sky", .35), lift=.3).paper(circle(424, -190, 20), "lemon", lift=.4)
    for x in (-310, -180, 300):
        _wheel(t, x, -72, 72)
    return t


@prop(400)
def bicycle(c="blue"):
    t = Cut()
    for x in (-170, 170):
        t.paper(ring(x, -110, 110, 110, 16), "black", cut=0).paper(circle(x, -110, 16), "slate")
    for a in (((-170, -110), (-60, -270)), ((-60, -270), (90, -270)), ((-60, -290), (0, -110)), ((0, -110), (110, -300)), ((-170, -110), (0, -110)), ((110, -330), (170, -110))):
        t.paper(ribbon(P(*a), 17), c, lift=.6)
    return t.paper(blob((-110, -310), (-20, -310), (-30, -288), (-90, -284)), "chocolate").paper(ribbon(curve((100, -330), (130, -360), (170, -350)), 15), "black")


@prop(700, center=True)
def rocket(c="white", fin="red"):
    t = Cut().paper(blob((-60, 210), (60, 210), (34, 330), (0, 390), (-34, 330)), "marigold").paper(blob((-32, 210), (32, 210), (0, 320)), "tomato", lift=.5)
    for s in (-1, 1):
        t.paper(blob((s * 80, 60), (s * 180, 180), (s * 170, 250), (s * 80, 210)), fin)
    t.paper(blob((0, -330), (76, -200), (104, 0), (90, 214), (-90, 214), (-104, 0), (-76, -200)), c).paper(blob((0, -332), (74, -204), (-74, -204)), fin, lift=.4)
    return t.paper(circle(0, -80, 52), "slate").paper(circle(0, -80, 38), "sky", lift=.3)


@prop(260, center=True, names=("aeroplane",))
def plane(c="white", tail="red"):
    return Cut().paper(blob((-70, 0), (-10, -150), (40, -150), (60, 0)), tint(c, -.12)).paper(blob((-330, -20), (-290, -60), (180, -66), (300, -20), (300, 26), (180, 60), (-240, 44)), c).paper(
        P((-320, -30), (-360, -160), (-290, -160), (-220, -40)), tail).paper(blob((-80, 10), (-60, 150), (0, 150), (90, 16)), tint(c, -.08)).paper(blob((210, -46), (280, -24), (270, -10), (200, -14)), "sky", lift=.3)


@prop(330)
def boat(c="brown", sail="white"):
    t = Cut()
    if sail:
        t.paper(rect(-8, -330, 16, 250), "chocolate").paper(blob((14, -320), (170, -150), (14, -110)), sail).paper(blob((-14, -290), (-120, -140), (-14, -110)), tint(sail, -.08))
    return t.paper(blob((-230, -96), (230, -96), (170, 0), (-170, 0)), c, "wood")


# ------------------------------------------------ buildings

@prop(560)
def hut(wall="dust", roof="mud", door="chocolate"):
    t = Cut().paper(P((-220, 0), (-210, -290), (210, -290), (220, 0)), wall)
    t.paper(blob((-60, 0), (-60, -180), (0, -206), (60, -180), (60, 0)), door, lift=.3).paper(rect(110, -200, 66, 66), door, lift=.3).ink(P((143, -200), (143, -134)), "sand", 6).ink(P((110, -167), (176, -167)), "sand", 6)
    t.paper(P((-300, -250), (-60, -540), (60, -540), (300, -250), (240, -262), (190, -240), (130, -262), (70, -240), (0, -262), (-70, -240), (-130, -262), (-190, -240), (-240, -262)), roof, "scribble", on=tint(roof, -.25))
    for x in (-170, -120, 90):
        t.ink(curve((x, -60), (x + 14, -74), (x + 28, -60)), "white", 5, .7)
    return t


@prop(640)
def house(wall="lemon", roof="brick", door="teal"):
    t = Cut().paper(rect(150, -620, 60, 160), "brick", "bricks").paper(rect(-250, -390, 500, 390), wall).paper(P((-310, -370), (0, -640), (310, -370)), roof, "bands:34", on=tint(roof, -.2))
    t.paper(rrect(-60, -230, 120, 230, 10), door).paper(circle(34, -110, 9), "gold", lift=.5)
    for x in (-200, 110):
        t.paper(rect(x, -300, 90, 100), "white", lift=.4).paper(rect(x + 10, -290, 70, 80), "sky", lift=.2).ink(P((x + 45, -290), (x + 45, -210)), "white", 8).ink(P((x + 10, -250), (x + 80, -250)), "white", 8)
    return t


@prop(900)
def building(c="peach", floors=6, cols=3, lit=False, sign=None):
    h, w = 140 * floors + 60, 130 * cols + 60
    t = Cut().paper(rect(-w / 2, -h, w, h), c).paper(rect(-w / 2 - 14, -h - 20, w + 28, 40), tint(c, -.2), lift=.5)
    for j in range(floors):
        for i in range(cols):
            x, y = -w / 2 + 48 + i * 130, -h + 50 + j * 140
            on = lit and (i * 7 + j * 5) % 3
            t.paper(rect(x, y, 92, 86), "lemon" if on else tint("sky", .1) if not lit else "navy", lift=.3).ink(P((x + 46, y), (x + 46, y + 86)), "white", 7)
            if (i + j * 2) % 4 == 0:
                t.paper(rect(x + 4, y + 88, 84, 22), tint(c, -.28), lift=.5)
    if sign:
        t.paper(rrect(-w / 2 + 14, -170, w - 28, 96, 8), "red").text(sign, 0, -122, (w - 60) / max(3.2, len(sign) * .60), "white")
    return t


@prop(620)
def shop(c="cream", awning="red", sign="SHOP", goods="marigold"):
    t = Cut().paper(rect(-280, -560, 560, 560), c).paper(rect(-240, -360, 480, 230), "chocolate", lift=.2)
    for i, x in enumerate(range(-200, 220, 80)):
        t.paper(circle(x, -190, 36), (goods, "red", "leaf", "purple", "orange", "yellow")[i % 6], lift=.6).paper(circle(x + 34, -240, 30), ("leaf", goods, "rose")[i % 3], lift=.6)
    t.paper(rect(-270, -150, 540, 150), "mud", "wood")
    pts = [(-310, -330), (-280, -440), (280, -440), (310, -330)] + [(310 - (k + .5) * 62, -300 if k % 2 == 0 else -330) for k in range(10)]
    t.paper(P(*pts), awning, "stripes:62", on="white").paper(rrect(-240, -556, 480, 100, 10), tint(awning, -.35)).text(sign, 0, -506, 440 / max(4.4, len(sign) * .58), "white")
    return t


@prop(900)
def lamp_post(on=False):
    t = Cut().paper(rect(-12, -860, 24, 860), "slate").paper(ribbon(curve((0, -850), (50, -900), (130, -880)), 18), "slate").paper(blob((90, -884), (180, -884), (196, -850), (76, -850)), "ink")
    return t.paper(ellipse(136, -846, 48, 16), "lemon" if on else "ash", lift=.3)


@prop(300)
def well(c="brick"):
    return Cut().paper(rect(-150, -420, 24, 300), "brown").paper(rect(126, -420, 24, 300), "brown").paper(P((-200, -400), (0, -500), (200, -400)), "mud").paper(rect(-5, -400, 10, 190), "sand").paper(
        P((-36, -220), (36, -220), (28, -150), (-28, -150)), "slate").paper(blob((-190, 0), (-190, -150), (190, -150), (190, 0)), c, "bricks", on=tint(c, .25))


@prop(700, center=True)
def burst(c="yellow", c2="orange", n=16):
    """Rays that spread from a point. Good behind a reveal."""
    t = Cut()
    for i in range(n):
        a0, a1 = 360 / n * i, 360 / n * (i + .5)
        r = 1500
        t.paper(P((0, 0), (r * math.cos(math.radians(a0)), r * math.sin(math.radians(a0))), (r * math.cos(math.radians(a1)), r * math.sin(math.radians(a1)))), c if i % 2 else c2, cut=0, lift=.6)
    return t


def make(name, **kw):
    """(Cut, height in units, centred?)"""
    fn, tall, center = PROPS[name]
    return fn(**kw), tall, center


def names():
    return sorted(PROPS)
