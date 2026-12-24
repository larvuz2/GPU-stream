<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The Cut Room's commands

Every script, with its parameters, what it writes, what it prints, and what a failure means.
Each is run as `engine_exec(engine_id, "cutroom NAME ...")`, or on your workspace as
`workspace(command="cutroom NAME ...")`, in the project folder, so every path is relative to
that folder. `cutroom NAME --help` prints a script's own manual and parameters on the
machine you are driving, which is the truth if this file and the machine ever differ.

Times are seconds, with decimals. Positions on a frame are pixels from the top left of the
output. A fraction is 0 to 1 of the picture's width or height.

## Reading footage

### `sheet`: contact sheets, scene cuts, black, level

```text
cutroom sheet VIDEO [--out sheets/NAME] [--every 1] [--start S --end E] [--tile 8x8] [--width 320] [--scene 0.3]
cutroom sheet VIDEO --at 2.3,3.3,4.85 [--out sheets/NAME] [--width 480]
```

| Parameter | Meaning |
|---|---|
| `--every` | seconds between frames; 1 maps a whole video, 0.5 reads a stretch closely |
| `--start`, `--end` | the stretch of the source, in its seconds |
| `--tile` | columns by rows of frames on one sheet; more frames than that make more sheets |
| `--scene` | how much the picture has to change to count as a cut; lower finds more |
| `--at` | check frames at these seconds on one picture, instead of sheets |

Writes `sheets/<name>/sheet_01.jpg`, `sheet_02.jpg`, and `footage.json`; with `--at`,
`sheets/<name>/frames.jpg`. Each frame carries its second in the source in its corner. Prints:

```text
{"video": "footage/test.mp4", "duration": 30.0, "start": 0.0, "end": 30.0,
 "sheets": ["sheets/test/sheet_01.jpg"], "every": 1.0,
 "scene_cuts": [10.0, 20.0], "black": [],
 "sound": {"mean_db": -24.3, "max_db": -5.8, "lufs": -17.4}}
```

`scene_cuts` are the seconds a new shot starts: the only places to start or end a segment.
`black` is each stretch of black as `[start, end]`. `sound` is null for a file with no sound;
a mean far below -40 dB is a recording in which nobody speaks. With `--at` it prints
`sheets/<name>/frames.jpg (4x2)`, the grid's columns by rows.

Fails with `command failed (1): ... ffprobe ...` and FFmpeg's words for a file it cannot
read ("Invalid data found when processing input"), which is also what a download that saved a
web page instead of a video looks like.

### `moments`: a transcript and the moments worth cutting

```text
cutroom moments SOURCE [--top 8] [--min 15] [--max 40] [--chat chat.json] [--max-minutes 90]
```

`SOURCE` is a file or a web address yt-dlp reads. `--min` and `--max` bound a moment's length
in seconds; `--max-minutes` is how much of a long address is downloaded. Prints:

```text
job: jobs/test-7273873a
2 candidates -> jobs/test-7273873a/candidates.md
```

The job folder is what `cut` and `translate` take. In it: `transcript.json`
(`[{"w": "Welcome", "s": 0.85, "e": 1.45}, ...]`), `candidates.json`, `candidates.md`, and for
an address `source.mp4`. `candidates.md` reads:

```text
## 1. 0:10-0:18 (8s) score 3.97
why: loudness spike, hype words
> Wait, what is that? No way, look at this fractal zoom.
```

The number after `##` is what `--pick` takes. A job is made once: run `moments` again on the
same source and it reuses the sound and the transcript. To cut a stretch that is not a
candidate, give `cut` any `--pick` with `--start` and `--end`, or with `--segments`.

Fails with `command failed (1): ... yt_dlp ...` and the site's words where an address is
refused.

### `words`: every word and when it is said

```text
cutroom words MEDIA [--lang en] [--model medium] [--start S --end E] [--offset 0] [--vad] [--out words.json]
```

Prints the language and one word a line, `start  end  word`, in the media's own seconds:

```text
language: en (1.00)  words: 11
   0.30    0.72  This
   0.72    0.94  is
```

`--offset` adds seconds to every time: give it the second a narration take starts on the
timeline, and the times printed are the output's, ready for `explainer --title-words` and
`reveal --sign`. `--lang` forces the language (leave it out and the model guesses, printing
how sure it is). `--model small` is quicker and hears less. `--out` writes the words in the
transcript's form.

### `clean`: the swears heard in a file

```text
cutroom clean MEDIA [--lang en]
```

Prints each as `(start, end, 'word')` and a count. It is what `cut` and `check` listen with.

### `facecam`: where a presenter's webcam is

```text
cutroom facecam VIDEO [--start S --end E] [--json out.json] [--debug out.jpg]
```

Prints one line, ending in the box as `--cam x:y:w:h` fractions:

```text
cam: bottom-right 25% x 44% (confidence 1.0; face stable in 12/12 frames, ...) -> --cam 0.733:0.525:0.250:0.444
```

or `no webcam found (...) -> use the blur layout`. `--debug` writes a frame with the box drawn
on it: look at it once before trusting an automatic crop. A line starting `[ WARN:` is the
picture library's own and means nothing here.

### `levels`: loudness, peak, and the level of stretches

```text
cutroom levels FILE [--spans "4.4-8.8,13-18"]
```

```text
{"file": "edits/explainer.mp4", "lufs": -13.6, "lra": 15.8, "true_peak_db": -0.7,
 "mean_db": -18.4, "max_db": -0.7,
 "spans": [{"start": 4.4, "end": 8.8, "rms_db": -15.8}, {"start": 13.0, "end": 18.0, "rms_db": -28.4}]}
```

`lufs` is the integrated loudness, `true_peak_db` the highest peak. A span where the voice
speaks against a span where only music plays is how far under the voice the music is: here 12.6
dB.

## Making sound

### `narrate`: lay spoken takes on a timeline

```text
cutroom narrate SPEC.json --out narration/NAME [--check [--lang en]]
```

The spec is a file you write into the project folder:

```text
{
 "gap": 0.1,
 "tempo": 1.25,
 "speakers": {"A": {"color": "FFFFFF"}, "B": {"color": "8FE6FF"}, "C": {"color": "FF9AD2"}},
 "lines": [
  {"at": 0.1, "who": "A", "audio": "library/r1/01-take.wav", "text": "Wait, what is that?", "caption": "Wait… what is THAT?"},
  {"at": 2.0, "who": "C", "audio": "library/r2/01-take.wav", "text": "No way!", "caption": ""},
  {"audio": "library/r3/01-take.wav", "text": "It just keeps going.", "gain": 0.8}
 ],
 "sounds": [
  {"audio": "library/whoosh/01.wav", "at": 2.8, "gain": 0.2, "length": 3.0, "fade": 1.0}
 ]
}
```

| Key | Meaning |
|---|---|
| `audio` | the take, a path in the project folder; required for every line |
| `text` | what the take says; the caption unless `caption` is given |
| `caption` | what is shown; `""` makes a shout or a laugh that needs none and may overlap others |
| `at` | the output second the line starts; left out, right after the line before it |
| `who` | a speaker of `speakers`, for its caption color (and its own `tempo`) |
| `tempo` | speed, pitch kept: for the spec, a speaker, or one line |
| `gain` | a line's volume, 1 as it is; 0.5 is 6 dB quieter |
| `gap` | seconds left after a captioned line before the next may start |
| `master` | true runs an older broadcast chain with a little room over the lines; prefer `vo_master` |
| `sounds` | sounds that are not speech, laid into the same track as they are (below) |

A sound is `audio`, its path; `at`, the output second it starts (default 0); `gain`, its volume
(default 1); `length`, the seconds of it that play (default all of it); and `fade`, the seconds
its end fades over (default none). A sound is not trimmed of silence, not sped up, never
captioned, may lie under anything, and moves no line. It joins the track after the `master`
chain, so its `gain` is the level you hear.

Writes `<out>/voice.wav` (48 kHz mono), `<out>/lines.json`, and `<out>/cache/` (each take,
trimmed, kept by its content, so laying again is free and sounds the same). Prints where each
line landed, which is how you learn the narration's length:

```text
  0.10-  1.09  Wait… what is THAT?
  2.00-  2.44  (no caption)
  2.80-  5.80  (sound) library/whoosh/01.wav
voice: narration/reactions/voice.wav (7.3s)
```

A captioned line never overlaps another: one whose `at` is too early is moved after the line
before it, and the printed time shows it. Fails with `no such take: PATH` for a missing file,
`no such sound: PATH` for a missing sound, and `a line has no audio` for a line without one.

`--check` then hears each take as it was trimmed, before any `tempo`, with the speech model
`words` uses, and compares it with its `text`, one line per take:

```text
01 library/r1/01-take.wav: ok
02 library/r2/01-take.wav: said "gate" heard "gait"
03 library/r3/01-take.wav: said "going" heard nothing
04 library/r4/01-take.wav: no text, not judged
```

Case, punctuation, apostrophes, and dashes do not count, and in English "42" matches
"forty-two" (numbers from 100 up are compared as written). The track and `lines.json` are
written either way; the status is 1 when any take differs. Have that line made again before
you cut to it, unless what was heard is a name the model cannot know. `--lang` forces the
language heard, as for `words`.

### `vo_master`: a studio voice

```text
cutroom vo_master IN.wav OUT.wav [--preset studio_warm]
```

Presets: `studio_warm` (no pitch change; the default), `studio_deep` (one semitone lower),
`studio_deeper` (two), `broadcast` (EQ and compression only). The result is 48 kHz mono at -16
LUFS, dry. Prints the output's path. Measure before and after with `levels`.

### `chime`: the sound of a reveal

```text
cutroom chime sfx/reveal_chime.wav [--seconds 3]
```

A synthesized three-second chime, the same every time. `reveal` makes it by itself unless told
otherwise, so you need this only to use the sound elsewhere.

## Cutting

### `cut`: a vertical clip

```text
cutroom cut jobs/<id> --pick N [--name STEM] [--layout blur|fill|focus|facecam|react]
    [--start S --end E] [--segments "a-b,c-d@2"] [--focus "t:cx,t:cx"]
    [--hook "TEXT"] [--hook-secs S] [--captions word|bubble|none] [--cap-y PX] [--font "Archivo Black"]
    [--lines lines.json] [--lines-time source|output] [--voice voice.wav] [--bed-gain 0.3]
    [--cam auto|x:y:w:h] [--title "TEXT"] [--title-style box|outline] [--title-secs S]
    [--trim-bottom 0.15] [--lang en] [--allow-profanity] [--glimpse]
```

| Parameter | Meaning |
|---|---|
| `--pick` | the candidate's number; its start and end unless `--start`, `--end`, or `--segments` say otherwise |
| `--name` | the output's file stem; `clip_<pick>` unless given. Give every clip its own |
| `--layout` | `blur` (default): the whole picture over a blurred copy. `fill`: cropped to fill. `focus`: a 4:5 window over the blurred copy, 1350 px tall from y 320, hook above. `facecam`: the camera on the top 38%. `react`: the face on a 730 px panel on top, the screen below |
| `--segments` | parts kept, in source seconds, in the order they play; `@2` twice as fast, `@0.5` half speed. Captions from the transcript follow them |
| `--focus` | focus layout: `output second:center x` keyframes, x from 0 (left) to 1; the window glides between them. Two keyframes 0.01 s apart switch hard, which is what a jump cut wants |
| `--hook` | the line on the white box at the top; 3 to 9 words fit. `--hook-secs`: seconds it stays, 0 for the whole clip (the focus layout's default; 2.6 elsewhere) |
| `--captions` | `word`: three words at a time, the spoken one yellow. `bubble`: each group once in a white bubble. `none` |
| `--cap-y` | the captions' center, px from the top. Defaults: fill 1380, blur 1460, focus 1420, facecam 1120, react 1560 |
| `--font` | the caption and hook face; Inter Black unless given, Archivo Black is also installed |
| `--lines` | captions written out, `[[start, end, "text", "RRGGBB"?], ...]`: the footage's own subtitles word for word (source seconds), or `narrate`'s `lines.json` with `--lines-time output` |
| `--voice` | a narration track laid over the clip, with the footage's own sound under it at `--bed-gain` |
| `--cam` | facecam and react: `auto` finds the webcam; else its box as fractions |
| `--title` | react layout: the title on the seam, `box` (black on a white band) or `outline` (white with a black outline, for 3 to 6 words) |
| `--trim-bottom` | drop this fraction of the source's bottom first: burned-in subtitles, a caption bar |
| `--lang` | the language spoken, for the swear check |
| `--allow-profanity` | keeps swears in sound and captions; only on the person's word |
| `--glimpse` | the same clip small and quick, to show before the cut is made: 540 by 960 from the quickest encoder, and no listening for swears. Every other parameter means what it means in the cut |

Writes `jobs/<id>/edits/<name>.mp4`, `.ass` (the captions), `.json` (its facts), and with
`--segments` `<name>.src.mp4` (the joined parts). Prints:

```text
clean: heard [], captions [], muted []
jobs/test-7273873a/edits/fractal.mp4
```

`heard` is each swear found in the sound and `muted` the windows silenced. After the render it
listens again; `clean: still heard [...]` means it muted more and made the sound again, up to
four times, and `clean: WARNING swears still heard after 4 rounds; do not post this clip` means
exactly that. `skipped: no presenter's face over the screen in this moment` is the react layout
refusing footage without a webcam box: pick another moment or another layout.
`facecam: no stable face found (...), using the blur layout` is the facecam layout falling back.

With `--glimpse` it writes `jobs/<id>/edits/<name>-glimpse.mp4`, `.ass`, and `.json` and nothing
else, so a finished cut of the same name stays as it is; it prints the glimpse's path alone, and
its facts say `"clean": false`. Its captions leave swears out as the cut's do, but its sound is
not muted: a glimpse is for the person to judge, never the file that posts.

### `explainer`: an explainer, horizontal or vertical

```text
cutroom explainer --src FOOTAGE --segments "a-b@3,c-d" --lines narration/NAME/lines.json
    --voice narration/NAME/voice_warm.wav --out edits/NAME.mp4
    [--title-words "THE@4.72,MAP@5.18,|GOT@5.66,BIGGER@5.92" --title-end 7.0]
    [--title "TEXT" --title-start S] [--tag "TEXT"]
    [--labels "NEW AREA@2-5;SECOND TRY@9-12"] [--speed-word SPEED] [--crop x:y:w:h]
    [--vertical [--focus "0:0.3,10:0.7"]]
    [--music FILE --music-gain 0.16] [--bed-gain 0.2] [--lang en] [--glimpse]
```

| Parameter | Meaning |
|---|---|
| `--segments` | as for `cut`; a part faster than 1 gets a yellow badge, "3× SPEED", while it plays |
| `--speed-word` | the word on that badge, for a video in another language: `--speed-word VELOCIDAD` reads "3× VELOCIDAD" |
| `--labels` | more badges in the same style, each `TEXT@a-b` from second `a` to second `b` of the output, `;` between them. A badge on screen while another is takes the row under it |
| `--crop` | the part of the footage's picture kept, `x:y:w:h` as fractions of its width and height, the form `cut --cam` takes, before it is fitted to the frame: `0:0:1:0.93` drops a task bar along the bottom 7%. A box of another shape than the frame leaves black bars beside the picture in the horizontal: `0:0:0.93:0.93` keeps the shape |
| `--lines`, `--voice` | what `narrate` wrote, the voice mastered. Each line is shown as sentence subtitles |
| `--title-words` | a headline thrown word by word: each `WORD@second`, `|` before a word starts a new line, all gone at `--title-end`. 232 px, gold with a brown outline (150 px in a vertical). A narration line that starts while it is up gets no subtitle |
| `--title`, `--tag` | a small title at the top left for 4.6 s from `--title-start`, and a label above it (in a vertical, in the window's top left corner). Off unless given |
| `--vertical` | the same explainer for a phone, 1080 by 1920, with the same sound: a 4:5 window of the picture, 1080 by 1350 with its top at y 285, over a blurred, darkened copy of it (the window and fill of `cut --layout focus`); two rows of badges above the window (a third lies over its top edge), the subtitles under it, the headline across its middle |
| `--focus` | with `--vertical`: where the window's center is, as `cut --focus` takes it, `t:cx` keyframes of output seconds and a fraction of the width, gliding between them and holding outside them; the middle unless given. The window never leaves the picture |
| `--music` | looped under everything at `--music-gain`, faded in and out, ducked while the voice speaks |
| `--bed-gain` | the footage's own sound |
| `--glimpse` | the same explainer small and quick, to show before the cut is made: 960 by 540 (540 by 960 with `--vertical`) from the quickest encoder, written beside `--out` as `<name>-glimpse.mp4`, and not listened to |

A vertical is the horizontal's command with `--vertical` and another `--out`; every other option
means what it means there, and the sound is the same mix, of the same length.

Writes the video, `<out>.ass`, and `<out>.src.mp4`. Prints, after listening to the result:

```text
edits/explainer_base.mp4 19.5s, fast parts [(0.0, 3.0, 3.0)], swears heard: none
```

Status 1 where a swear is heard: find it with `clean`, and change the take or the footage.
With `--glimpse` it writes `<name>-glimpse.mp4` and `<name>-glimpse.ass` and prints
`edits/explainer_base-glimpse.mp4 19.5s, fast parts [(0.0, 3.0, 3.0)], a glimpse: not listened to`.

### `reveal`: an opening with signs or words

```text
cutroom reveal IN.mp4 OUT.mp4 --sign art/first.png@1.9 [--sign art/second.png@2.75] --end 4.0
    [--chime auto|FILE|none] [--chime-gain 0.6]
cutroom reveal IN.mp4 OUT.mp4 --text FIRST@1.9 [--text "SECOND WORD@2.75"] --end 4.0
    [--color "#F4C542"] [--outline "#3B2314"] [--chime auto|FILE|none]
```

Each sign is a picture with transparency and the second it pops in. `--text` draws a word as
type in its place: Inter Black in `--color` with a thick `--outline` and a soft shadow, gold on
dark brown unless given, popped as a sign is. One kind per call: `--sign` and `--text` are not
mixed. One sits in the middle; two are stacked. The places follow the video's size: over 1920
by 1080, the first at y 300 and 880 px wide, the second at y 780 and 1060 px wide; over 1080 by
1920, larger for a phone, the wider one spanning 85% of the width (y 752 and 762 px, y 1168 and
918 px). A word is set in a face of 221 px over a 1920 by 1080 video and 191 px over a 1080 by
1920 one, and narrowed to its place where it is longer.
`IN` can be any size, a vertical explainer included. The video behind is dimmed and blurred until
`--end`. The chime starts with the last sign; `--chime none` leaves a sound that already has
one alone. Prints the output's path.

### `key`: cut a picture out of green or magenta

```text
cutroom key IN.png OUT.png [--color auto|green|magenta] [--low 40] [--high 120]
```

Prints `art/sign.png 1200x400 keyed from green`. A pixel is opaque below `--low` of the key
color and clear above `--high`. Fails saying the corners are neither green nor magenta when
the background is not flat: pass `--color`, or have the art made again on a flat one.

### `join`: several recordings as one source

```text
cutroom join FIRST SECOND [MORE...] --out footage/both.mp4
```

```text
{"out": "footage/both.mp4", "size": "1920x1080",
 "clips": [{"clip": "footage/test.mp4", "offset": 0.0, "seconds": 30.0},
           {"clip": "footage/stream.mp4", "offset": 30.0, "seconds": 12.0}]}
```

A second read off the second clip's own sheet is `offset` later in the joined source.

### `fit`: a copy at a chosen size

```text
cutroom fit MASTER.mp4 OUT.mp4 [--mb 18.2] [--audio-kbps 160] [--preset slow]
```

Prints `edits/explainer_page.mp4 3100k 8010727 bytes (8.0 MB)`: the video bit rate it used and
the size written. Aim a little under a limit. It refuses a target that leaves the picture under
150 kb/s.

### `translate`: a clip in another language

```text
cutroom translate jobs/<id> --pick N [--name STEM] --sentences
cutroom translate jobs/<id> --pick N [--name STEM] --lang es --text translations/es.json [--voice] [--hashtags "#a #b"]
```

`--sentences` prints what to translate:

```text
{"hook": "This fractal never ENDS", "sentences": ["Wait, what is that?", "No way, look at this fractal zoom."]}
```

Write the same shape, translated, with as many sentences, and pass it with `--text` and its
`--lang`. Writes `edits/<name>_<lang>.mp4`, `.ass`, and `<name>_<lang>.post.md` (the translated
hook as post text). `--voice` adds a stock voice speaking the hook, for `es`, `pt`, `de`, `ru`,
`fr`, `it`, `pl`, `tr`, `ja`, `ko`, `ar`, and `hi`. Fails naming the two counts when the file's
sentences do not match the clip's.

### `edit`: an edit of several clips

```text
cutroom edit                                   the edits this project has
cutroom edit NAME [show]                       the edit as a table
cutroom edit NAME add FILE... [--in S] [--out S] [--at N] [--note TEXT]
cutroom edit NAME add CHUNK --shots [--expect 0,4,9.5] [--chunk LABEL] [--scene 0.3]
cutroom edit NAME trim N [--head S] [--tail S]
cutroom edit NAME extend N [--head S] [--tail S]
cutroom edit NAME roll N S
cutroom edit NAME slip N S
cutroom edit NAME split N AT
cutroom edit NAME move N TO
cutroom edit NAME remove WHICH
cutroom edit NAME replace N FILE [--in S] [--out S] [--note TEXT] [--keep-dialogue] [--dialogue FILE]
    [--effects FILE] [--music FILE]
cutroom edit NAME take N K
cutroom edit NAME set WHICH [--speed X] [--reverse|--forward] [--flip h|v|hv|none] [--fit|--fill]
    [--zoom Z] [--push P] [--x X] [--y Y] [--brightness B] [--contrast C] [--saturation S]
    [--warmth W] [--volume V] [--hold-head S] [--hold-tail S] [--dissolve S]
    [--text TEXT] [--text-at top|center|bottom] [--note TEXT]
cutroom edit NAME sound FILE --as music|voice|sfx [--clip N] [--offset S] [--from S] [--volume V]
    [--fade-in S] [--fade-out S]
cutroom edit NAME sound LETTER [--remove] [the same options]
cutroom edit NAME stems WHICH|--chunk LABEL [--dialogue FILE] [--effects FILE] [--music FILE] [--offset S]
    [--dialogue-volume V] [--effects-volume V] [--music-volume V] [--remove dialogue|effects|music|all]
cutroom edit NAME lane footage|dialogue|effects|music [--volume V] [--mute|--unmute]
cutroom edit NAME fade [--in S] [--out S]
cutroom edit NAME size WxH|9:16|16:9|21:9|1:1|4:5
cutroom edit NAME undo
cutroom edit NAME glimpse [--clips A-B]
cutroom edit NAME sheet
cutroom edit NAME still N [--at S] [--last]
cutroom edit NAME render
cutroom edit NAME at TIME
cutroom edit NAME shot N [--pad S]
cutroom edit NAME show --json
```

`N` is a clip's number as `show` prints it. `WHICH` is a number, a range `2-5`, or `all`. Every
time is in seconds as they play on screen, except `--in` and `--out` of `add` and `replace` and
the `S` of `slip`, which are seconds of the source file. `FILE` is a video, a still picture of
any kind FFmpeg reads (PNG, JPEG, WebP, BMP, TIFF, TGA), or the word `black`.

| Verb | What it does |
|---|---|
| `add` | appends clips, or inserts them before clip `--at`. With `--shots`, one chunk of a generated movie as one clip a shot, labeled `s01`… and the chunk `c01`… unless `--chunk` names it; `--expect` gives the planned shot starts, each snapped to a cut found within 0.4 s or kept unconfirmed; its JSON line lists every boundary (`at`, `frame`, `planned`, `detected`, `confirmed`), `unplanned`, `edges`, and `flashes`. `--in` and `--out` go with one file. A video is used whole, a picture for 3 s, and `black` for 1 s unless `--out` says. The first clip makes the edit and sets its size, and the first video its frame rate (30 until there is one); where that video's frame rate varies, as a phone's or a screen recording's does, the edit takes the standard rate at or above its average (24, 25, 30, 50, or 60) |
| `trim` | takes seconds off the head or the tail, a hold first |
| `extend` | adds seconds at the head or the tail from the source's handles |
| `roll` | moves the cut after clip N later by S, earlier when S is negative; one clip grows, the next shrinks, and the edit keeps its length |
| `slip` | shows a part of the take S seconds later, earlier when negative; the clip keeps its place and its length |
| `split` | cuts clip N in two, AT seconds into it. A sound laid on the clip goes with the part it starts in |
| `move` | clip N becomes clip TO |
| `remove` | takes clips out. A sound laid on one stays where it sounds |
| `replace` | another source in the same place for the same length, from the source's start unless `--in` says, the old take kept (`take`). Keeps the dissolve, the text, the note, the volume, and the sounds laid on the clip; drops what was chosen for the old picture (speed, direction, flip, framing, color, holds) and names what it dropped. A new source shorter than the place is used whole, and the sentence says how much shorter the clip is |
| `take` | makes take K of clip N the one it plays, in the same slot; take 0 is the first |
| `stems` | separated sound in place of the clips' own, cut with the picture, wav or mp3 at any rate; `--chunk` gives it to every shot of a chunk |
| `lane` | levels or mutes a lane (footage, dialogue, effects, music) for the whole edit; footage is a clip's own sound where it has no stems |
| `at` | the shot at a time (`43`, `0:43.2`, `1:02:10`) as JSON: its entry, its `seconds`, its stems, its neighbors; a time on a cut belongs to the later shot |
| `shot` | cuts a shot out for regeneration, exact to the frame: `edits/NAME/shots/<id>/` with `clip.mp4`, `first.png`, `last.png`, `previous.png`, `next.png`, and `dialogue.wav` where it has a dialogue stem; `--pad` adds source either side where there is some |
| `set` | sets what the options name on every clip `WHICH` names |
| `sound` | lays a sound file over the edit (26 at most, `A` to `Z`; stems spend none of them), or with a letter changes or removes one laid before |
| `fade` | fades the whole edit in from black and out to black, picture and sound; each fade is at most as long as its clip, the first or the last, plays alone: its length less a dissolve beside it |
| `size` | the edit's size, `WxH` or `9:16` (1080x1920), `16:9` (1920x1080), `21:9` (1920x822), `1:1`, `4:5`; every clip is framed to it again |
| `undo` | takes back the last change; run again, the one before it |
| `glimpse` | the small quick render and the time the full one would take; `--clips 3-5` for a stretch of the edit |
| `sheet` | one picture of every clip's first and last frame, taken from the glimpse, which it first makes current for the whole edit |
| `still` | one frame of clip N as it plays, at the edit's size, with no label: `--at` seconds into the clip, or `--last` |
| `render` | the full render |

| `set` option | Meaning |
|---|---|
| `--speed` | 0.25 to 4; 0.5 plays twice as long. The sound keeps its pitch. The source stretch stays, so the clip's length changes |
| `--reverse`, `--forward` | plays the clip backward, sound as well. Refused for a clip whose frames would take over 1.5 GB to hold: split it |
| `--flip` | `h` mirrors left and right, `v` top and bottom, `hv` both, `none` takes it off |
| `--fit`, `--fill` | `fit` (as added) shows the whole picture, with black bars where its shape differs from the edit's; `fill` covers the frame and crops |
| `--zoom` | 1 to 4, closer for the whole clip, without moving |
| `--push` | 0.5 to 2: how many times larger the picture ends than it starts, a slow move in over the clip; below 1 it moves out, and 1 takes it off |
| `--x`, `--y` | 0 to 1: the point of the picture kept in view when it is cropped, and that a push moves toward; 0.5 is the center |
| `--brightness` | -0.5 to 0.5; 0 as shot |
| `--contrast` | 0.5 to 2; 1 as shot |
| `--saturation` | 0 to 3; 1 as shot, 0 black and white |
| `--warmth` | -1 to 1; 0 as shot, above it warmer, below it cooler |
| `--volume` | 0 to 4: the clip's own sound; 0 mutes it |
| `--hold-head`, `--hold-tail` | seconds the first or the last frame is frozen for, in silence |
| `--dissolve` | seconds over which the clip before mixes into this one, picture and sound; at most half of the shorter of the two. The two overlap, so the edit is that much shorter. A clip cut shorter afterwards keeps as much of the dissolve as still fits. Set over a stretch that starts at clip 1, it goes on the clips after it, since nothing comes before the first |
| `--text`, `--text-at` | one line of white text on the clip, at the `bottom` unless said; `--text ''` takes it off |
| `--note` | your words for the clip, shown in the table |

| `sound` option | Meaning |
|---|---|
| `--as` | `music` is laid at 0.16 and pushed down while a `voice` speaks; `voice` and `sfx` at 1 |
| `--clip` | lays it on clip N, so it moves with that clip; without it, it stays at its time in the edit |
| `--offset` | seconds after the clip's start, or the edit's; below 0 it starts before, and what falls before the edit's start is not heard |
| `--from` | seconds into the sound file it starts from |
| `--volume` | 0 to 4 |
| `--fade-in`, `--fade-out` | seconds; a sound longer than the edit is cut at the edit's end, and `--fade-out` fades it into whichever end comes first |

A verb that changes the edit prints one sentence, then the table:

```text
The edit fades in over 0.5 s and out over 1 s; it is 0:45.0.
teaser: 9 clips, 0:45.0, 1920x1080 at 24 fps, fades in 0.5 s and out 1 s
 #  at      length  head  tail  source                          in     out    what
 1  0:00.0  3.5     0.5   1.0   library/shots/01-pattern.mp4    0.5    4.0    the pattern
 2  0:03.5  4.0     1.0   0.0   library/shots/02-fractal.mp4    1.0    5.0    the fractal
 3  0:07.5  5.0     0.0   0.0   library/shots/03-gradient.mp4   0.0    5.0    flipped
 4  0:12.5  5.0     0.0   0.0   library/shots/04-life.mp4       0.0    5.0
 5  0:17.5  10.0    0.0   0.0   library/shots/05-bars.mp4       0.0    5.0    0.5x
 6  0:27.0  5.0     0.0   0.0   library/shots/06-plasma.mp4     0.0    5.0    dissolve 0.5
 ...
 9  0:42.0  3.0     any   any   library/art/card.png            -      -      end card
 A  0:00.0  40.0    music library/sound/bed.mp3 at 0.16, from 0.0
 B  0:03.8  3.4     voice library/sound/line.wav at 1, from 0.0, on clip 2
```

The first line is the edit: its clips, its length, its size and frame rate, and its fades where
it has any. `at` is where the clip starts in the edit and `length` how long it plays. `head` and
`tail` are its handles: the seconds of source before its in and after its out, as they would
play at its speed (`any` for a picture and for `black`). `what` is its note and everything set
on it, a dissolve as long as it plays now. A sound's row has its letter, when it is first heard,
and how long it sounds. A source that is no longer there says `missing` in its row, one whose
file no longer reads as a video or a picture `unreadable`, and one whose file became shorter
than the clip `source now 3.2 s`; no render is made until the first two are put back, replaced,
or removed, and the third cut in again (`replace`) or removed.

A note the edit cannot take is refused: one sentence that says what there is and the ways out,
status 1, and the edit as it was.

```text
Clip 4 has no tail handle, not 2 s. Freeze its last frame (set 4 --hold-tail 2) or slow it down (set 4 --speed 0.71).
Clip 3 has 0.4 s of tail handle, not 1 s. Take the 0.4, freeze its last frame for the rest (set 3 --hold-tail 0.6), or slow it down (set 3 --speed 0.8).
The cut after clip 2 can move at most 0.5 s earlier: clip 3 has no more head handle.
Clip 2 has 0.5 s of take after its out, not 1 s. Slip it 0.5 s at most, or shorten it first (trim 2 --tail 0.5).
Clip 5 can dissolve for 1 s at most, half of the shorter clip it joins.
There is no clip 12; the edit has 9.
The edit can fade out over 3 s at most, the time its last clip plays alone.
```

One command works on an edit at a time. A command sent while a render or a glimpse of the same
edit is still running waits for it, up to a minute, and then runs, so notes sent together all
land; one that waited the whole minute is refused, and is run again when the render has ended.
`show` only reads the edit and answers at once, during a render as well.

`glimpse`, `sheet`, and `render` print a line for each piece they look at, and they and `still`
a JSON line last:

```text
piece 1 of 10: clip 1, 3.5 s, made in 0.7 s
piece 2 of 10: clip 2, 4.0 s, kept
...
piece 6 of 10: clip 5 and 6, 0.5 s, made in 0.4 s
{"edit": "teaser", "glimpse": "edits/teaser-glimpse.mp4", "seconds": 45.0, "made": 7, "reused": 3, "took": 3.9,
 "final_render_seconds": 20, "final_render_minutes": 1}
{"edit": "teaser", "render": "edits/teaser.mp4", "seconds": 45.0, "size": "1920x1080", "fps": "24", "made": 10,
 "reused": 0, "took": 19.1}
{"edit": "teaser", "sheet": "edits/teaser/frames.jpg", "clips": 9}
{"edit": "teaser", "still": "edits/teaser/stills/clip-2-95.png", "clip": 2, "frame": 95}
```

A **piece** is one clip, or the dissolve between two, rendered once and kept: `made` counts the
pieces rendered now and `reused` the ones kept from before, so a render after one note makes
that clip's piece and joins the rest, and `glimpse --clips A-B` makes the stretch the note
touched alone. `seconds` is the length of what was rendered and `took` the seconds it took. The
glimpse is the edit with its long side at 640, with nothing drawn on it, since it is what the
person is shown; the sheet labels each frame with its clip's number and its second in the edit.
`final_render_seconds` is its measure of the full render on this machine, from two seconds of
one piece of it, and `final_render_minutes` the same in whole minutes, 1 at least. Both renders are brought to -14 LUFS, and every clip to the same
color standard (Rec. 709) whatever its source is, so a picture, a phone video, and a generated
shot sit together.

Writes, all in the project folder:

```text
edits/<name>/edit.json       the edit
edits/<name>/history/        its earlier states, for undo
edits/<name>/pieces/         the rendered pieces
edits/<name>/frames.jpg      the sheet
edits/<name>/stills/         the frames taken out
edits/<name>/shots/<id>/     a shot cut out by `shot`
edits/<name>/timeline.json   the timeline the page draws, written after every verb
edits/<name>/bars.json       each stretch of sound's bars on that timeline, measured once
edits/<name>-glimpse.mp4     the glimpse
edits/<name>.mp4             the full render
```

### `minifilm`: a mini film from its plan, stills, clips, and takes

```text
cutroom minifilm check RUN
cutroom minifilm refs RUN
cutroom minifilm stills RUN
cutroom minifilm build RUN [--preview]
```

A mini film is a vertical short, 1080 by 1920 at 24 fps and 10 to 90 s long, cut from
generated clips, each made from its still, with short spoken lines as subtitles. `RUN` is its
folder: `plan.json`, `refs/cast.png`, `shots/sNN.png`, `clips/sNN.mp4` for every shot that is
not a still, `vo/sNN.wav` for every shot with a line, and the score the plan names. Nothing here
generates or spends; the `cinematic` skill's short shots make the pictures, takes, and score
first.

| Subcommand | Meaning |
|---|---|
| `check` | the plan's problems, a sentence each, status 1; else the timeline, a row per card and shot with its start, its seconds, and its line, the length, each shot a line lengthened, a warning where the shot count is outside 5 to 16, and the files still missing |
| `refs` | cuts `refs/cast.png` by the plan's `cast_sheet` (`cols` by `rows`, `order` row by row), each cell inset by 1.5%, into `refs/<person>.png`; the cells are found by the flat gutters between them, so a margin or a table round the grid is left out, else the sheet is divided evenly and it says so; prints which, then each path |
| `stills` | a line per shot, `ok`, `no still`, or the flat black or white band along an edge to make again full-bleed; writes `out/stills.jpg`, the stills labeled with their ids. Status 1 on a band |
| `build` | the film: refused with the problems, or the missing files, first; prints the shot-count warning and builds. Writes `out/video.mp4` and `out/cover.jpg` |
| `--preview` | with `build`: the same film at 540 by 960 from the quickest encoder, `out/preview.mp4`, no cover |

The plan's rules: shot ids `s01`, `s02`, ... and unique; people's ids lowercase, at most four;
each shot 1.5 to 8 s; a line's `who` one of the people; the `title` on the last shot only; no
`card` on the first shot, since the film opens on a picture; the film 10 to 90 s with its cards
(2 s of black each, before their shots); and every shot but at most one a clip, not
`"still": true`, unless the plan sets `"asked_for_stills": true` because the person asked for a
film of stills. A plan with more stills is refused with the shots to make clips of named:
`3 of the 12 shots are stills, and a mini film moves: ... Make the clips of s04, s09 in one
step, ...`. A line starts 0.2 s
into its shot, and a shot plays at least its take plus 0.4 s: a longer take lengthens it, and
`check` and `build` print `s02 plays 3.62 s, not 3, to hold its line's 3.19 s take.` A clip is
slowed by up to 15% to fill its shot, then held on its last frame. `move` is `push`, `pull`,
`drift`, or `none` (push, drift, pull, drift in turn where left out), wider over a still.

The look is the film's own: lifted soft blacks, warm highlights, a little less color, a warm
glow round the brightest parts, a vignette, and moving grain heaviest in the shadows. The words
are IM FELL English: a line white and small at 78% of the height with a soft shadow, a card in
italic in the middle, the title small and spaced in the middle of the last shot, the `mark`
smaller and fainter at the bottom throughout. The film opens on its first picture at full
brightness, never on black, and fades out to black over its last 1.5 s.
The takes are brought to one level with a little room; the score is laid by `align` (`end`
finishes with the film) at `gain_db` (-14 unless given), its start faded in, and dips 6 dB under every line; `amb`
lays rain or room tone made from noise under its shots; the mix is brought to -15 LUFS and
faded in over 0.3 s.

Prints, after any lengthened shot:

```text
out/video.mp4: 1080x1920, 24 fps, 20.62 s, 6 shots, mix -25.3 LUFS before leveling to -15, rendered in 42 s
out/cover.jpg: the frame at 1.50 s, brightness 99 of 255
```

The cover is the middle of the first shot that is not dark, so it is never a black frame; the
film's own first frame is its first shot, so light that shot too. A
full build takes about twice the film's length on a four-core machine (a 50 s film about
100 s, inside the five minutes `engine_exec` gives; a slower machine runs it as a job), and a
preview about two fifths of it. `out/work/` keeps the mix and the subtitles.

### `offsets`, `splice`, `composite`, `same`, `lag`: frame-exact work on footage

```text
cutroom offsets SOURCE RUN [X:Y:W:H]
cutroom splice SPEC.json OUT.mkv
cutroom composite ORIGINAL OTHER ALPHA RATE TAGS SOUND OUT.mkv [START FRAMES]
cutroom same ONE TWO
cutroom lag SOURCE FINISHED [SECONDS] [MOST]
```

How many frames late a generated run is against its source, shot by shot (`offsets`); a
lossless master assembled shot by shot from several inputs (`splice`); one picture laid over
another where a mask says, the rest left exact (`composite`); two pictures compared plane for
plane by frame index (`same`); and how many samples late a sound is (`lag`). The `studio`
skill's `references/footage.md` has the method they serve and what each printed on measured
footage; read it before the first of these commands.

## Drawing

### `motion`: a motion-graphics video drawn in code

```text
cutroom motion styles
cutroom motion kinds STYLE
cutroom motion new STYLE --name NAME [--horizontal] [--from TIMING.json] [--force]
cutroom motion time motion/NAME --voice FILE --script FILE.txt [--lang en] [--words WORDS.json]
cutroom motion check motion/NAME
cutroom motion stills motion/NAME [--count 12 | --at F,F,...] [--glimpse]
cutroom motion render motion/NAME [--glimpse] [--workers N]
cutroom motion piece PICTURE --look halftone|paper|silhouette --out FILE.png
cutroom motion preview STYLE [--horizontal] [--at F,F,...] --out FILE.jpg
cutroom motion icons QUERY [--limit 8]
cutroom motion style new NAME [--base STYLE] [--code] [--force]
cutroom motion style from PICTURE [PICTURE ...] --name NAME [--base STYLE] [--force]
cutroom motion style show NAME
cutroom motion directions motion/NAME --styles A,B,C [--at F,F,...] [--count 4] [--out DIR]
```

One world drawn in a style, a camera that moves across it, and every piece cued on a word of
the voice, all from the scene file `motion/NAME/scene.json`. A style is a built-in (`map`,
`words`, `board`, `sketch`, `chart`, `theater`, `shadow`) or the project's own, kept in
`motion/styles/NAME.json` with an optional `NAME.py` beside it: `style new` writes one to fill
in, `style from` measures a first one from reference pictures, and `style show` prints how it
resolves. `directions` draws one scene's frames in several styles, one row a style, into
`motion/NAME/directions/directions.jpg`, so a look can be chosen before the voice exists. `time` writes the voice's words with their frames,
`check` prints the scene's problems a line each, `stills` draws a labeled sheet of frames, and
`render` writes `motion/NAME/NAME.mp4` with the voice and the sound mixed, printing its
estimated minutes first (`--glimpse` writes `motion/NAME/NAME-glimpse.mp4` at half size).
`icons` lists the line icons whose names match a word, for the `sketch` style. The `motion`
skill has the recipe, the styles, and the scene file, and its `references/styles.md` how to make
a style; open it before the first of these commands.

## Checking

### `check`: the final check

```text
cutroom check CLIP.mp4 [--size 1080x1920] [--fps 30] [--caption "post text"] [--lang en]
    [--rules rules.md] [--lufs -17:-13] [--ass CAPTIONS.ass] [--allow-profanity] [--any-length]
```

```text
PASS  resolution 1080x1920  [1080x1920]
PASS  fps about 30  [30.00]
PASS  has audio
PASS  duration 7-60s (default)  [14.3s]
PASS  loudness -17 to -13 LUFS  [-13.8 LUFS]
PASS  no swearing in the audio
PASS  no swearing in the captions
PASS  no swearing in hook and post caption
PASS  rules file  [none given, defaults used (NOT a rules check)]
RESULT: PASS
```

Status 1 on any FAIL. `--size 1920x1080` for a horizontal cut. `--fps 24` for a cut at another
rate than 30, which an `edit` of 24-frame footage is; it reads a fraction as an edit prints
one (`--fps 30000/1001`). A cut shorter than 7 s or longer than 60, as an edit often is, fails
on its length unless `--rules` names a file that says otherwise; `--any-length` passes any
length where no rules file is given, for a video as long as its story (a `motion` video is as long
as its voice). `--caption` is the words of the post, which are read for swears and for what the
rules ask. `--ass` names the captions where they are not beside the clip under its own name (a
`reveal`'s output: the `.ass` of the video it was laid over). `--rules` is a text file with any
of these lines, for a platform's or a campaign's terms:

```text
min_seconds: 15
max_seconds: 60
required_hashtags: #a #b
required_mention: @someone
banned_terms: free download, giveaway
```

The check passes what it measures. That the hook is true, the crop keeps what matters, and the
voice sounds right are yours and the person's to judge.

## Long commands

`engine_exec` gives a command five minutes, and `workspace` the same unless its `seconds` gives
more. Longer work is a job, on either:

```text
selkies-modal-job start NAME -- cutroom cut jobs/<id> --pick 1 --layout blur --hook 'TEXT'
selkies-modal-job status NAME        NAME  running|done|failed (exit N)  started <time>  <command>
selkies-modal-job status             every job
selkies-modal-job log NAME           the last 40 lines it printed
selkies-modal-job stop NAME
```

A job keeps the engine awake while it runs, and its log is kept with the workspace. Names are
letters, digits, `.`, `_`, `-`.
