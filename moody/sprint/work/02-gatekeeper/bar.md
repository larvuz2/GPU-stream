<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The bar

What a video needs to pass, set on 2026-12-26 from what exists: the ad "closer", composited here from its shaders, and
the seven motion examples on moody.tools. These are examples, not deliveries, so none has a verdict. What I did not
judge: the sound of "closer" and all of "angrier", whose voice, music, and clips are not in the repository. The words
in the "closer" frames sit at placeholder times.

## The level to reach

![closer](bar/closer.jpg)

"closer" passes on picture. The first frame is already the subject, filling the screen. Within one second the camera
has pulled back to show a second hole, so there is a question. Each step changes what is at stake: a look, a distance,
"Are you sure?", the merger. It would be worth watching without the chat. That last test is the one most videos fail.

## The first second

![First 1.6 seconds of four examples](bar/first-second.jpg)

Top to bottom: words, board, shadow, theater.

- **Stops a stranger:** words. Big type lands on the beat, and something new arrives before half a second.
- **Does not:** shadow and theater. Both hold a place name over a scene in which almost nothing moves, for three and
  two seconds. The dog, who is the story, first walks in after three seconds. The cat comes after five.
- **The fix is the same each time:** open on the thing the story is about, already moving, and put the place later.

## Safe zones

![Unsafe areas in red](bar/safe-zones.jpg)

Red is the top 250, right 130, and bottom 370 pixels. The motion styles' own layouts do not respect it: the last words
of "words" run into the top, headlines run into the right edge, and the chart's final number, its whole point, is cut by
the right edge. Moving everything left and down a little is not optional. Scenery may go anywhere. In split chat, the
card may sit low, but a line the viewer has to read may not.

## Passes

1. The subject is clear and moving in the first second, with the sound off.
2. It has a turn: something approaches, breaks, is measured, or is revealed. I can say in one sentence what changes.
3. The last picture is the best or the second best, not a leftover.
4. A frame from the middle would make a good still. "Correct" is not enough: empty paper, cork, or black for half the
   screen needs a reason.
5. Every fact has a source I can open, and the picture agrees with it.
6. The ending says to open moody.tools, and the sound carries through it.

## Comes back or is dropped

- A texture that moves, with no idea. This is a drop, not a fix.
- A first second of logo, title card, place name, or fade from black.
- Text in the red areas, words on screen for less time than it takes to read them, a caption that differs from the voice.
- True peak over -1 dBTP: four of the seven examples have it. A silent tail: all seven have one, 0.8 to 1.3 seconds.
- 720x1280. The examples are that size; a delivery is 1080x1920.
- A missing or incomplete `.json`, or a claim in the video that it does not list.

## Words that would break Moody's promise

- **"Free" beside a video, Blender, or any engine.** moody.tools/ai-video-maker says the 300 free credits are for "your
  first pictures" and "videos come with a plan". The end card both split-chat ads use, "Start free. No card needed.", is
  true of an account but reads as if the film just shown were free. Write "300 free credits for your first pictures", or
  only "Make yours at moody.tools".
- **"I just typed that."** Both split-chat ads say it. The sprint's README forbids suggesting one prompt made the video
  unless a recording shows it. Leave the line out.
- The figures on moody.tools for images, projects, and hours. They are invented: `moody/web/src/landing/proof.ts` says so.
- That the agent quotes a price, asks about a budget, or keeps a total. Only a video's card shows a price, and nothing is
  made until the person presses Generate. (Showrunner's queue; `moody/STUDIO.md`.)
- "Cloud GPU", and any video or image model's name, until the Showrunner says they are settled.
- A chat card or button that the studio does not have. For V35 to V40 I read the code on `main`, not the brief.

## How I judge

`python3 moody/sprint/work/02-gatekeeper/tools/look.py <out folder> <video.mp4>` makes the three pictures and the
measurements I use: one frame a second, the first three seconds, the safe zones, loudness, peak, and silences. Run it
before delivering. A video it flags comes back without my looking further, except for loudness on a `"sound": "draft"`.

About half should pass the first time. A second `fix` names what would make me drop the card.
