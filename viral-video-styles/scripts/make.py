#!/usr/bin/env python3
"""Turn a story file into a film, in one of eight looks.

  python3 make.py story.py check                 scene lengths and warnings
  python3 make.py story.py stills [out.png]      one picture with every scene, to look at first
  python3 make.py story.py video [out.mp4]       the finished film with sound
  python3 make.py lists                          every character, thing, place, mood, action and sound
  add  --voice recording.m4a                     to fit the scenes to a voice recording
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def lists():
    import inspect
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # so that "| head" ends quietly
    from papercut import cast, faces, paper, places, props, sound, stage
    for k, v in cast.names().items():
        print(f"{k}: {', '.join(v)}")
    print("looks:", ", ".join(paper.LOOKS))
    print("moods:", ", ".join(faces.MOODS))
    print("actions, people:", ", ".join(cast.Person.gestures))
    for c, n in ((cast.Beast, "four legs"), (cast.Bird, "birds"), (cast.Tortoise, "tortoise"), (cast.Croc, "crocodile")):
        print(f"actions, {n}:", ", ".join(c.gestures))
    print("clothes (wear=):", ", ".join(cast.WEAR))
    print("hair (hair=):", ", ".join(faces.HAIR))
    print("places:", ", ".join(places.names()))
    print("times:", ", ".join(places.TIMES))
    print("sounds:", ", ".join(sound.SFX))
    print("music:", ", ".join(list(sound.SONGS) + ["dread"]) + ", none")
    print("pieces for weather() and burst():", ", ".join(stage.BITS))
    print("signs for emote():", ", ".join(stage.EMOTES), "zzz")
    print("things, with their options:")
    for n in props.names():
        fn = props.PROPS[n][0]
        o = ", ".join(str(p) for p in inspect.signature(fn).parameters.values())
        print(f"  {n}({o})")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("story")
    a.add_argument("job", nargs="?", choices=("check", "stills", "video", "lists"))
    a.add_argument("out", nargs="?")
    a.add_argument("--voice")
    a.add_argument("--jobs", type=int)
    o = a.parse_args()
    import papercut
    from papercut.stage import Film
    if "lists" in (o.story, o.job):
        return lists()
    if not o.job:
        a.error("say what to make: check, stills or video")
    space = {k: getattr(papercut, k) for k in dir(papercut) if not k.startswith("_")}
    space["__file__"] = o.story
    with open(o.story, encoding="utf-8") as f:
        code = compile(f.read(), o.story, "exec")
    exec(code, space)
    film = getattr(Film, "last", None)
    if not film or not film.scenes:
        raise SystemExit("The story has no scenes. Start with film = Film(...) and film.scene(...).")
    base = os.path.splitext(os.path.basename(o.story))[0]
    if o.voice:
        film.use_voice(o.voice)
    st, total = film.starts()
    print(f"{len(film.scenes)} scenes, {total:.1f} seconds, {film.W}x{film.H}" + (f", voice: {o.voice}" if o.voice else ""))
    if o.job == "check" or o.voice:
        for s, t in zip(film.scenes, st):
            print(f"  {s.index + 1:2d}  {t:5.1f}s  +{s.length:4.1f}s  {s.place_name:<11}{s.say}")
    for w in film.check():
        print("  look at this:", w)
    if o.job == "stills":
        print("saved", film.stills(o.out or base + "_stills.png"))
    elif o.job == "video":
        t = time.time()
        out = o.out or base + ".mp4"
        film.render(out, o.jobs)
        print(f"saved {out} ({os.path.getsize(out) / 1e6:.1f} MB) in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
