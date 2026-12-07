<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# From an idea to the finished video

Every step on the Cut Room, as the commands you run. Each line is one
`engine_exec(engine_id, "...")`; `cutroom` commands run in the project folder, so every path is
relative to it. `cutroom motion --help` prints the command's own manual on the machine, which is
the truth where this file and the machine differ. NAME is the video's short name, letters,
digits, and dashes (`lisbon-1497`); everything it needs lives in `motion/NAME/`.

## 1. Start the engine

```text
engine_start("cutroom", "cpu")
engine_exec(engine_id, "cutroom motion styles")
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && mkdir -p motion/NAME")
```

## 2. The words

What the person brought decides where you start.

**An idea.** Write the script yourself, or hand the `story` agent the idea, the style, and who it
is for. One short sentence a beat, said the way one person tells another; the first sentence is
the hook (the `storytelling` skill). Where the style shows facts (`map`, `chart`, `board`), hand
`research` every date, number, place, and name with the sentence it is in, and use only what
comes back with a source; keep the sources, since a chart shows them. Show the script and get a
yes before any voice is made.

**A script.** Use it as it is. Offer a change to what it says once, as a suggestion.

**A voice-over** the person uploaded: it is in the library under the tag the upload gave.

```text
engine_import(engine_id, ["@voiceover"])                         -> library/voiceover/01-<name>.<ext>
engine_exec(engine_id, "cutroom words library/voiceover/01-<name>.<ext> --lang en")
```

Where they gave no script, the words `words` heard are the script: write them out a sentence a
line, fix the names it misheard, and show them to the person to confirm before you go on.

Write the script, exactly as spoken, into the scene folder:

```text
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && cat > motion/NAME/script.txt <<'TXT'\nIn 1497 four ships left Lisbon.\n...\nTXT")
```

## 3. The voice

Skip to the mastering where the person brought a voice-over.

1. **Choose it by ear.** Hand `sound` the script's first line, to be read by three voices that
   suit the story (calm and plain for an explainer; warm for a fable; low and slow for a
   mystery), and show them as tiles that play (the `cards` skill, "Sounds, compared by ear").
   Say what it costs first.
2. **Make it in parts**, a paragraph a take, in the chosen voice with the same `style` line each
   time, so a part said wrong is made again on its own:
   `generate_audio(prompt=<the paragraph>, kind="speech", voice=..., style=..., save_to={"section": "Voice", "name": "NAME part 1", "tag": "@NAME-vo-1"})`.
   Write numbers and names the way they are said ("fourteen ninety-seven"); the script file
   keeps the words the voice says.
3. **Bring the parts in and lay them**, one after another, and hear each against its text:

```text
engine_import(engine_id, ["@NAME-vo-1", "@NAME-vo-2", "@NAME-vo-3"])
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && cat > motion/NAME/voice.json <<'JSON'\n{\"gap\": 0.4, \"lines\": [{\"audio\": \"library/NAME-vo-1/01-<name>.wav\", \"text\": \"<part 1>\"}, ...]}\nJSON")
engine_exec(engine_id, "cutroom narrate motion/NAME/voice.json --out narration/NAME --check --lang en")
```

`--check` prints `ok` or what it heard instead for each part; make a part that differs again
before you go on, unless what was heard is a name the model cannot know.

**Master it** into the scene folder, where the scene looks for it:

```text
engine_exec(engine_id, "cutroom vo_master narration/NAME/voice.wav motion/NAME/voice.wav --preset studio_warm")
engine_exec(engine_id, "cutroom vo_master library/voiceover/01-<name>.<ext> motion/NAME/voice.wav --preset studio_warm")
```

The first line for a voice you laid, the second for the person's own.

## 4. The timing

```text
engine_exec(engine_id, "cutroom motion time motion/NAME --voice motion/NAME/voice.wav --script motion/NAME/script.txt --lang en")
```

Writes `motion/NAME/timing.json`: every word of the script with the frame it is said on, heard
by the speech model and matched to the script, so a misheard word still has its frame. The
video's length is the voice's, plus a short tail: say it to the person now.

## 5. The plan, for one OK

Read the style's reference, then plan the beats against the timing: what each sentence shows,
the word each piece lands on, and where the camera is. Show it in one card and wait for the yes.
The table is the plan; the person reads it, not the scene file.

```json
{
  "title": "Lisbon, 1497: the plan",
  "components": {"type": "stack", "children": [
    {"type": "text", "text": "Map Story, vertical, 0:48. Each piece lands on the word in the Lands on column."},
    {"type": "table", "columns": ["#", "At", "Said", "Shown", "Lands on", "Camera"], "rows": [
      ["1", "0:00", "In 1497 four ships left Lisbon.", "Lisbon pinned; 1497 in cut-out numbers", "Lisbon, 1497", "Close on Lisbon"],
      ["2", "0:04", "They sailed south, around the tip of Africa.", "A dashed route runs down the coast and around the Cape", "south, Africa", "Pulls back to the Atlantic"],
      ["3", "0:09", "...", "...", "...", "..."]]},
    {"type": "field", "id": "notes", "label": "Anything to change?", "lines": 2}]},
  "submit": "Draw it like this",
  "waits": true
}
```

A change they ask for goes into the table and the card is shown again; once they say yes, keep
the table in the project's plan.

## 6. The scene

```text
engine_exec(engine_id, "cutroom motion new map --name NAME")
engine_exec(engine_id, "cutroom motion kinds map")
```

`new` writes `motion/NAME/scene.json`, a skeleton at 1080 by 1920 (`--horizontal` for 1920 by
1080) that already points at `timing.json` beside it and the voice that timing was heard from
(`voice.wav` where there is no timing yet). `kinds` prints every kind
of piece the style takes, with its fields. For `words`, `cutroom motion new words --name NAME
--from motion/NAME/timing.json` writes a whole first draft from the timing, which you then edit.

Write the scene from the plan: every row of the table becomes its beat, its camera key, and its
pieces, each with an `at` and an `until` cued on a word (`{"word": "lisbon", "off": -2}`).
Write the file the way the script was written (`cat > motion/NAME/scene.json <<'JSON'`). The
style's reference has its kinds with examples.

## 7. Check and look

```text
engine_exec(engine_id, "cutroom motion check motion/NAME")
engine_exec(engine_id, "cutroom motion stills motion/NAME --count 12")
preview(engine_id, path="motion/NAME/stills.jpg", caption="Twelve frames of the plan, labeled by beat", look=true, step=true)
```

`check` prints one problem a line and ends with status 1 on any: a word the timing does not
have, a piece with no end or one that does not draw, a number that is not one or is out of
bounds (a frame is at most 3840 px a side, at most 60 frames a second), a sound that is neither
a built-in sound nor a file of the scene's sound folder, a voice or music that is not a plain
audio file, text closer than the safe margin to any edge (in both shapes) or in a vertical
frame's unsafe top and bottom, a stretch where nothing moves. Fix each and run it again until it
prints none.

`stills` draws frames across the video into one labeled sheet (frame, time, beat);
`--at 120,240` draws the frames you name. Look at it yourself: can every word be read at phone
size, is anything cut off, is each piece where its beat says? Fix the scene and draw the stills
again before anything moves.

## 8. The glimpse, then the video

```text
engine_exec(engine_id, "cutroom motion render motion/NAME --glimpse")
preview(engine_id, path="motion/NAME/NAME-glimpse.mp4", caption="A glimpse of the whole video, small and quick")
```

Half size, quick, with the voice and the sound. `render` runs `check` first and, while it
finds a problem, prints them as `check` does and stops before writing anything. Show it with
`preview` and no `version`, say in a line that it is a glimpse, small and quick, and ask: "Do
you like it? Shall I render it in full? It takes about N minutes", N being what `render`
printed for the full video. On a note, change the scene, check, and glimpse again.

On their yes, the full render. `render` prints its estimated minutes first, with as many
workers as the machine's CPUs and free memory allow; anything over three minutes runs as a job:

```text
engine_exec(engine_id, "selkies-modal-job start NAME -- cutroom motion render motion/NAME")
engine_exec(engine_id, "selkies-modal-job wait NAME")
```

It writes `motion/NAME/NAME.mp4`, with the voice and the sound mixed.

## 9. Check the video and deliver it

```text
engine_exec(engine_id, "cutroom sheet motion/NAME/NAME.mp4 --every 2 --out sheets/NAME")
engine_exec(engine_id, "cutroom check motion/NAME/NAME.mp4 --size 1080x1920 --any-length")
```

`sheet` is the contact sheet of the finished video: look at it. `check` gets the video's size
(`--size 1920x1080` for a horizontal one) and `--any-length`, since a motion video is as long as
its voice; a long one's check runs as a job. Fix the cause of a FAIL and check again.

```text
preview(engine_id, path="motion/NAME/NAME.mp4", caption="Lisbon, 1497: the whole story, 0:48", version="v1")
preview(engine_id, path="sheets/NAME/sheet_01.jpg", caption="The video, a frame every two seconds", step=true)
```

Say what to watch and listen for: a word that lands late, a label that is hard to read, the
sound under the voice. On their notes, change the scene, glimpse, render, and show `v2`. Once
they approve a version, keep it in the library:
`library_keep(engine_id, path="motion/NAME/NAME.mp4", save_to={"section": "Videos", "name": "NAME", "tag": "@NAME"})`.

## Music and sound

The scene's `sounds` is `"synth"` by default: soft slaps, marker squeaks, typing, and whooshes
made on the machine and laid under the voice on each piece's arrival. `"none"` turns them off.
A piece's `sound` is a built-in name (`slap`, `marker`, `type`, `scribble`, `whoosh`, `slide`,
`pop`) or a file of the scene's own sound folder, never a path. Music is a file in the scene
folder, `"music": "music.mp3"`, or `{"file": "music.mp3", "gain": 0.16}` to set its level: generate it
with `generate_audio(kind="music", instrumental=true, ...)` once the length is known, bring it
in with `engine_import`, and copy it into `motion/NAME/`.

## A picture as a piece

No style needs a picture, but a picture the person brings, or one generated elsewhere in the
project, can become one:

```text
engine_exec(engine_id, "cutroom motion piece library/harbor/01-harbor.jpg --look halftone --out motion/NAME/harbor.png")
```

`--look halftone` is a printed cut-out, `paper` a flat paper cut, `silhouette` a shadow for
`shadow`. Never a real person's face or a brand's logo.
