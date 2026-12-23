# "Pyramid ke patthar": a true story with a question, a wrong guess and an answer nobody noticed.
film = Film(look="stickman", title="Pyramid ke patthar laaye kaise?", kicker="4,500 saal purana sawaal", music="playful")


# Things that are not in the lists: draw them once and use them in several scenes.
def block(w=300, h=210):
    return Cut().paper(P((-w / 2, -h), (w / 2, -h), (w / 2, 0), (-w / 2, 0)), "#E8C98C").paper(P((-w / 2, -h), (w / 2, -h), (w / 2 + 34, -h - 34), (-w / 2 + 34, -h - 34)), "#F5DFAF", lift=.2).paper(
        P((w / 2, -h), (w / 2 + 34, -h - 34), (w / 2 + 34, -34), (w / 2, 0)), "#C9A566", lift=.2)


def sledge(sand=False, wet=False, rope=0):
    c = Cut()
    if wet:
        c.paper(blob((60, 6), (240, -6), (430, 4), (420, 26), (240, 32), (70, 24)), "#B98A4E", cut=0, lift=0)
    c.add(block(), 0, -50)
    c.paper(blob((-220, -52), (190, -52), (236, -96), (252, -86), (214, -12), (-214, -12)), "#8A5A34", lift=.6)
    if rope:
        c.paper(ribbon(curve((236, -84), (440, -116), (rope, -196)), 9), "#6B4A2C", cut=0, lift=.2)
    if sand:
        c.paper(blob((176, 14), (216, -70), (262, -96), (318, -50), (372, 14)), "#E2B35F", lift=.7)
    return c


def painting():
    """The old picture on the wall: a statue on a sledge, and one man who pours water in front of it."""
    c = Cut().paper(rect(-360, -480, 720, 480), "#8A5A34").paper(rect(-330, -450, 660, 420), "#F1DCA6", lift=.2)
    for i in range(11):
        c.paper(rect(-322 + i * 59, -444, 40, 26), ("teal", "brick", "marigold")[i % 3], cut=0, lift=0)
    c.paper(blob((-250, -96), (60, -96), (110, -140), (124, -130), (86, -60), (-244, -60)), "brick", lift=.3)
    c.paper(P((-210, -100), (-210, -250), (-150, -250), (-150, -170), (-30, -170), (-30, -100)), "sand", lift=.3)  # the throne
    c.paper(rrect(-160, -300, 74, 140, 16), "cream", lift=.3).paper(rect(-130, -190, 104, 34), "cream", lift=.2).paper(rect(-58, -160, 30, 62), "cream", lift=.2)
    c.paper(circle(-122, -336, 40), "gold", lift=.3)
    c.paper(ribbon(P((26, -100), (26, -190)), 15), "ink").paper(circle(26, -222, 27), "white", lift=.3).paper(ribbon(P((26, -172), (92, -186)), 11), "ink")
    c.paper(turn(blob((82, -206), (122, -206), (130, -170), (76, -170)), 28, 100, -186), "brick", lift=.3)
    c.paper(ribbon(curve((126, -182), (156, -140), (164, -64)), 17, 26), "blue", cut=0).paper(ellipse(170, -56, 66, 12), "blue", cut=0, lift=0)
    for x in (222, 268, 314):
        c.paper(ribbon(P((x, -62), (x, -140)), 11), "ink", lift=.2).paper(circle(x, -164, 19), "white", lift=.2)
    return c.ink(P((120, -132), (314, -112)), "mud", 6)


# 1  the question, with the biggest picture
s = film.scene("pyramids", say="Itne bhaari patthar... *laaye kaise?*", voice="इतने भारी पत्थर... लाए कैसे?", seconds=3.4)
s.add(block(), x=.38, y=.70, size=.24)
a = s.add("stickman", x=.80, size=.34, mood="thinking").do("think")
a.emote("question", at="@laaye")
s.camera(zoom=1.0, at=0, by=0).camera(zoom=1.10, x=.5, y=.56, at=.6, by=2.6)

# 2  make a number easy to feel
s = film.scene("plain", color="sky", say="Ek patthar, lagbhag *2,500 kilo.* Do gaadiyon jitna.", voice="एक पत्थर, लगभग ढाई हज़ार किलो। दो गाड़ियों जितना।", seconds=4.0)
s.add(block(), x=.25, y=.64, size=.15).pop(.1)
s.add("car", x=.76, y=.655, size=.105).pop(at="@do")
s.add("car", x=.76, y=.545, size=.105, c="teal").pop(at="@gaadiyon")
s.words("=", x=.52, y=.57, size=.08, at="@do")

# 3
s = film.scene("pyramids", say="Na truck tha. *Na crane.*", voice="न truck था। न crane।", seconds=2.8)
s.add("truck", x=.37, y=.70, size=.23).shake(at="@truck", by=.4)
s.add("cross", x=.37, y=.635, size=.19, z=9).pop(at="@tha")
s.add("stickman", x=.84, size=.33, mood="sad").do("shrug", at="@crane")
s.sfx("wrong", at="@tha")

# 4
s = film.scene("pyramids", say="Bas ek sledge... aur *bahut saare log.*", voice="बस एक sledge... और बहुत सारे लोग।", seconds=3.6)
s.add(sledge(rope=1010), x=.20, y=.72, size=.17).move(x=.27, at=.3, by=3.0)
for i in range(4):
    m = s.add("stickman", x=.55 + i * .115, y=.715 + (i % 2) * .014, size=.23, mood="tired").do("point_left")
    m.move(x=.60 + i * .115, at=.3, by=3.0)
s.sfx("step", at=.4).sfx("step", at=1.2).sfx("step", at=2.0)

# 5
s = film.scene("pyramids", say="Par sookhi ret *saamne jama* ho jaati thi.", voice="पर सूखी रेत सामने जमा हो जाती थी।", seconds=3.4)
s.add(sledge(sand=True, rope=560), x=.26, y=.72, size=.22).shake(at=.4, by=2.2)
m = s.add("stickman", x=.76, size=.32, mood="tired").do("point_left")
m.emote("sweat", at="@jama")
s.camera(zoom=1.0, at=0, by=0).camera(zoom=1.12, x=.5, y=.64, at="@saamne", by=1.4)

# 6
s = film.scene("cave", say="Jawab ek *purani painting* mein tha.", voice="जवाब एक पुरानी painting में था।", seconds=3.2)
s.add(painting(), x=.5, y=.52, size=.235).pop(at="@purani")
s.add("stickman", x=.22, y=.80, size=.27, mood="shocked", z=5).do("point_up", at="@purani")
s.sfx("ding", at="@purani")

# 7  closer and closer to the one thing that matters
s = film.scene("cave", say="Sledge ke aage, ek aadmi *paani daal raha hai!*", voice="Sledge के आगे, एक आदमी पानी डाल रहा है!", seconds=3.8)
s.add(painting(), x=.5, y=.62, size=.29)
s.camera(zoom=1.0, at=0, by=0).camera(zoom=1.9, x=.60, y=.50, at="@aage", by=1.8)
s.ring(.615, .545, w=.33, h=.115, at="@paani")
s.sfx("splash", at="@paani")

# 8  the wrong guess
s = film.scene("lab", board="POOJA ?", say="Sabko laga, yeh *koi pooja hai.*", voice="सबको लगा, ये कोई पूजा है।", seconds=3.0)
s.add("man", x=.17, y=.72, size=.31, mood="proud", glasses=True, wear="suit", top="slate", bottom="slate").do("hips")
s.add("scientist", x=.83, y=.72, size=.31, mood="thinking").do("think")

# 9
s = film.scene("lab", board="2014", say="2014 mein scientists ne *test kiya.*", voice="दो हज़ार चौदह में scientists ने test किया।", seconds=3.2)
s.add("scientist", x=.17, y=.72, size=.31, mood="happy").do("point", at="@test")
s.add(sledge(wet=True), x=.74, y=.555, size=.075).move(x=.80, at="@test", by=1.6)

# 10  the answer
s = film.scene("pyramids", say="Geeli ret *sakht* hoti hai. Taaqat lagi *sirf aadhi!*", voice="गीली रेत सख़्त होती है। ताक़त लगी सिर्फ़ आधी!", seconds=4.2)
g = s.add(sledge(wet=True, rope=520), x=.20, y=.72, size=.22)
g.move(x=.46, at=.4, by=3.2)
m = s.add("stickman", x=.60, size=.29, mood="happy").do("point_left")
m.move(x=.88, at=.4, by=3.2)
s.add("stickboy", x=.14, y=.655, size=.20, mood="excited", z=.3).do("cheer", at="@taaqat")
s.words("1/2", x=.5, y=.30, size=.13, at="@sirf")
s.sfx("tada", at="@sirf")

# 11  the last line looks back at the first
s = film.scene("pyramids", say="Jawab saamne tha. *Lagbhag 3,900 saal se.*", voice="जवाब सामने था। लगभग तीन हज़ार नौ सौ साल से।", seconds=3.8)
s.add("stickman", x=.30, size=.36, mood="shocked").do("facepalm", at="@lagbhag")
s.add("pharaoh", x=.72, size=.40, mood="sly").do("hips")
s.sfx("womp", at="@lagbhag")
