# 8 viral video styles with Claude

One free file. You give Claude one line, and it gives you back a finished animated video (MP4) with captions, sounds and music, in the style you name:

**paper cut, stickman, cartoon, horror, chalkboard, neon, blueprint, notebook doodle**

You can add your own voice, and you can turn a finished video into another style with one word.

Nothing to install. No image generator. Works with Shorts and Reels (9:16) and with long videos (16:9).

## How to use it

1. Download **viral-video-styles.zip**. Don't unzip it.
2. Open Claude (claude.ai or the app) and start a new chat.
3. Press **+**, add the ZIP file, and write one line, for example:
   `Use this file to make a neon video: what would happen if you walked on the moon? Captions in Hinglish.`
4. Wait a few minutes. Claude writes the story, checks its pictures and gives you the MP4.
5. Want another style? Write: `Same video in chalkboard style.`
6. Want changes? Just say so: `make the boy fall down`, `use a pirate instead`, `shorter ending`.

### Your own voice
Record the lines on your phone and **count to three after every line**. Add the recording to the same chat and write: `Use this voice.`

### Keep it in Claude for good
On the web open **claude.ai/plugins**, press **Add**, choose **Upload plugin** and pick the ZIP. After that you don't need to add the file again: just ask for a video.

## Good to know
- Claude must be allowed to make files. If it says it can't, open **Settings > Capabilities** and turn on **Code execution and file creation** (some accounts call it *Create and edit files*).
- Making a video uses your plan's limit. If Claude says the limit is reached, continue later in the same chat.
- Claude can be wrong. Check the facts before you post a video that explains something.
- Make your own stories. Don't copy a famous video, and don't use real people or real crimes.
- Horror is not for small children. When you upload a horror video, say that it is not made for kids.

## What is inside
A small animation engine in Python: 45 people and ghosts, 50 animals, 40 places, more than 80 things, lamps, fog, glow, captions, music and sounds. Everything is drawn and played by code on Claude's side; it goes to no website and needs no key. Two example stories are in `examples/`.

Free to use, also for videos that earn money (MIT licence). The three fonts are under the SIL Open Font License.
