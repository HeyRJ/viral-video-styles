"""Sound made from nothing: paper noises, little effects and simple music. Also reads a voice recording."""
import math
import subprocess

import numpy as np

SR = 44100


def _t(d):
    return np.arange(int(SR * d)) / SR


def _env(n, a=.004, r=.05):
    e = np.ones(n)
    i, j = max(1, int(a * SR)), max(1, int(r * SR))
    e[:i] *= np.linspace(0, 1, i)[:n]
    e[-j:] *= np.linspace(1, 0, j)[-n:] if n < j else np.linspace(1, 0, j)
    return e


def _lp(x, f):
    """Gentle low-pass, forwards once."""
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, min(f, SR * .45) / (SR / 2), output="sos"), x)


def _bp(x, a, b):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [a / (SR / 2), min(b, SR * .45) / (SR / 2)], "band", output="sos"), x)


def _sweep(f0, f1, d, k=1.0):
    t = _t(d)
    f = f0 + (f1 - f0) * (t / d) ** k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def _noise(d, seed=0):
    return np.random.default_rng(seed).normal(0, 1, int(SR * d))


def sfx(name, seed=0):
    r = np.random.default_rng(seed + 17)
    if name == "pop":
        d = .10
        x = _sweep(r.uniform(420, 560), r.uniform(900, 1200), d, .6) * np.exp(-_t(d) * 38)
        return .55 * x + .10 * _bp(_noise(d, seed), 1500, 6000) * np.exp(-_t(d) * 90)
    if name == "paper":
        d = .34
        n = _bp(_noise(d, seed), 1800, 9500)
        g = np.interp(_t(d), np.linspace(0, d, 12), np.concatenate([[0], r.uniform(.2, 1, 10), [0]]))
        return .20 * n * g
    if name == "slide":
        d = .46
        t = _t(d)
        return .26 * _bp(_noise(d, seed), 900, 7000) * np.sin(np.pi * t / d) ** 1.6
    if name == "rip":
        d = .52
        t = _t(d)
        n = _bp(_noise(d, seed), 1400, 11000)
        g = np.repeat(r.uniform(.25, 1, int(d * 95) + 2), SR // 95 + 1)[:len(t)]
        return .34 * n * g * np.minimum(1, t / .03) * np.exp(-np.maximum(0, t - .34) * 18)
    if name == "whoosh":
        d = .42
        t = _t(d)
        a = _bp(_noise(d, seed), 300, 1300) * (1 - t / d) + _bp(_noise(d, seed + 1), 1200, 4200) * (t / d)
        return .42 * a * np.sin(np.pi * (t / d) ** .8) ** 2
    if name == "thud":
        d = .26
        return .85 * _sweep(150, 52, d, .4) * np.exp(-_t(d) * 17) + .10 * _lp(_noise(d, seed), 700) * np.exp(-_t(d) * 45)
    if name == "plop":
        d = .22
        t = _t(d)
        x = np.zeros_like(t)
        b = _sweep(r.uniform(330, 400), r.uniform(980, 1250), .12, 1.6) * np.exp(-_t(.12) * 16)
        x[int(.02 * SR):int(.02 * SR) + len(b)] += .7 * b
        return x + .10 * _lp(_noise(d, seed), 2400) * np.exp(-t * 60)
    if name == "splash":
        d = .6
        t = _t(d)
        return .34 * _bp(_noise(d, seed), 700, 6500) * np.exp(-t * 7) * np.minimum(1, t / .015)
    if name == "ding":
        d = .9
        t = _t(d)
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((1318, .28, 4), (2637, .12, 6), (3951, .05, 9))) * _env(len(t), .002, .1)
    if name == "wrong":
        d = .42
        t = _t(d)
        x = np.sign(np.sin(2 * np.pi * 172 * t)) * (t < .17) + np.sign(np.sin(2 * np.pi * 129 * t)) * (t >= .20)
        return .16 * _lp(x, 1500) * _env(len(t), .004, .06)
    if name == "boing":
        d = .55
        t = _t(d)
        return .42 * np.sin(2 * np.pi * (190 * t + 5.5 * np.sin(2 * np.pi * 13 * t) * np.exp(-t * 5) / 6)) * np.exp(-t * 6)
    if name == "step":
        d = .09
        return .30 * _lp(_noise(d, seed), 900) * np.exp(-_t(d) * 60) + .16 * _sweep(130, 80, d) * np.exp(-_t(d) * 50)
    if name == "flap":
        d = .13
        t = _t(d)
        return .30 * _bp(_noise(d, seed), 200, 1500) * np.sin(np.pi * t / d) ** 2
    if name == "click":
        d = .03
        return .32 * _bp(_noise(d, seed), 1800, 7000) * np.exp(-_t(d) * 190)
    if name == "type":
        out = np.zeros(int(.5 * SR))
        for i in range(6):
            c = sfx("click", seed + i)
            a = int((i * .078 + r.uniform(0, .02)) * SR)
            out[a:a + len(c)] += c * r.uniform(.6, 1)
        return out
    if name == "coin":
        t = _t(.5)
        x = np.sin(2 * np.pi * np.where(t < .075, 988, 1319) * t)
        return .22 * x * np.exp(-np.maximum(0, t - .07) * 7) * _env(len(t), .002, .06)
    if name == "tick":
        d = .05
        return .4 * _bp(_noise(d, seed), 2200, 5200) * np.exp(-_t(d) * 130) + .12 * np.sin(2 * np.pi * 1900 * _t(d)) * np.exp(-_t(d) * 110)
    if name == "caw":
        out = np.zeros(int(.95 * SR))
        for k, (a, d) in enumerate(((0, .30), (.42, .34))):
            t = _t(d)
            f = (560 - 40 * k) * (1 + .10 * np.sin(np.pi * t / d)) * (1 - .22 * t / d)
            ph = 2 * np.pi * np.cumsum(f) / SR
            x = ((ph / (2 * np.pi)) % 1) * 2 - 1
            x = x * (1 + .8 * np.sin(2 * np.pi * 78 * t)) + .5 * _noise(d, seed + k)
            x = _bp(x, 850, 2600) * np.sin(np.pi * np.minimum(1, t / d)) ** .5
            i = int(a * SR)
            out[i:i + len(x)] += .42 * x
        return out
    if name == "horn":
        out = np.zeros(int(.44 * SR))
        for a, d in ((0, .15), (.21, .21)):
            t = _t(d)
            x = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (415, 523)) * .5
            i = int(a * SR)
            out[i:i + len(t)] += .20 * _lp(x, 2600) * _env(len(t), .006, .03)
        return out
    if name == "womp":
        out = np.zeros(int(1.75 * SR))
        for i, (f, d) in enumerate(((311, .30), (294, .30), (277, .30), (262, .78))):
            t = _t(d)
            v = 1 + (.018 * np.sin(2 * np.pi * 5.6 * t) if i == 3 else 0)
            ph = np.cumsum(f * v) / SR if i == 3 else f * t
            x = ((ph % 1) * 2 - 1)
            a = int(i * .32 * SR)
            out[a:a + len(t)] += .24 * _lp(x, 1100) * _env(len(t), .03, .10)
        return out
    if name == "tada":
        out = np.zeros(int(1.3 * SR))
        for a, d, fs in ((0, .16, (392, 494, 587)), (.18, 1.0, (523, 659, 784, 1047))):
            t = _t(d)
            x = sum(((f * t) % 1) * 2 - 1 for f in fs) / len(fs)
            i = int(a * SR)
            out[i:i + len(t)] += .30 * _lp(x, 2600) * _env(len(t), .012, .3 if d > .5 else .04)
        return out
    if name == "rain":
        d = 4.0
        return .10 * _bp(_noise(d, seed), 900, 8000)
    if name == "thunder":
        d = 1.8
        t = _t(d)
        return .9 * _lp(_noise(d, seed), 160) * np.exp(-t * 2.0) * np.minimum(1, t / .05) * 3
    if name == "heartbeat":
        out = np.zeros(int(3.4 * SR))
        for b in range(4):
            for at, f, g in ((0, 62, 1), (.24, 50, .7)):
                x = _sweep(f, f * .62, .20, .5) * np.exp(-_t(.20) * 15)
                i = int((b * .84 + at) * SR)
                out[i:i + len(x)] += 1.15 * g * x
        return out + .02 * _lp(np.abs(out) * _noise(3.4, seed)[:len(out)], 300)
    if name == "knock":  # three slow knocks on wood
        out = np.zeros(int(1.9 * SR))
        for b in range(3):
            d = .16
            x = (.8 * _sweep(210, 120, d, .4) + .5 * _sweep(520, 340, d, .4)) * np.exp(-_t(d) * 34) + .3 * _bp(_noise(d, seed + b), 700, 2600) * np.exp(-_t(d) * 80)
            i = int(b * .46 * SR)
            out[i:i + len(x)] += .9 * x
        return _room(out, 1.1, .20, seed)
    if name == "creak":  # an old door
        d = 1.5
        t = _t(d)
        f = 9 + 34 * np.interp(t, np.linspace(0, d, 9), r.uniform(.1, 1, 9))
        ph = np.cumsum(f) / SR
        click = np.diff(np.floor(ph), prepend=0) > 0
        x = np.zeros_like(t)
        for i in np.nonzero(click)[0]:
            k = min(len(t) - i, 700)
            x[i:i + k] += r.uniform(.5, 1) * np.sin(2 * np.pi * r.uniform(620, 900) * _t(.02)[:k]) [:k] * np.exp(-np.arange(k) / 130) if k <= len(_t(.02)) else 0
        return _room(1.0 * _bp(x, 350, 3200) * np.sin(np.pi * t / d) ** .5, .9, .22, seed)
    if name == "wind":
        d = 5.0
        t = _t(d)
        x = np.zeros_like(t)
        for k, f in enumerate((260, 430, 690)):
            x += _bp(_noise(d, seed + k), f * .86, f * 1.16) * (.5 + .5 * np.sin(2 * np.pi * (.17 + .09 * k) * t + k * 2)) / (k + 1)
        return 2.2 * x * np.sin(np.pi * t / d) ** .7
    if name == "whisper":
        d = 1.7
        t = _t(d)
        x = np.zeros_like(t)
        for k in range(7):
            at, w = .08 + k * .22, r.uniform(.12, .20)
            c = r.uniform(1500, 3600)
            x += _bp(_noise(d, seed + k), c * .7, c * 1.5) * np.exp(-((t - at) / w * 2) ** 2)
        return _room(.6 * x, 1.4, .35, seed)
    if name == "sting":  # the jump
        d = 1.5
        t = _t(d)
        x = sum(((f * t * (1 + .004 * np.sin(2 * np.pi * 7 * t + f))) % 1) * 2 - 1 for f in (622, 659, 698, 740, 932, 987)) / 6
        hit = _sweep(120, 34, .7, .4) * np.exp(-_t(.7) * 4)
        x = .85 * _bp(x, 300, 7000) * np.exp(-t * 2.3) * np.minimum(1, t / .006)
        x[:len(hit)] += 1.1 * hit
        return _room(x + .25 * _noise(d, seed) * np.exp(-t * 16), 1.6, .25, seed)
    if name == "riser":
        d = 2.2
        t = _t(d)
        x = sum(((np.cumsum(f * (1 + .55 * (t / d) ** 2)) / SR) % 1) * 2 - 1 for f in (208, 220, 311, 330)) / 4
        return .55 * _bp(x, 200, 5000) * (t / d) ** 2.6 * _env(len(t), .01, .03)
    if name == "howl":
        d = 2.6
        t = _t(d)
        f = np.interp(t, (0, .35, 1.7, d), (300, 590, 560, 330)) * (1 + .012 * np.sin(2 * np.pi * 5 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        return _room(.30 * (np.sin(ph) + .35 * np.sin(2 * ph) + .12 * np.sin(3 * ph)) * np.sin(np.pi * t / d) ** .8, 2.2, .5, seed)
    if name == "bell":
        d = 3.2
        t = _t(d)
        return .30 * sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((196, .9, 1.0), (392.6, .6, 1.5), (466, .5, 1.9), (588, .3, 2.6), (784, .25, 3.4))) * _env(len(t), .002, .3)
    if name == "slam":
        d = .5
        return _room(1.1 * _sweep(140, 40, d, .3) * np.exp(-_t(d) * 13) + .5 * _bp(_noise(d, seed), 200, 2500) * np.exp(-_t(d) * 38), 1.2, .28, seed)
    if name == "drip":
        d = .3
        return _room(.45 * _sweep(1500, 760, d, .3) * np.exp(-_t(d) * 34), 1.5, .4, seed)
    raise ValueError(f"I don't know the sound {name!r}. Use one of: {', '.join(SFX)}")


def _room(x, tail=1.2, wet=.3, seed=0):
    """An empty room around a sound."""
    from scipy.signal import fftconvolve
    n = int(tail * SR)
    ir = np.random.default_rng(seed + 5).normal(0, 1, n) * np.exp(-np.arange(n) / SR * 6.5 / tail)
    ir = _lp(ir, 3200)
    ir /= np.sqrt((ir ** 2).sum()) + 1e-9
    y = np.concatenate([x, np.zeros(n)])
    c = fftconvolve(x, ir)[:len(y)]
    y[:len(c)] += wet * c
    return y


SFX = ("heartbeat knock creak wind whisper sting riser howl bell slam drip "
       "pop paper slide rip whoosh thud plop splash ding wrong boing step flap click type coin tick caw horn womp tada rain thunder").split()


def _dread(seconds, seed=3):
    """No tune: a low hum that beats, a far choir that swells, and a broken music box."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = .50 * np.sin(2 * np.pi * 55 * t) + .42 * np.sin(2 * np.pi * 58.6 * t) + .20 * np.sin(2 * np.pi * 110.4 * t + 1.2 * np.sin(2 * np.pi * .11 * t))
    x += .16 * _lp(_noise(seconds + .01, seed)[:n], 240)
    sw = np.clip(np.sin(2 * np.pi * t / 11.0 - 1.2), 0, 1) ** 2
    for k, f in enumerate((311.1, 329.6, 466.2, 493.9)):
        x += .055 * sw * np.sin(2 * np.pi * f * t * (1 + .0006 * k) + 2.2 * np.sin(2 * np.pi * (4.6 + .3 * k) * t))
    r = np.random.default_rng(seed)
    box = np.zeros(n + SR * 3)
    notes = "A5 C6 E6 D#6 . E6 C6 . A5 G#5 . . B5 A5 . .".split()
    for i in range(int(seconds / .52) + 1):
        nt = notes[i % len(notes)]
        if nt == "." or (i // 16) % 2 == 1:
            continue
        f, a = _hz(nt) * (1 + r.uniform(-.006, .006)), int((i * .52 + r.uniform(0, .03)) * SR)
        q = _t(1.6)
        p = (np.sin(2 * np.pi * f * q) + .3 * np.sin(2 * np.pi * f * 2.76 * q) * np.exp(-q * 9)) * np.exp(-q * 3.6)
        if a < n:
            box[a:a + len(p)] += .075 * p
    x += _room(box[:n], 2.0, .8, seed)[:n]
    x /= np.abs(x).max() + 1e-9
    f = min(n, int(1.2 * SR))
    x[-f:] *= np.linspace(1, 0, f)
    return x


# ---------------------------------------------------------------- music

def _pluck(f, d, bright=.5, seed=0):
    """A plucked string."""
    n = int(SR * d)
    p = max(2, int(SR / f))
    buf = _lp(np.random.default_rng(seed + p).uniform(-1, 1, p), 1500 + 6500 * bright)
    out = np.empty(n)
    k = .996 if f < 300 else .993
    i = 0
    while i < n:
        m = min(p, n - i)
        out[i:i + m] = buf[:m]
        buf = k * (.5 * buf + .5 * np.roll(buf, 1))
        i += p
    return out * _env(n, .002, min(.08, d * .3))


NOTE = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}


def _hz(n):
    return 440 * 2 ** ((NOTE[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)


SONGS = dict(
    playful=dict(bpm=112, chords=("C4 E4 G4", "A3 C4 E4", "F3 A3 C4", "G3 B3 D4"), bass=("C3", "A2", "F2", "G2"),
                 tune="G4 . E4 G4 . A4 G4 . | E4 . C4 E4 . G4 E4 . | A4 . F4 A4 . C5 A4 . | G4 . A4 B4 . D5 . .", off=True, bright=.55),
    happy=dict(bpm=124, chords=("G3 B3 D4", "D4 F#4 A4", "E3 G3 B3", "C4 E4 G4"), bass=("G2", "D3", "E2", "C3"),
               tune="B4 D5 . B4 G4 . A4 B4 | A4 . F#4 A4 D5 . A4 . | G4 B4 . G4 E4 . F#4 G4 | E4 G4 C5 . B4 A4 G4 .", off=True, bright=.65),
    calm=dict(bpm=78, chords=("C4 E4 G4", "G3 B3 D4", "A3 C4 E4", "F3 A3 C4"), bass=("C3", "G2", "A2", "F2"),
              tune="E4 . G4 . C5 . G4 . | D4 . G4 . B4 . G4 . | C4 . E4 . A4 . E4 . | F4 . A4 . C5 . A4 .", off=False, bright=.35),
    sad=dict(bpm=68, chords=("A3 C4 E4", "F3 A3 C4", "C4 E4 G4", "E3 G#3 B3"), bass=("A2", "F2", "C3", "E2"),
             tune="E4 . C5 . B4 . A4 . | C5 . A4 . F4 . . . | G4 . E4 . C5 . . . | B4 . G#4 . E4 . . .", off=False, bright=.3),
    tense=dict(bpm=104, chords=("D3 F3 A3", "D3 F3 A3", "A#2 D3 F3", "A2 C#3 E3"), bass=("D2", "D2", "A#1", "A1"),
               tune="D4 . . D4 . F4 . . | D4 . . D4 . A4 . G#4 | A#3 . . A#3 . D4 . . | A3 . C#4 . E4 . . .", off=True, bright=.4),
)


def music(name, seconds, seed=3):
    if not name or name in ("none", "off"):
        return np.zeros(int(seconds * SR))
    if name == "dread":
        return _dread(seconds, seed)
    if name not in SONGS:
        raise ValueError(f"I don't know the music {name!r}. Use one of: {', '.join(SONGS)}, none")
    s = SONGS[name]
    beat = 60 / s["bpm"]
    bar = beat * 4
    n = int(bar * 4 * SR)
    loop = np.zeros(n + SR * 2)
    rng = np.random.default_rng(seed)

    def put(x, at, g):
        i = int((at + rng.uniform(0, .006)) * SR)
        x = x[:len(loop) - i]
        loop[i:i + len(x)] += g * x

    for b in range(4):
        t0 = b * bar
        put(_pluck(_hz(s["bass"][b]), beat * 1.8, .2, b), t0, .55)
        put(_pluck(_hz(s["bass"][b]), beat * 1.4, .2, b + 9), t0 + 2 * beat, .42)
        ch = s["chords"][b].split()
        for q in range(4):
            at = t0 + q * beat + (beat / 2 if s["off"] else 0)
            for i, nt in enumerate(ch):
                put(_pluck(_hz(nt), beat * (.42 if s["off"] else 1.6), s["bright"], q * 7 + i), at + i * .011, .17)
        for q, nt in enumerate(s["tune"].split("|")[b].split()):
            if nt != ".":
                put(_pluck(_hz(nt) , beat * 1.1, s["bright"] + .15, q + b * 11), t0 + q * beat / 2, .34)
        if s["off"]:
            for q in range(8):
                put(.10 * _bp(_noise(.05, q), 5000, 12000) * np.exp(-_t(.05) * 90), t0 + q * beat / 2, .7 if q % 2 else .35)
            for q in (0, 2):
                put(_sweep(110, 48, .16, .5) * np.exp(-_t(.16) * 22), t0 + q * beat, .5)
    loop[:SR * 2] += loop[n:n + SR * 2]
    loop = loop[:n]
    loop /= np.abs(loop).max() + 1e-9
    k = int(seconds * SR)
    out = np.tile(loop, k // n + 1)[:k]
    f = min(k, int(1.2 * SR))
    out[-f:] *= np.linspace(1, 0, f)
    return out


# ---------------------------------------------------------------- a voice recording

def load(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def loudness(x, hop=.02):
    """Level every 20 ms, 0..1 against the loud parts."""
    n = int(SR * hop)
    m = len(x) // n
    e = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    ref = np.percentile(e, 92) + 1e-9
    return np.clip(e / ref, 0, 1.4)


def say_length(s):
    """Roughly how long a text takes to say, in letters. Works for English, Hindi and a mix."""
    n = 2.0
    for ch in s.replace("*", ""):
        if "\u0900" <= ch <= "\u097f":
            n += .3 if ch in "\u0901\u0902\u0903\u093c\u094d" else .55 if "\u093e" <= ch <= "\u094c" else 1.1
        elif ch.isdigit():
            n += 2.6
        elif ch.isalpha():
            n += .75 if ch.isascii() else 1.4 if ord(ch) > 0x2e80 else .9
        elif ch in ",;:":
            n += 1.5
        elif ch in ".?!।…":
            n += 2.2
        elif ch == " ":
            n += .2
    return n


def find_lines(x, weights):
    """Split a recording into len(weights) lines at its pauses. weights = how long each line's text is (say_length).

    Returns [(start, end)] in seconds. Every line should take about as long as its text says, and long
    pauses are likelier line ends than short ones; the best mix of both wins."""
    n = len(weights)
    hop = .02
    e = loudness(x, hop)
    e = np.convolve(e, np.ones(5) / 5, "same")
    quiet = np.percentile(e, 8)
    on = e > max(.075, min(.2, quiet * 2.6))
    idx = np.flatnonzero(on)
    if not len(idx):
        raise SystemExit("I can't hear a voice in that file.")
    a, b = idx[0], idx[-1] + 1
    d = np.diff(np.concatenate([[0], (~on[a:b]).astype(int), [0]]))
    gaps = [(a + i, a + j) for i, j in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if (j - i) * hop >= .10]
    if len(gaps) < n - 1:
        raise SystemExit(f"The story has {n} spoken lines but I only hear {len(gaps) + 1} parts in the recording. Record it again with a one-second pause after every line.")
    if n == 1:
        return [(float(a * hop), float(b * hop))]
    w = np.array(weights, float)
    size = np.array([(j - i) * hop for i, j in gaps])
    bonus = 4.0 * np.minimum(1.25, size / np.median(np.sort(size)[::-1][:n - 1]))
    begin = np.array([a] + [j for _, j in gaps]) * hop    # a line can start at begin[p]
    end = np.array([i for i, _ in gaps] + [b]) * hop      # and end at end[q], q >= p
    m = len(gaps)
    long = end[None, :] - begin[:, None]
    rate = (b - a) * hop * .88 / w.sum()                  # seconds per letter

    def fit(k):
        return np.where(long > .1, np.log(np.maximum(long, .1) / (rate * w[k])) ** 2 * 9, 1e6)

    for _ in range(4):
        cost, back = fit(0)[0], []
        for k in range(1, n):
            c = cost[:-1, None] - bonus[:, None] + fit(k)[1:, :]   # the line before ends at gap g, this one starts after it
            back.append(c.argmin(0))
            cost = c.min(0)
        q, cuts = m, []
        for bk in back[::-1]:
            q = int(bk[q])
            cuts.insert(0, q)
        spans = [(float(begin[i]), float(end[j])) for i, j in zip([0] + [g + 1 for g in cuts], cuts + [m])]
        now = float(np.median([(t1 - t0) / wk for (t0, t1), wk in zip(spans, w)]))
        if abs(now / rate - 1) < .01:
            break
        rate = now
    return spans
