<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Picture, screen, words, and sound as one piece

How a short piece holds together when it has a voice, generated shots, words on screen, and perhaps
a product's own screen: why a cut lands where it does, and what each part leaves to the others. It is
judgment to work from, never a format to copy. The reasons come from one finished 30-second vertical
ad and the person's yes to it; none of it is measured against views. Where a piece asks for something else, do
that and know which reason you gave up. The story comes first, from the `storytelling` skill: no edit
saves a piece with no question in it.

## One clock

Everything is late or early against something. Where someone speaks, that is the voice: the ear
notices a tenth of a second and the eye forgives it, and a line said well has a length nobody can
plan. So a table of seconds written before the voice exists is a guess, good for the size of things.
A line squeezed into its slot loses the acting it was written for; a cut is moved for nothing.

- **The voice is made first, and the plan names words, not seconds**: "the door opens on *home*",
  "the button is pressed on *yes*". When a take changes, every moment moves with its word.
- **Its words are timed against the script**, since a transcript alone rewrites what it misheard:
  `cutroom motion time` takes the voice and the script, writes each word's start and end to
  `motion/NAME/timing.json`, and names the words it had to guess.
- **Pauses are written like lines.** Say which silences are held and how long, and take the rest out:
  a held second means something only where the others are short.
- **Each line has its own direction** (how far from the ear, how fast, what the person feels, what
  changes inside it) for one voice throughout. One `style` for a whole script reads as an announcer.
- **Under a voice-over, one long take is the risk.** A take with its cuts inside keeps faces and places
  steady, and fixes every length before a word is heard; one broken beat breaks all of it. So make the
  shots apart, each a little longer than its words need, from the same anchor picture. Where one take
  is still the better way, time the voice first and write the take's seconds from it. Lines the people
  in the film speak are on the same clock: hear them before you lay the voice around them.
- With no voice, the music is the clock, and with neither, the action in the picture.

```text
engine_exec(engine_id, "cutroom motion time motion/NAME --voice motion/NAME/voice.wav --script motion/NAME/script.txt")
engine_exec(engine_id, "cutroom motion time motion/NAME --script motion/NAME/script.txt --seconds 28")
```

The second line makes the times up from the script, so that the edit is built before the voice is
there.

## Where a cut goes

- **On the word, or a little before it.** A picture that arrives just ahead seems to cause the word;
  one that arrives after illustrates it. Late is the only wrong side.
- **In while something is already happening.** A generated clip spends its first moments getting
  started and often its last ones falling apart. Look at a strip of its frames (`cutroom sheet CLIP
  --every 0.25`), write down the stretch that is sharp and alive, and cut from that. The clip's best
  second is what you have, whatever the plan said.
- **The speed is worked out, not felt.** An action that must land on a word: its seconds in the clip,
  divided by the seconds until the word, is the clip's `--speed`. Far from 1, choose another in-point.
- **Pace follows the argument.** Quick where the point is that there are many, long where someone is
  afraid or deciding. Even lengths say nothing.
- **A way of changing pictures is a word in the piece's language.** The plain cut is the default. Give
  any other one meaning (this one: she did it; that one: we went elsewhere) and use it only for that.
  A transition with no meaning is noise, and a viewer who has learned one reads it at once.
- **One thing leads at any moment**: the film, the screen, or a title. A viewer reads, watches, and
  listens with one attention, so while someone types the film holds still, and while a face turns the
  screen does. Two at once and neither is seen. Beside the captions, a title says only what the voice does not.
- **What repeats stays still.** To compare three things, keep the camera, place, and frame the same
  and change the one thing. The viewer then sees the difference, not a new scene.
- **Stop to be heard.** At the peak, picture, music, effects, and words may all end on one frame, and
  a moment of nothing makes the next sound the loudest in the piece. It works once.
- **The last frame belongs to the story** as much as the first: the address sits in the picture the
  viewer is still looking at, and the end leads back to the opening image.

## One place, one person

- **One picture is settled alone, before any other**: the place, the light, the face, the clothes, and
  every object that comes back. Each later picture is made from it as a reference, with what stays the
  same said in words, objects included: one left unsaid comes back different.
- **Repair by an edit that names one change** and freezes the rest. Made again from nothing, a picture
  loses what was right. Check the clue the story turns on before the beauty of the frame.
- **For a change on camera, own both ends as pictures** before paying for motion, and let a model move
  from the first to the last. Where only light or color changes, the second picture is an edit of the
  first, the two line up, and code makes the change on the exact frame.
- **Leave room for what will lie on top.** Captions, a screen, and the apps' own buttons cover part of
  the frame: compose for the part left, and place a title after looking at the clip, never on a face.
- **One accent color, one meaning.** Kept for what the person does, it teaches cause and effect with
  no label.
- Dark scenes are judged small and dim, as a phone in daylight shows them.

## A product's screen in the story

Shown for its own sake, a screen stops the film. It earns its place when it is **how the story moves**:
someone presses, and the film changes on that frame. The features are then never listed; they are what
the character did.

- **Request and result are both in view**, or one cut apart. A screen that fills the frame between two
  story shots is an interruption; beside or over the film it is the hand on the wheel.
- **It is the real one**: the product's own components from its repository, or its real screenshots,
  with type large enough for a phone. Show only states it has. Where making something takes longer than
  the film shows, say on screen that it is shortened.
- **It acts like a person uses it.** Typing with uneven gaps, a pointer that slows as it arrives,
  covers nothing that matters, and leaves when it has nothing to do.
- **It grows only when there is something to use**, and it may leave: a screen that goes empty at the
  worst moment is part of the story too.
- **It never spoils.** A thumbnail of the reveal, seen two seconds early, is the reveal.
- **The piece can be the proof.** Where the product makes, finds, or fixes a thing, let the piece be
  that thing, happening. Showing beats a line that claims it.

The Cut Room's edit lays no picture over a picture. A film with a moving screen on it is drawn as a page, one
frame at a time, on your workspace: `window.seek(t)` sets everything on the page from the time alone
(which frame of the film, where the panel is, whether the button is down), and a script steps through
the frames. No CSS transitions, no timers, no unseeded random numbers: then any second can be looked
at as a still, frames can be made in any order, and nothing drifts from the words.

```python
import subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

seconds, out = float(sys.argv[1]), sys.argv[2]
encode = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-r", "30", "-c:v", "mjpeg", "-i", "-",
          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/hyperframes/chrome/chrome", args=["--allow-file-access-from-files"])
    page = browser.new_page(viewport={"width": 432, "height": 768}, device_scale_factor=2.5)
    page.goto(Path("page.html").resolve().as_uri())
    page.evaluate("document.fonts.ready.then(() => true)")
    pipe = subprocess.Popen(encode, stdin=subprocess.PIPE)
    for n in range(round(seconds * 30)):
        page.evaluate("t => window.seek(t)", n / 30)
        pipe.stdin.write(page.screenshot(type="jpeg", quality=95))
    pipe.stdin.close()
    sys.exit(pipe.wait())
```

`seek` returns a promise that ends when the film's frame is decoded (`await film.decode()`), with the
clips turned into numbered pictures at 30 a second first; a video element does not land on an exact
frame. It ran on 2026-12-26 with another Chromium than the workspace's: 60 frames at 1080 by 1920 took 9 seconds.
Draw stills of every beat first. The page's film is silent: its sound is laid in the Cut Room's edit.

## Sound

[sound.md](sound.md) has how each part is made, and "What a sound is for" there how it is used. In the
plan each sound is named beside the word or the picture it belongs to, with those that start before it.

## Working without waiting

The plan says how the work runs as well as what it makes: who makes what at the same time, what each
waits on, and what stands in until it lands.

- **Names first.** One written brief with the exact words, each shot's and sound's name and file, the
  parts of the frame that are taken, and what may not be claimed. Picture, sound, and edit are then
  made at the same time by different hands, and fit.
- **Stand-ins.** The edit is built with the still of each shot and the made-up word times, and the real
  ones replace them as they land. What does not work shows before the motion is paid for.
- **What everything waits on goes first** (the voice, the anchor picture), then the riskiest shot, so
  that its failure changes a plan and not a finished film. The best model is kept for the one or two
  shots the story turns on, and one long take that everything rides on has a second way ready.
- **The edit list is written twice**: as a guess, to size the shots, and again when the voice and the
  clips are there, each shot with its word, its length, the second of the clip it starts on, and why.
- **Direction is a second and a sight**: "in at 1.3, when his eyes come up". "More tension" is guessed at.

## Is it one piece?

- Cover the picture: does the sound alone tell where the turns are? Mute it: do the first second and
  the words on screen say what this is?
- Take any cut, effect, or transition out. If nothing is lost, leave it out.
- Look at the frame before and the frame after every cut, and at every word a sound falls on.
- Read the finished file's own transcript against the script: an effect that covers a word shows there.
- You cannot hear it or watch it move. Say which two or three moments the person should listen to.
