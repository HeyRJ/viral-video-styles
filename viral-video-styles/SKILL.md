---
name: viral-video-styles
description: Makes a finished animated video, an MP4 with captions, sounds and music, in one of eight styles - paper cut, stickman, cartoon, horror, chalkboard, neon, blueprint or notebook doodle - from a topic, a question, a story, a script or a voice recording. Use it whenever someone asks for an animated video, a Short, a Reel or a YouTube video in one of these styles, or wants the same video in another style. It draws everything itself, so it needs no image generator, no internet and nothing to install.
---

# Viral video styles

You write a short story file in Python. The ready-made engine in `scripts/` draws the people, animals and places, moves them, adds captions, sound and music, and saves an MP4. One word, `look="..."`, decides the style. Don't write your own drawing or animation code: everything you need is here.

`SKILL` below means the folder this file is in. Work in your own folder and leave `SKILL` as it is. The engine uses only numpy, scipy, Pillow, OpenCV and ffmpeg, which are already here, and it never goes online.

## The eight looks

| `look=` | How it looks | Good for |
|---|---|---|
| `papercut` | torn coloured paper, white edges, shadows | fables, stories for children, food, festivals |
| `stickman` | round white heads, black outlines, small bodies | why, what if, how did they, facts |
| `cartoon` | flat colours, thick outlines, normal people | everyday comedy, office, family |
| `horror` | dark rooms, lamps, fog, ghosts, red words | scary stories |
| `chalk` | chalk on a blackboard | school, maths, science, how it works |
| `neon` | glowing lines in the dark | space, night city, money, technology, games |
| `blueprint` | white lines on blue squared paper | machines, buildings, inventions, plans |
| `notebook` | pen and light colours on ruled paper | childhood, diary, love, exam jokes |

- If the person named a style, use it. If not, choose the one that fits the topic, and say in one sentence that they can have the same video in any of the other seven.
- **"Same video in neon":** change only the word in `Film(look="neon")` and film it again. Look at the stills first: dark things on a dark board may need another colour.
- One scene can have its own look: `film.scene("street", look="chalk", ...)`. Good for "before and after", a dream, a memory. Otherwise keep one look for the whole film.
- In `chalk`, `neon` and `blueprint` people and things are light lines on a dark board, so black hair and black clothes turn into white lines by themselves.
- If someone asks for a style that isn't here, say so and offer the nearest one.

## Steps

1. **Story.** If you only got a topic, write the story yourself, don't ask. 9 to 12 scenes, 30 to 50 seconds, one spoken line of 3 to 10 words per scene. See "A story people finish" below. Write in the language the person used; Hinglish in Latin letters works best for captions, Hindi in Devanagari works too.
2. **Check the facts.** If the story explains something real, use only facts you are sure about. If you can search the web, look up every number, date and claim first. Leave out what you can't confirm, and say "about" when it is about.
3. **Write `story.py`** with the building blocks below, 3 to 8 lines per scene. Read one example first: `SKILL/examples/pyramid_ke_patthar.py` (pace, pictures, how to draw something new), or for horror `SKILL/examples/raat_3_baje_ka_order.py` (light, pace, the jump). There is no need to read the engine's code.
4. **Look before you film:** `python3 SKILL/scripts/make.py story.py stills stills.png`, then open `stills.png` and look at it. It shows three moments of every scene. Fix what is wrong (list below) and look again. Two rounds are normal.
5. **Film it:** `python3 SKILL/scripts/make.py story.py video NAME.mp4`. A 40-second film takes 1 to 3 minutes. Give the person the MP4. If the story has facts in it, add one line that says where they come from.
6. **Offer a voice** in one sentence: they record the lines on their phone, count to three after every line, and send the recording. Then list the lines, numbered, one per scene.

### What to look for in the stills
- The picture shows what the line says. If you took the caption away, would you still get it?
- Nobody's face or the important thing is under the caption, the title, a bubble or another character, and nothing is cut off at the edge.
- Things stand on the ground or hang on something. A fire, a basket or a sign must not float by mistake (leave `y` out and it stands on the ground).
- Neighbouring scenes don't look alike: change the place, the distance, who is there.
- The same character wears the same clothes in every scene.

### Adding a voice
The recording needs one line per scene, in order, with about three seconds of silence after each. Then:
`python3 SKILL/scripts/make.py story.py video NAME.mp4 --voice recording.m4a`
Every scene is stretched or shortened to fit its line, and mouths move with the voice. Check that the printed scene lengths look right. If a line was cut in the wrong place, put `film.line_times = [(start, end), ...]` in the story file (seconds in the recording, one pair for every spoken scene) and make it again. If the caption is in another language than the voice, give the spoken words as `voice="..."` in that scene. `s.wait = .9` and `s.pause = 1` add seconds of quiet before and after the line of a scene.

## A story people finish
- **Scene 1 asks the question** and shows the thing itself, big: a train with a huge X, a stone as tall as a man. Never "hello friends", never "in this video".
- **Then a problem.** Why isn't the easy answer enough? What went wrong, what did people try?
- **One wrong guess** that the viewer also had, in the middle.
- **The answer comes at two thirds,** in one short line with the clearest picture of the film.
- **Make numbers easy to feel:** 2,500 kilos is two cars.
- **The last line looks back at the first** or gives the viewer something to notice tomorrow.
- **Show, don't tell.** Somebody pulls, falls, waits, gets shouted at. A stick figure who only stands there is a wasted scene.
- A fable or a funny story works the same way: a wish or a problem first, one thing that goes wrong, a turn at two thirds, and a last line that sticks. Animals can talk and have feelings.
- Facts that work: why is it like that, how did they do it, what if, a day in the life of (a caveman, a pilot, an ant), what happens to your body when, the story of one everyday thing.

## The story file

It starts straight away, with no imports:

```python
film = Film(look="stickman", title="Why does the last coach have an X?", kicker="You see it every day", music="playful")

s = film.scene("railway", view="front", say="Why is there an *X* on the last coach?")
s.add("last_coach", x=.5, y=.72, size=.36)
boy = s.add("stickboy", x=.80, y=.86, size=.25, mood="thinking").do("think")
boy.emote("question", at="@x")
s.camera(zoom=1.1, x=.5, y=.6, at=.8, by=2)

s = film.scene("station", board="RAMPUR", say="No X? *Something is missing.*")
s.add("last_coach", x=.76, y=.665, size=.23, mark=False, lv=False)
m = s.add("station_master", x=.29, size=.40, mood="shocked").do("call", at="@something")
s.sfx("bell", at="@something")
```

**Numbers.** `x` and `y` run from 0 to 1 across and down the picture. `y` is where the feet stand; leave it out and they stand on the ground (about .69). Captions sit at about .77, the title in the top quarter. `size` is the height as a share of the picture: people .30 to .42, children .24 to .28. Times (`at`, `by`) are seconds from the start of the scene; `at` can also be `"40%"` or `"@word"`, the moment that caption word is spoken.

### Film and scenes
- `Film(look, title, kicker, size="9:16", music="playful", title_scenes=1)`. size: 9:16, 16:9, 1:1, 4:5. music: playful, happy, calm, sad, tense, dread, none. `film.music_volume = .5` makes the music quieter, 1.5 louder.
- `film.scene(place, time="day", say="caption with *coloured words*", seconds=None, enter=None, voice=None)`. time: day, noon, morning, evening, night, rain, hot. `enter=` says how a scene comes in: cut, fade (through black), and for paper cut also slide, rip, lift, drop. Leave it out and the look decides. Two scenes in the same place look a little different; give both the same number, `s.seed = 5`, and it is exactly the same street or room.
- **Places outside:** haveli (an old mansion; `door=1` opens it, `lit=0` to 5 lights one window), terrace, street (`signs=("CHAI", "KIRANA")`), city, market, village, farm, forest, jungle, river, beach, mountains, snow, desert, pyramids, railway (`view="side"` or `"front"`), highway, sky, space, underwater.
- **Places inside:** room, bedroom, kitchen, classroom (`board="TEXT"`), office, shop, lab (`board="2014"`), hospital (`door=1`), corridor, lift (`door=1`, `board="13"`), bathroom (`mirror=1` puts a ghost into the mirror), plane (`window="round"` or `"square"`), station (`board="RAMPUR"`), metro, ship, cave, castle (`flag="blue"`), palace, stage, plain (`color="yellow"`, for a number or one single thing).

### Actors: `a = s.add(name, x=.5, y=None, size=None, mood="neutral", flip=False, ...)`
- **Stick figures** (in every look): stickman, stickwoman, stickboy, stickgirl, stickboss (with a tie). Give any of them `hair=`, `glasses=True`, `beard=True`, `tie="red"`. Use one of them as "you" or "everybody".
- **People with clothes:** man, woman, boy, girl, mother, father, grandfather, grandmother, student, schoolgirl, teacher, boss, office_worker, engineer, doctor, scientist, police, soldier, farmer, shopkeeper, chaiwala, chef, delivery, worker, station_master, pilot, astronaut, king, queen, knight, pharaoh, caveman, pirate, cowboy, wizard, thief, gentleman, graduate. Change anyone with `wear=` (stick, shirt, tshirt, kurta, suit, saree, dress, uniform, hoodie, robe, vest, coat, apron, armor, space, fur), `top= bottom= hair= hair_color= hat_color= beard=True moustache=True glasses=True kid=True old=True`.
- **Animals:** dog, cat, cow, lion, elephant, monkey, camel, horse, crow, hen, owl, crocodile, snake, fish, ant, bee and more. They walk on four legs; `stands=True` puts an animal on two legs with clothes.
- **Ghosts:** ghost (long wet hair, an old white gown), churail (a red saree), dulhan (a bride under her veil), dadi (an old woman). Faces for them: `mood="grin"`, `"hollow"`, `"stare"`.
- **Things:** `python3 SKILL/scripts/make.py lists` prints all of them with their options, for example `train(coaches=2)`, `train_front`, `last_coach`, `truck(text="HORN OK")`, `bus`, `car(c="teal")`, `plane`, `rocket`, `phone(text="3:00")`, `clock(h=3, m=0)`, `money(text="₹500")`, `idea`, `question`, `cross`, `tick`, `arrow`, `tree(kind="palm")`, `table`, `chair`.

### Directing (all can be chained)
- Come and go: `enter("left")`, `exit("right")`, `hide(at)`, `show(at)`, `pop(at)`, `drop(at)`
- Move: `walk(x)`, `run(x)`, `move(x, y, at=, by=)`, `grow(size, at=, by=)`, `turn("left")`, `hop()`, `shake()`, `float()`, `spin()`
- Act: `feel(mood, at=1)`, `do(action)`, `look("left" or another actor)`, `says("text", by=2)`, `thinks("text")`, `emote("idea")` (love, idea, question, shock, money, sweat, star, yes, no, zzz)
- Hold: `person.hold(thing, at=.5, until=2.0)`
- **Moods:** neutral, happy, laughing, sad, crying, angry, annoyed, shocked, scared, thinking, sly, tired, sleeping, love, excited, greedy, dizzy, proud.
- **Actions:** point, point_left, point_up, wave, cheer, think, shrug, hips, facepalm, phone, call, open, give, stop, eat, cry, clap, namaste, salute, type, write, carry, dance, hug, sit, sit_floor, stand, kneel. `sit` is for a chair, a bench or a bed: add the thing first, then the person at the same `x` and on the ground (`s.add("chair", x=.5, size=.24)`, `s.add("man", x=.52, size=.38).do("sit")`).

### Extras for a scene
- `s.camera(zoom=1.4, x=.4, y=.5, at=1, by=2)`: go closer to what matters. `s.ring(x, y, w=.3, h=.1, at="@word")`: a red ring round it. `s.shake(at=1, by=.5)`.
- `s.words("1/2", y=.3, size=.13, at=.5)`: a big number or word. `s.card("TITLE", ["line", "*coloured line*"], "BUTTON")`: an app screen, a note, a sign. `s.chat([("me", "Hi"), ("ai", "Hello")], name="Boss")`: a phone with a chat.
- `s.burst(x, y, "stars", at=1)`: stars, drops, dust, hearts, money, confetti. `s.weather("rain")`.
- `s.sfx(name, at=1)`: ding, pop, boing, whoosh, thud, wrong, tada, womp, horn, bell, splash, step, click, coin, tick, slide and more. One per scene is enough.

### Light, for horror and for night scenes
In the horror look every scene is dim until you light it. In the other looks everything is lit, and `s.dark()` turns the light down.
- `s.dark(k=.30, c=(120, 140, 215), fog=0)`: how much of the room you still see without a lamp. .15 very dark, .30 dark, .50 a moonlit night.
- `s.lamp(x, y, r=.35, c=(255, 178, 96), k=1.15, flicker=.10, at=0, until=99)`: a bulb, a candle, a phone, the moon. `on=actor, dx=.1, dy=-.15` lets someone carry it. Moon: `c=(150, 180, 255), r=.7, k=.8, flicker=0`. Red: `c=(255, 70, 50)`.
- `s.eyes(x, y, size=.012, gap=.10, at=0)`: two eyes in the dark. `s.glow(actor, at=0)`: an actor's own eyes light up. `actor.shade(.04)`: only a black shape is left. `s.bolt(at=1)`: lightning.
- **A horror story:** scene 1 is already wrong, every scene a little more so, one jump at two thirds (`riser` in the quiet second before, `sting` when it appears, and the ghost fills the picture: `s.add("dadi", x=.5, y=1.16, size=1.1, mood="grin")`), and a last line that turns it round. Sounds: heartbeat, knock, creak, wind, whisper, riser, sting, howl, slam, drip, thunder.

### A place that isn't in the lists
Draw it once and use it like the others. Layers from far to near; `b.w` is the width, `b.g` where feet stand (1330 of 1920), `b.m` a margin outside the picture:

```python
from papercut.places import place

@place
def tunnel(b):
    a = b.sheet(.5, 0, 0)          # how much it moves with the camera, 0 far to 1 near
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), "#5C6268", cut=0)
    a.paper(rect(330, 420, 420, b.g - 420), "#8A9198", lift=.4).text("EXIT", 540, 330, 70, "yellow")
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(-b.m, b.g - 40, b.w + 2 * b.m, 2000), "#2E3136")
```

### Drawing something that isn't in the lists
Don't settle for a thing that is nearly right: the one object the story is about deserves its own drawing. Draw it as a `Cut` around (0, 0), about 300 units tall, later pieces on top, and add it like anything else. The outline, the paper edge or the glow comes by itself:

```python
lamp = (Cut().paper(rrect(-60, -40, 120, 40, 8), "slate").paper(rect(-8, -200, 16, 170), "slate")
             .paper(P((-90, -190), (90, -190), (50, -300), (-50, -300)), "yellow")
             .ink(curve((-40, -100), (0, -90), (40, -100)), "red", 6))
s.add(lamp, x=.7, y=.69, size=.14)
```
Shapes: `blob(points)` (smooth), `P(points)` (corners), `circle(x, y, r)`, `ellipse(x, y, rx, ry)`, `rect(x, y, w, h)`, `rrect(x, y, w, h, r)`, `star(x, y, r)`, `ribbon(curve(points), width)`, `turn(shape, degrees, x, y)`. Colours are names (red, tomato, orange, marigold, yellow, leaf, green, teal, sky, blue, navy, purple, pink, rose, brown, brick, sand, kraft, cream, white, ash, slate, black, gold, ink) or `#RRGGBB`.

## Please don't
- Don't present a guess as a fact, and don't invent numbers, studies or quotes. If the topic is about health, law or money, keep to what is well known and say that it isn't advice.
- Don't copy a famous video, channel or character. Make your own story and pictures.
- Don't put real living people into a story, and don't make fun of a religion or a community.
- No blood, no wounds, no weapons used on people, nobody hurting themselves, no harm to children. Horror is spooky, not cruel, and it uses no real crimes or victims.
- Don't promise views or money. If asked, say that the video is ready and the rest depends on the story.
