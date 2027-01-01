---
name: cutroom
description: Edit video by code in the Cut Room, an engine with no application to click, or with the same commands on your workspace: map footage (a frame a second, scene cuts, a transcript with word times), find its moments, cut vertical clips with captions and a hook, cut narrated explainers with subtitles, a headline, and music, assemble an edit of several clips and take the person's notes on it, lay and master voices, mute swearing, translate, check, and fit to a size. Open it whenever the turn's state names the Cut Room for video edited by code (the default for Social Media and Education), for the edit of any film, episode, commercial, or music video the movie or cinematic skill made, and whenever footage or generated shots have to be cut, captioned, voiced, or measured without a timeline. A motion-graphics video (`cutroom motion`) is the motion skill's.
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.

  This skill is adapted from the skills of gtavi-claudecode
  (drive-narrated-clips, clip-cutter, moment-finder, rule-check, multilang,
  viral-clips, and twitch-reaction), the project the Cut Room's scripts come
  from, and incorporates work covered by the following copyright and
  permission notice:

      MIT License

      Copyright (c) 2026 Bodila51

      Permission is hereby granted, free of charge, to any person obtaining a copy
      of this software and associated documentation files (the "Software"), to deal
      in the Software without restriction, including without limitation the rights
      to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
      copies of the Software, and to permit persons to whom the Software is
      furnished to do so, subject to the following conditions:

      The above copyright notice and this permission notice shall be included in all
      copies or substantial portions of the Software.

      THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
      IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
      FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
      AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
      LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
      OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
      SOFTWARE.
-->

# Cut Room

The Cut Room is a machine with FFmpeg, speech-to-text, a voice-mastering chain, and a set of
scripts that each do one step of an edit. There is no window to click: every edit is a command
you run with `engine_exec`, and what a command prints is what you know.

Two things follow from that, and they shape every recipe here.

- **You cannot watch or hear.** You read contact sheets, check frames, transcripts, and levels.
  The person watches and listens. Measure everything you can, look at frames with `preview` and
  `look: true`, and tell the person what they have to judge by ear.
- **Everything is a default.** The settings below are the ones a maker of these videos settled
  on over many revisions, so start from them. Every one is a parameter: when the person's
  material or their word calls for another look, length, layout, or level, change it, and say
  in a line what you changed and why. Their rules outrank this file.

The detail is in four references. Read the one a step needs before you run it:

| Reference | Read it before |
|---|---|
| [references/inspect.md](references/inspect.md) | verifying an export, a shot or its anchors, or reviewing an opening for audience attention |
| [references/commands.md](references/commands.md) | your first command, and whenever you need a script's parameters, what it prints, or what its failures mean |
| [references/cutting.md](references/cutting.md) | choosing what to keep, where a clip starts, how to frame it, and how to lay voices, for a vertical clip or an explainer |
| [references/editing.md](references/editing.md) | assembling several clips into an edit, and every note the person gives on one: handles, a second more or less, a flip, a swap, a shot replaced or made again, sound, and a movie cut from its chunks |

## What it can do

Answer what it can do from here, without starting an engine; the sections below hold the commands.

- **Edits video with commands**, no application to click: maps footage (a frame for every second, scene cuts,
  a transcript with word times), finds the moments in it, cuts vertical clips with captions and a hook, cuts
  explainers under a narration with subtitles, a headline, and music, horizontal and for a phone, lays and
  masters voices, mutes swearing, checks the result, fits it to a size, and makes another language's version.
- **Keeps an edit of several clips and takes notes on it**, as an editor does for a director: says
  what handles a clip has, gives a second more or takes one off, flips, slows, reframes, swaps,
  removes, or replaces a clip, cuts in a shot made again, dissolves, fades, and lays music, a
  voice, and effects. Each note is one command, and takes under a second. Videos and pictures of
  any size, frame rate, or color standard sit together in one edit.
- **Shows a glimpse first**: every cut is made small and quick, shown, and made in full only when
  the person says it is right, except a video of about a minute or less made whole from the ask,
  or a `cinematic` movie, which is rendered in full and delivered.
- **Renders a cinematic camera rehearsal**, when the person asks for one, from a frame-timed
  plan with `cutroom guide`. The result is a rehearsal, never a deliverable: a 24 fps MP4 with no
  sound yet, and a shot sheet with the opening, middle, and last frame of each shot. Use [the guide
  commands](#cinematic-rehearsals) for revision and shot-only previews.
- **Draws motion-graphics videos** with no footage, in a style made for the video, every piece
  landing on the word of the voice that names it (`cutroom motion`): the `motion` skill has the recipe.
- **Where:** a machine on `cpu`. Your workspace
  has the same commands ([Your workspace or the Cut Room](#your-workspace-or-the-cut-room)).
- **Not here:** YouTube addresses are refused from the engine, nothing speaks or composes in it
  (`generate_audio` makes the lines, the music, and the effects), and the vertical cutter has no music
  or headline (a vertical explainer has them); the rest is in "What is not possible yet".

## When this applies

The turn's state names the Cut Room (`cutroom`) as where a video edited by code is made, or the
person has footage to cut, caption, voice, translate, or measure, or clips to assemble and give
notes on (generated shots, takes, pictures), and no need of a timeline. It is the default way a
Social Media or an Education video is made. It is also where the selected takes of a film, an
episode, a commercial, or a music video are cut together, whichever engine the state names:
the `movie` skill's edit, which starts at
[recipe 7](#7-an-edit-of-several-clips-taken-note-by-note). A `cinematic` movie's chunks are cut
into their shots, with their dialogue and effects apart, as editing.md's "A movie from chunks"
says. An edit that is one step of other
work (a dev diary's cut, a narration laid for another film) runs the same commands on your
workspace, with no engine started.

Not here: which kind of video to make, the hook's wording, the script, and the words of the
post are the `video` skill's. A film's story, look, library, and shots are the `movie` skill's.
A grade, picture laid over picture, a mix on tracks, and a timeline the person cuts on by hand
are FilmCraft's (`filmcraft`). Picture laid over picture for a piece the person only watches (a
label, a card, a wipe, a region of a clip replaced and put back frame for frame) needs no
FilmCraft: it is drawn in code on your workspace, by the `studio` skill's
`references/footage.md`. The cut's voice, music, effects, and ambience are planned with it and
made with `generate_audio`, as the `studio` skill's `references/sound.md` says; sounds found in public
libraries (`cutroom sounds`) and a score written note by note (`cutroom score`) are the `soundcraft`
skill's; where the person wants to shape the music under their film themselves, that is the `scoreroom` skill's. A motion-graphics video drawn in code (an animated explainer, a map story, a story
told with paper puppets) is made here with `cutroom motion`, by the `motion` skill: open it
before the first `cutroom motion` command. A video composed from HTML and animation is
HyperFrames' (`hyperframes`), where the person has switched it on.

## The loop

1. **Map before you cut.** Never cut footage you have not read: sheets, scene cuts, level,
   transcript.
2. **Show and propose:** glimpse a first cut of your recommendation at once, and say what you would keep and why, in the person's words, with the times and what will be
   heard: the voice, the music, the effects, the ambience.
3. **Ask** only what is theirs: which moment, which hook, which voice, whether it posts.
   `ask_user(question, options, recommended)`, one decision a question.
4. **Voice first, then the cut.** The narration sets the length; the footage is fitted to it.
5. **Glimpse, show, ask.** Make the cut small and quick first (`--glimpse`, or `edit NAME
   glimpse`), show it with `preview`, and ask: "Do you like it? Shall I render it in full? It
   takes about N minutes." ([A glimpse before the cut](#a-glimpse-before-the-cut)). On a note,
   change it and glimpse again.
6. **On yes: cut, check, look.** Run the cut in full, run `cutroom check`, then look at frame 1
   and a sheet of check frames yourself. An edit is looked at with `edit NAME sheet` (every
   clip's first and last frame, from its glimpse, each labeled with its clip's number and second) and `edit NAME still N` (one frame at full
   size), and checked only where it holds footage that talks.
7. **Deliver** it once `cutroom inspect FILE --audio required` passes, on a card with nothing to
   choose, kept with `library_keep`, say what to listen for, and record the cut and the rule behind
   every change the person asks for.

Checkpoints, always asked first: a generated picture, a voice or music the proposal did not name,
every cut made in full (the person has seen its glimpse and heard its minutes), replacing a version
the person approved, and anything that leaves the studio. Nothing is posted unless the person asks for
a post (`social_post`).

A video of about a minute or less made whole from the ask, or a `cinematic` movie of up to
three minutes (the `studio` skill's "A video"), skips these, all but the last two: its one voice and one score are chosen, not asked, its glimpse is
your own check, and it is rendered in full and delivered without "Assemble?" or "Render it in
full?"; the person asks for changes after.

## A glimpse before the cut

Whatever the person asks to see, show a glimpse first, and make the cut in full only when they
say so. A glimpse is the same cut, small, from the quickest encoder, with none of the slow work:
it is how a cut is found, note by note, at the least cost in time and machine.

| What is cut | Its glimpse | N, the minutes of the full cut |
|---|---|---|
| A vertical clip | the same `cut` command with `--glimpse`: `jobs/<id>/edits/<name>-glimpse.mp4`, 540 by 960, not listened to for swears | about seven times the clip's length, and four more for its check |
| An explainer | the same `explainer` command with `--glimpse`: `edits/<name>-glimpse.mp4`, 960 by 540, not listened to | about three times its length, and four more for its check |
| An edit of several clips | `edit NAME glimpse`: `edits/<name>-glimpse.mp4`, 640 px on its long side, clean as the full render | `final_render_minutes`, which the glimpse printed after timing a piece of the full render |

1. **Make the glimpse**, with every choice already in the command: the parts, the hook, the
   lines, the voice.
2. **Show it**: `preview(engine_id, path="…-glimpse.mp4", caption=…)`, with no `version`.
3. **Ask**: say in one line that this is a glimpse, small and quick, not the finished cut; then
   `ask_user` "Do you like it? Shall I render it in full? It takes about N minutes." ("under a
   minute" where it is), with "Render it in full" and "Change something first". Never mention
   cost or credits.
4. **On a change, change it and glimpse again**: one change between two glimpses, so the person
   sees what it did.
5. **On yes, make the cut in full**: the same command without `--glimpse`, or `edit NAME
   render`; as a job where N is over three minutes, said first with its parts in order and their
   seconds, so the wait is never silent. Then `check`, your own look at its frames,
   and the delivery card. An edit's render already says its size and frame rate and is
   brought to -14 LUFS, so its `check` is for the one thing nothing has listened to: where the
   edit holds footage that talks, run `cutroom check edits/<name>.mp4 --size WxH --fps F`
   before you show it, with the size and rate the render printed. It listens to the whole edit,
   so start it as a job (5 min 47 s for a 45 s edit with music), and where the edit is longer
   than 60 s give it a `--rules` file that says `max_seconds:`.

A glimpse is never what is posted or kept: a vertical clip's glimpse has not been listened to,
so a swear the full cut would mute can still be heard in it. Say so when the footage swears.

## Your workspace or the Cut Room

Your workspace runs the Cut Room's image on the same `cpu` tier, so
every `cutroom` command, `selkies-modal-job`, and `selkies-modal-download` are there too, and a
cut made in either place is the same cut. What differs is who starts it and who sees it:

| | The Cut Room | Your workspace |
|---|---|---|
| Starting it | `engine_start`, which shows the person its Screen | your first call starts it, in about a minute |
| What the person sees | its Screen, the newest picture or video in the project folder, and your previews | your previews only; never name it or offer to show it |
| One command | `engine_exec`, five minutes at most | `workspace`, five minutes unless its `seconds` gives more, up to the deployment's longest |
| Stopping | `engine_stop` when its work is done; it also stops itself after ten minutes unused | it stops itself after ten minutes unused, and cannot be stopped |

A running job counts as use on both.

- **Start the Cut Room when editing is the job**: a video project, several cuts and rounds of
  notes, long renders run as jobs, the person watching the results arrive on its Screen.
- **Use your workspace when an edit is a step inside other work**: a game project's dev diary, a
  narration laid for an architecture film, a clip measured or checked. Nothing is started and
  nothing is shown but the result.
- **Never both for one piece of work**, and never a second machine for a step the first can do:
  while the Cut Room runs, its steps run there.

The recipes below are written for the engine, as `engine_exec(engine_id, "cutroom ...")`. On your
workspace the same command runs as `workspace(command="cutroom ...", description=...)`, and
`preview`, `engine_files`, `engine_import`, and `library_keep` name `"workspace"` as the engine.

## The engine

```text
engine_start("cutroom", "cpu")
```

The `cpu` tier is the one to use: the scripts run on the CPU, and nothing here was measured on
a GPU tier. It starts in under ten seconds. Its Screen shows the work itself: one full-screen
page with the newest picture or video in the project folder, updating as your commands write
files, a video playing muted in a loop until it rests on a frame after three minutes, a picture
shown whole; before there is one, the page
waits under the engine's name. The person sees results there, never commands, so what they
should look at has to exist as a picture or video in the project folder (a glimpse, a sheet, a
draft render, an export). Tell progress in the conversation, never by pointing the person at a
log, and never open, start, or ask for a terminal window on any engine's screen. Cuts reach the
person as previews, and the finished one on a delivery card.

```text
engine_exec(engine_id, "cutroom")                 lists the scripts, a line each
engine_exec(engine_id, "cutroom cut --help")      one script's manual, then its parameters
engine_exec(engine_id, "cutroom versions")        what the image holds, each part with its source
```

- `cutroom NAME ...` runs in the project folder whatever directory you are in, so **every path
  you give a script is relative to the project folder**: `footage/a.mp4`, `jobs/<id>`.
- Any other command starts in the home directory. Begin it with
  `cd "$(selkies-modal-project)" && ` to work in the project folder.
- `engine_exec` waits five minutes at most. A vertical cut takes about seven times the clip's
  length and its check about four, so a full cut of anything over thirty seconds of output, and
  every batch, runs as a job you start and then wait on:

```text
engine_exec(engine_id, "selkies-modal-job start cut-01 -- cutroom cut jobs/<id> --pick 1 --layout blur --hook 'TEXT'")
engine_exec(engine_id, "selkies-modal-job wait cut-01")       returns as it ends: done, or failed (exit N)
engine_exec(engine_id, "selkies-modal-job log cut-01")        what it printed
```

What goes where in the project folder:

```text
library/<tag>/        what engine_import brought: footage, voice takes, music, art
footage/              footage you downloaded or joined
jobs/<name>-<hash>/   one source's work: transcript.json, candidates.md, edits/<clip>.mp4 .ass .json
narration/<name>/     a laid narration: voice.wav, voice_warm.wav, lines.json
edits/                horizontal cuts and their copies fitted to a size; an edit's render and its glimpse
edits/<name>/         one edit of several clips: its list, its earlier states, its rendered pieces
sheets/<name>/        contact sheets and check frames
```

## Cinematic rehearsals

Use the workspace's `cutroom guide` for
[the cinematic camera rehearsal](../cinematic/references/motion-guide.md), a silent run of gray
shapes made only when the person asks to rehearse camera and timing, in production, after the
film's storyboard; it is never part of the opening. The plan is strict JSON interpreted by
the fixed C++ renderer. Each content revision keeps its own exact plan, shot times, sheet, and
video.

```sh
cutroom guide save ice-lake --plan-file plans/ice-lake.json
cutroom guide review ice-lake
cutroom guide render ice-lake --revision REVISION --shot s04
cutroom guide render ice-lake --revision REVISION
```

See the [three-second sample plan](../cinematic/references/last-train.json).
`save --plan-file -` accepts a plan from standard input. Use the returned hash
wherever `REVISION` appears. When saving a change, pass
`--expect REVISION` with the previous current hash to prevent overwriting
someone's intervening change. `review --revision REVISION` reads a historical
plan and its available renders. Rendering requires the current revision. Pass
`--quality full` for a larger guide. Both presets preserve shot timing and
aspect ratio. Optional `--pass wire`, `--pass depth`, `--pass ids`, and
`--pass clean` views help diagnose framing. Use the default guide pass for
the full rehearsal and provider handoff. The rehearsal's MP4 and sheet paths are
project-relative and become
available after rendering. Rendering the sequence reuses cached unchanged shots.
Show the full current revision to the person before the handoff.

## The recipes

Each line is one `engine_exec` command. Parameters, units, and outputs are in commands.md.

### 1. Bring the footage in

```text
engine_import(engine_id, ["@gameplay"])                       -> library/gameplay/01-<name>.mp4
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && selkies-modal-download '<the link>' --to footage")
engine_exec(engine_id, "cutroom join library/a/01-a.mov library/b/01-b.mov --out footage/both.mp4")
```

Footage the person uploaded is in the library; `engine_import` copies it in. A link they paste,
to a file or to a Google Drive file or folder, downloads with `selkies-modal-download`, which
prints a line of JSON for each file it kept (`path`, `bytes`, `type`), never replaces a file,
and skips one it already has. Where it cannot, it ends with status 1 and a line to pass on: a
Drive file that is not shared with anyone who has the link (ask them to share it so), or a Google
Docs, Sheets, or Slides document, which has no file (ask them to export it). Several recordings
are joined first, and `join` prints the second each one starts at in the joined file.

### 2. Map it

```text
engine_exec(engine_id, "cutroom sheet footage/clip.mp4")
engine_exec(engine_id, "cutroom sheet footage/clip.mp4 --every 0.5 --start 9 --end 12 --tile 6x1 --out sheets/close")
engine_exec(engine_id, "cutroom moments footage/clip.mp4 --top 8")
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && cat jobs/<id>/candidates.md")
engine_exec(engine_id, "cutroom words footage/clip.mp4 --start 10 --end 20")
```

`sheet` prints the scene cuts, black stretches, and the level, and writes
`sheets/<name>/sheet_01.jpg`, one frame a second with its time: look at it
(`preview(engine_id, path="sheets/clip/sheet_01.jpg", caption=..., look=true)`). `moments`
transcribes the whole source, scores every second, and writes the candidates; its first line is
the job folder every later step takes. A level near silence means nobody speaks, and a
transcript of it is invented words.

### 3. A vertical clip

```text
engine_exec(engine_id, "cutroom cut jobs/<id> --pick 1 --layout focus --name <clip> --segments '10.0-18.5,0.5-3.0@2,20.0-24.5' --focus '0:0.5,4:0.62,8.49:0.62,8.5:0.5' --hook 'This fractal never ENDS' --glimpse")
engine_exec(engine_id, "cutroom cut jobs/<id> --pick 1 --layout focus --name <clip> --segments '10.0-18.5,0.5-3.0@2,20.0-24.5' --focus '0:0.5,4:0.62,8.49:0.62,8.5:0.5' --hook 'This fractal never ENDS'")
engine_exec(engine_id, "cutroom sheet jobs/<id>/edits/<clip>.mp4 --at 0.2,3,9,13 --out sheets/<clip>")
engine_exec(engine_id, "cutroom check jobs/<id>/edits/<clip>.mp4 --caption '<the words of the post>'")
```

The first line is the glimpse the person judges; the second, the cut, runs on their yes. 1080 by
1920, 30 frames a second, captions word by word from the transcript, the hook above a 4:5 window
for the whole clip, at -14 LUFS. `--segments` are the parts kept, in source seconds,
joined with jump cuts (`a-b@2` twice as fast, `@0.5` a half-speed replay); `--focus` is where
the window looks over time. Leave `--segments` and `--focus` out and name a `--layout`
(`blur`, the default, `fill`, `facecam`, `react`) for a moment cut whole. The cut mutes every
swear it hears and listens to its own result again.

With voices laid over the footage (reactions, a narrator), lay them first and give the cut
their lines and their track; the footage's own sound stays under them at 30 percent:

```text
engine_exec(engine_id, "cutroom narrate reactions.json --out narration/reactions")
engine_exec(engine_id, "cutroom cut jobs/<id> --pick 1 --layout focus --name <clip> --segments '10.0-18.5' --focus '0:0.5' --lines narration/reactions/lines.json --lines-time output --voice narration/reactions/voice.wav --bed-gain 0.3 --hook 'Nobody expected the ZOOM'")
```

A presenter with a webcam over a screen: `--layout react --cam auto --title 'TEXT'` puts the
face on top, the screen below, and the title on the seam.

### 4. A horizontal explainer

```text
engine_exec(engine_id, "cutroom narrate narration.json --out narration/explainer")
engine_exec(engine_id, "cutroom vo_master narration/explainer/voice.wav narration/explainer/voice_warm.wav --preset studio_warm")
engine_exec(engine_id, "cutroom words library/line-01/01-take.wav --lang en --offset 0.3")
engine_exec(engine_id, "cutroom explainer --src footage/clip.mp4 --segments '0-9@3,10-18.5,20-28' --lines narration/explainer/lines.json --voice narration/explainer/voice_warm.wav --title-words 'EDITED@1.74,BY@2.48,|CODE@2.76' --title-end 4.0 --music library/bed/01-bed.mp3 --out edits/explainer_base.mp4")
engine_exec(engine_id, "cutroom check edits/explainer_base.mp4 --size 1920x1080")
```

1920 by 1080: the parts at their speeds with a speed badge over the fast ones, a subtitle a
sentence, the headline thrown word by word at the seconds `words` printed, music ducked under
the mastered voice. The same `explainer` command with `--glimpse` comes first, and this one on
the person's yes. An opening with a sign that pops in on a word, and a copy fitted to a size:

```text
engine_exec(engine_id, "cutroom key library/sign/01-sign.png art/sign.png")
engine_exec(engine_id, "cutroom reveal edits/explainer_base.mp4 edits/explainer.mp4 --sign art/sign.png@0.3 --end 1.6")
engine_exec(engine_id, "cutroom check edits/explainer.mp4 --size 1920x1080 --ass edits/explainer_base.ass")
engine_exec(engine_id, "cutroom fit edits/explainer.mp4 edits/explainer_page.mp4 --mb 18.2")
```

The same video for a phone, once the horizontal one is approved, is the same `explainer` command
with `--vertical` and another `--out`: 1080 by 1920, a 4:5 window of the picture over a blurred
copy of it, the subtitles under the window, the headline large in the middle, the badges at the
top, and the same sound. `--focus 't:cx,...'` moves the window across the picture as `cut
--focus` does. commands.md has its options.

### 5. Measure and check

```text
engine_exec(engine_id, "cutroom levels edits/explainer.mp4 --spans '4.4-8.8,13-18'")
engine_exec(engine_id, "cutroom check <clip>.mp4 [--size 1920x1080] [--caption 'post text'] [--lang es] [--rules rules.md]")
```

`levels` prints the integrated loudness, the true peak, and the RMS level of each stretch you
name: one where the voice speaks and one where only the music plays tell you how far under the
voice the music sits. `check` prints PASS or FAIL a line and ends with status 1 on any FAIL. Fix
the cause of a failed check and run it again; never argue with it, and never report a clip
whose check you did not read.

### 6. Another language

```text
engine_exec(engine_id, "cutroom translate jobs/<id> --pick 1 --sentences")
engine_exec(engine_id, "cutroom translate jobs/<id> --pick 1 --lang es --text translations/es.json --voice")
```

`--sentences` prints the clip's hook and sentences as JSON. Translate them yourself, write the
same shape to a file in the project folder, and give it back with `--text`. `--voice` has a
stock voice speak the translated hook over the first 2.5 seconds.

### 7. An edit of several clips, taken note by note

```text
engine_exec(engine_id, "cutroom edit teaser add library/gate/01-gate.mp4 library/rider/01-rider.mp4 library/chase/01-chase.mp4")
engine_exec(engine_id, "cutroom edit teaser show")
engine_exec(engine_id, "cutroom edit teaser glimpse")
engine_exec(engine_id, "cutroom edit teaser extend 2 --tail 1")
engine_exec(engine_id, "cutroom edit teaser set 3 --flip h")
engine_exec(engine_id, "cutroom edit teaser replace 1 library/gate/02-gate.mp4")
engine_exec(engine_id, "cutroom edit teaser glimpse")
engine_exec(engine_id, "cutroom edit teaser render")
```

Generated shots, takes, and pictures, in the order they play, each a stretch of its file. `show`
lists every clip with its place, its length, and its handles (how much more of the source there
is before and after it). Each of the person's notes is one command, a glimpse after it makes
again only the clips the note touched (and the small pieces of the clips after one whose number
the note moved), and `render` is the full cut, made on their yes, in the
edit's own size and frame rate at -14 LUFS. editing.md has what each note becomes, what to do
when a clip has no handles, how a shot is made again and cut in, and the sound.

## The settled numbers

Start from these. Each is a parameter of the script named; commands.md has the rest.

| What | Value | Where |
|---|---|---|
| Vertical clip | 1080 by 1920, 30 fps, 15 to 20 s, 30 at most | `cut` |
| Explainer | 1920 by 1080, 30 fps, 30 to 45 s; 1080 by 1920 for a phone | `explainer`, `--vertical` |
| An edit of several clips | its first clip's size and its first video's frame rate | `edit` |
| A glimpse | half the cut's size; an edit's, 640 px on its long side | `--glimpse`, `edit NAME glimpse` |
| Loudness of a finished cut | -14 LUFS, true peak under -1.5 dB; an `edit`'s samples are limited there before its one AAC encode | `cut`, `explainer`, `edit` |
| Loudness of a mastered voice | -16 LUFS, dry, preset `studio_warm` | `vo_master` |
| The footage's own sound under voices | 0.3 in a clip, 0.2 in an explainer | `--bed-gain` |
| Music under a narration | 0.16, ducked further while the voice speaks; about 10 dB under it | `--music-gain`, `edit NAME sound` |
| Reaction voices | spoken 1.25 times as fast (1.3 for a montage), a color a speaker: `FFFFFF`, `8FE6FF`, `FF9AD2` | `narrate` |
| Captions | capitals, three words at most, the spoken word yellow, centered at 1420 px in the focus layout | `cut` |
| Captions against text in the footage | 1180 to sit above it, 1540 to sit below it | `--cap-y` |
| Hook | above the window for the whole clip in the focus layout; 2.6 s in the others | `--hook-secs` |
| Speed | walking, menus, and editor work at 2 to 4 times with a badge; the point itself at 1; small text at 0.5 | `--segments a-b@N` |
| Explainer subtitles | a sentence at a time, 84 characters at most, raised 150 px to clear an interface | `explainer` |
| An opening reveal | signs pop in over 0.28 s on their words, gone by 4.0 s; the narration starts at 4.0 | `reveal` |
| A copy for a 20 MB limit | 18.2 MB, two passes | `fit --mb` |
| A swear | muted from 0.25 s before the word; left out of captions, never starred | `cut` |

## Taste

The rules a cut is held to. cutting.md has each with its reason and how to do it.

- **Frame 1 is the hook's subject, moving.** Start the clip where the subject first appears;
  cut the seconds before it.
- **Cut only where the footage cuts.** A segment starts and ends on a scene cut `sheet` printed,
  never in the middle of a shot. Skip black.
- **Every key word lands on its shot.** When a voice names a thing, that thing is on screen.
- **No dead seconds.** Two seconds in which nothing changes become a jump cut or a speed-up.
- **End on the payoff, at its peak.** No outro.
- **Nothing the viewer needs is cropped.** A face, the action, text in the footage: move the
  window with `--focus`, the captions with `--cap-y`, or drop the shot.
- **A caption says what was said.** Where the footage shows its own subtitles, write the lines
  out and pass them with `--lines`; a wrong caption is worse than none.
- **The voice is on top.** Music and the footage's sound sit well under it, and you prove it
  with `levels`, since you cannot hear it.
- **No swear word is heard or read**, in the language the clip is in. Give `--lang` its
  language: listening for the wrong one hears swears nobody said and mutes clean dialogue.

## Time

The engine runs on the `cpu` tier for every minute it is open, working or not. Start it when
there is footage to map, and stop it (`engine_stop`) when the cuts are approved or you are
waiting on the person for more than a few minutes; the project folder keeps everything, and a
new engine opens on it in seconds. The scripts call no outside service. Voices, music, and
pictures are `generate_audio`'s and `generate_image`'s.

Measured on the `cpu` tier, with a 30 s 1080p source, over two runs; the `--glimpse` and `edit`
rows on four cores, the most that tier uses:

| Step | Time |
|---|---|
| Starting the engine | under 10 s |
| `sheet` of a 30 s source | 6 s |
| `moments`, with the transcript, of a 30 s source | 6 s |
| `words` for one take or ten seconds | 7 to 9 s |
| `narrate`, `vo_master`, `key`, `chime`, `levels` | 1 to 3 s each |
| `cut`, a 14 s vertical clip with its own swear check | 85 to 115 s |
| `cut --glimpse`, the same clip | 16 s |
| `cut`, an 8.5 s clip under narration | 60 s |
| `cut --layout react`, a 10 s clip, camera found by itself | 70 to 85 s |
| `check` of a 14 to 20 s cut | 50 to 100 s |
| `explainer`, 19.5 s with music and a headline | 55 to 75 s |
| `explainer --glimpse`, the same | 6 s |
| `reveal` over it | 15 to 19 s |
| `fit`, two passes over 19.5 s | 14 to 17 s |
| `join` of 42 s of 1080p | 24 s |
| `clean`, 30 s | 35 s |
| `edit`, one note (`add`, `trim`, `extend`, `roll`, `slip`, `split`, `move`, `remove`, `replace`, `set`, `sound`, `fade`, `undo`) | under 1 s |
| `edit glimpse`, nine 1080p clips, 40 s, the first time | 5 to 7 s |
| `edit glimpse` after one note | 2 to 4 s |
| `edit glimpse` after a note that moves the clips' numbers, eleven clips | 6 to 8 s |
| `edit render`, the same edit at 45 s, the first time | 20 s |
| `edit render` after one note | 3 to 5 s |
| `edit sheet` with the glimpse current, `edit still` | 1 to 3 s; a sheet of 41 clips, 8 s |
| `edit glimpse` and `edit render`, 41 clips, 2:46, the first time | 22 s and 50 to 80 s |
| `edit glimpse` and `edit render` of that edit after one note | 4 to 9 s and 9 to 12 s |
| `check` of an 8 s edit with one spoken line | 34 s |
| `check` of a 45 s edit with music and one spoken line | 5 min 47 s |

Most of a cut's time is the swear check, which listens to the result with two speech models.
Say before a batch how long it will take: about seven times a clip's length for a vertical cut,
about three times for an explainer, and about four times for a check, up to eight where music
plays under the words. An edit has no listening in it and keeps the pieces it rendered that it
still uses, so its time is the clips a note changed; the glimpse measures the full render on
the machine and prints it.

## What is not possible yet

- **YouTube refuses the engine.** `cutroom moments <a YouTube address>` fails with "Sign in to
  confirm you're not a bot" from the engine's address. Ask the person for the file, or for a
  link to a file. Addresses of other sites yt-dlp reads may work; one of archive.org did.
- **A cloud drive other than Google Drive** is read only where its link is a direct link to the
  file. If it downloads a page instead of the video, `cutroom sheet` will say it cannot read it:
  ask for an upload.
- **Nothing speaks here.** `narrate` lays takes that exist. Generate each line with
  `generate_audio` (`kind: "speech"`), keep it in the library, and bring it in with
  `engine_import`. `narrate --check` hears each take against its text, so a line said wrong is
  made again before anything is cut to it.
- **Machine translation is refused from the engine's address** (`translate --langs`): translate
  the sentences yourself and pass them with `--text`.
- **`translate` follows only a clip cut whole from its transcript**, with the blur, fill, or
  facecam layout. A clip with jump cuts or laid voices is translated by cutting it again with
  translated `--lines`.
- **The vertical cutter (`cut`) has no music, headline, or speed badge.** Those are the
  explainer's: a narrated video for a phone is `explainer --vertical`.
- **`reveal` pops one or two signs or words**, not more and not both kinds in one call, over a
  video of either shape.
- **The face finder needs a face that stays put**: a webcam box over a screen. A presenter
  filling the frame is answered `none`, and the cut falls back to the blur layout and says so.
- **Nothing is posted unless the person asks.** `social_post` posts to a social connected in the
  project, each post approved by them; otherwise you hand over the file and the words.
- **You do not hear.** Every choice between sounds, and every "does this sound right", is the
  person's.

## Hand-offs

**In.** Footage, voice takes, music, and art arrive as library entries: `engine_import(engine_id,
tags)` copies each entry's media to `library/<tag>/NN-<name>` and answers with the paths.
Generated speech and music are `generate_audio`'s (`save_to` a library section, then import by
tag); a sign or a logo for an overlay is `generate_image`'s, asked for on a flat pure green
background, or magenta when the art is green, and cut out here with `cutroom key`. The person's
real logo is never generated: it is their upload or a file of their brand kit's `@brand` entry
(the `brand` skill), laid as it is. From another
running engine, `engine_send(from_engine_id, path, engine_id)` carries a file across; from a
folder of the project that an earlier engine wrote, it is simply there.

**Out.** A finished cut is an H.264 MP4 with AAC sound. Confirm it with
`engine_files(engine_id, "jobs/<id>/edits")` before anything depends on it.

- To the person: a cut they are still judging is a `preview` with a `version`; the finished
  cut is a delivery card with nothing to choose, kept with `library_keep`, and the words of the
  post beside it.
- To FilmCraft, for a cut that goes on with color, a mix, or other shots: copy the master into
  the hand-off folder, then start FilmCraft, which opens on the folder and imports it. A
  FilmCraft that is already running gets it with `engine_send`.

```text
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && mkdir -p handoff/cutroom-to-filmcraft && cp edits/explainer.mp4 handoff/cutroom-to-filmcraft/explainer-v1.mp4")
```

- To the library, as the piece's kept version: that is the `video` skill's step, with
  `library_upsert` and the person's approval.

## Show your work

The person sees the conversation, not your commands. Show:

```text
preview(engine_id, path="sheets/clip/sheet_01.jpg", caption="The footage, a frame a second", look=true)
preview(engine_id, path="sheets/<clip>/frames.jpg", caption="Frame 1 and three more of the cut", look=true)
preview(engine_id, path="edits/teaser-glimpse.mp4", caption="A glimpse of the cut with the rider flipped: small and quick")
preview(engine_id, path="jobs/<id>/edits/<clip>.mp4", caption="The clip with the new hook; listen for the voices over the music", version="Rough cut")
preview(engine_id, paths=["edits/explainer_v1.mp4", "edits/explainer_v2.mp4"], caption="Before and after the music came down", compare=true)
```

- A contact sheet or check frames with `look: true` is how you see the footage and your cut.
  Make check frames with `cutroom sheet <file> --at <seconds>`: always frame 1, the frame a hook
  or a title lands on, and one of every caption position you changed.
- A finished cut goes with a `version` ("Rough cut", "v2"), so the person's Latest panel plays
  it. Check frames and sheets are steps, not versions: give them `step: true` and no `version`.
  A glimpse is neither: it is shown for the person to judge, with no `version` and no `step`.
- `preview` tells you the file's length, size, loudness, and peak. They should agree with
  `cutroom levels`.
- Say in the caption what changed and what to listen for. One preview a stage, not a command.
