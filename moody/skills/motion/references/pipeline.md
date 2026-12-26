<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# From an idea to the finished video

Every step on the Cut Room, as the commands you run. A video of about a minute or less runs
straight through, as the `studio` skill's "A video" says: the script is shown as the work starts,
and the voice, the plan, the stills, and the glimpse are yours to settle and look at, not
questions. Where a step below waits on the person, that is for longer work, or for a person who
said they want to direct each step. Each line is one
`engine_exec(engine_id, "...")`; `cutroom` commands run in the project folder, so every path is
relative to it. `cutroom motion --help` prints the command's own manual on the machine, which is
the truth where this file and the machine differ. NAME is the video's short name, letters,
digits, and dashes (`lisbon-1497`); everything it needs lives in `motion/NAME/`, and the
project's own styles in `motion/styles/`.

## 1. Start the engine

```text
engine_start("cutroom", "cpu")
engine_exec(engine_id, "cutroom motion styles")
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && mkdir -p motion/NAME motion/styles")
```

`styles` lists the ready-made styles and the project's own, marked `(project)`; a project style
that fails to load is listed with its error.

## 2. The words

What the person brought decides where you start.

**An idea.** Write the script yourself, or hand the `story` agent the idea, the feel the person
wants, and who it is for. One short sentence a beat, said the way one person tells another; the first sentence is
the hook (the `storytelling` skill). Where the video shows facts, hand `research` every date,
number, place, and name with the sentence it is in, and use only what comes back with a source;
keep the sources, since a chart shows them. Show the script before any voice is made, in the
message that starts the work; in longer work, wait for their yes.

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

## 3. The style

Two or three directions, drawn as a few frames of the person's own opening beat, shown before
any voice is made. [styles.md](styles.md) has every field of a style file and what its Python
file may do.

**Their pictures first.** A picture the person attached is a library entry: look at it with
`library_look`, then bring it in.

```text
engine_import(engine_id, ["@ref"])                               -> library/ref/01-<name>.png
engine_exec(engine_id, "cutroom motion style from library/ref/01-<name>.png --name ref-look")
```

`style from` takes one picture or several and writes `motion/styles/ref-look.json`: the colors by
role, a light or dark field, the grain, hard or soft edges, and a guessed weight of type. It
prints what it measured and what it could not: the fonts, the layout, and the motion are yours
to set by looking at the picture. `--base STYLE` starts it from a ready-made style's kinds and
world.

**A style of your own**, from words:

```text
engine_exec(engine_id, "cutroom motion style new calm-paper --base sketch")
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && cat > motion/styles/calm-paper.json <<'JSON'\n{...}\nJSON")
engine_exec(engine_id, "cutroom motion style show calm-paper")
```

`style new` writes the file with every field filled in and a note on each (`_palette`, `_fonts`,
`_looks`, and the rest); edit it to the look you described in words. `--code` also writes
`motion/styles/NAME.py` with one example kind, for what data cannot say. `style show` prints the
style as it resolves: its base, its colors, its fonts, its texture, and its kinds. A style's name
is lowercase letters, digits, dashes, and underscores, never a ready-made style's name. A
ready-made style needs no file: name it as it is.

A `motion/styles/NAME.py` is code, and it runs on every motion command that loads its style
(`styles` alone reads only the JSON). One you did not write, from an uploaded archive or a
project someone shared, you read in full before running any motion command in that project.

**The opening beat**, as a scene of its own, in kinds every candidate has (`text`, `shape`,
`picture`, `backdrop`, `ink`, and the rest that `kinds` marks shared):

```text
engine_exec(engine_id, "cutroom motion new ref-look --name NAME")
engine_exec(engine_id, "cutroom motion kinds ref-look")
```

Write the first beat into `motion/NAME/scene.json`, cued on the words of `script.txt`. This scene
grows into the whole video later, so write it as you mean to keep it.

**Draw the directions**:

```text
engine_exec(engine_id, "cutroom motion directions motion/NAME --styles ref-look,calm-paper,words --count 4")
```

No voice is needed: the timing is made up from `script.txt`; `cutroom motion time motion/NAME
--script motion/NAME/script.txt --seconds 20` spreads it over the length the person asked for
first. It writes one sheet a style, `motion/NAME/directions/ref-look.jpg` and so on, and all of
them in one named by its rows, `directions-ref-look-calm-paper-words.jpg`, so drawing one style
again never overwrites the sheet they chose from.

Directions that should differ in layout as well as look are scenes of their own: write each
beat into its own folder, named for its style (`motion/page`, `motion/poster`, each with that
`"style"`), and `cutroom motion directions motion/page motion/poster motion/collage` puts them
on one sheet, `motion/directions/directions-page-poster-collage.jpg`, a row a scene, with each
row's own sheet beside it (`motion/directions/page.jpg`). A scene in a folder named otherwise
names its row `FOLDER-STYLE`. Where
a style lacks a kind the scene uses, it draws the rest and prints which kinds it lacks: rewrite
those pieces in shared kinds, or drop that candidate. A color the scene names that a style lacks
is drawn in a fallback and printed too: name the shared roles (`paper`, `ink`, `accent`,
`sheet`, `on-sheet`) in this scene.

Look at every sheet yourself before the person does: can every word be read at phone size, does
the accent stand out from the field, is anything lost in the texture? Fix the style and draw it
again until each one holds. Then show them on one card, and say beside it in the message which
you recommend and why:

```json
{
  "title": "Which direction?",
  "components": {"type": "stack", "children": [
    {"type": "pick", "id": "style", "columns": 3, "options": [
      {"value": "ref-look", "label": "Your screenshot", "image": "a", "note": "Follows your picture closely"},
      {"value": "calm-paper", "label": "Calm paper", "image": "b", "note": "Soft paper, hand-drawn lines"},
      {"value": "words", "label": "Bold words", "image": "c", "note": "Big type on a dark field"}]},
    {"type": "field", "id": "notes", "label": "Anything to change?", "lines": 2}]},
  "submit": "Use this look",
  "waits": true,
  "media": [{"name": "a", "engine_id": "ENGINE", "path": "motion/NAME/directions/ref-look.jpg"},
            {"name": "b", "engine_id": "ENGINE", "path": "motion/NAME/directions/calm-paper.jpg"},
            {"name": "c", "engine_id": "ENGINE", "path": "motion/NAME/directions/words.jpg"}]
}
```

Set the scene's `"style"` to the one they chose. A note ("warmer", "less busy", "the type from
B with the colors of A") goes into that style's file, and the one style is drawn again with
`directions --styles NAME` and shown once more. A ready-made style they want changed becomes a
project style with it as its `base`.

## 4. The voice

Skip to the mastering where the person brought a voice-over.

1. **Choose it.** Where the account has a voice of its own, it is the voice: say so in a few
   words. Where it has none, the narrator question comes first, with "Use your own voice" as its
   first option; the `studio` skill's `references/own-voice.md` has it, the reading card, and the
   call that makes and uses the voice. A stock voice suits the story (calm and plain for an
   explainer; warm for a fable; low and slow for a mystery). In longer work, choose it by ear:
   hand `sound` the script's first line, to be read by three voices, and show them as tiles that
   play (the `cards` skill, "Sounds, compared by ear").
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

## 5. The timing

```text
engine_exec(engine_id, "cutroom motion time motion/NAME --voice motion/NAME/voice.wav --script motion/NAME/script.txt --lang en")
```

Writes `motion/NAME/timing.json`: every word of the script with the frame it is said on, heard
by the speech model and matched to the script, so a misheard word still has its frame. The
video's length is the voice's, plus a short tail: say it to the person now.

## 6. The plan

Read the style's guide (a ready-made style's reference, or the base's where a project style has
one), then plan the beats against the timing: what each sentence shows,
the word each piece lands on, and where the camera is. The table is the plan; the person reads
it, not the scene file. In a short video it is yours: check it against the script and go on. In
longer work, show it in one card and wait for the yes:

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

In a story that happens in a place, read the last rows first: **what the ending needs is in the picture from the first shot of
its place**, whole or half hidden, before anybody speaks of it. The bigger pot is what the old man sits on; the glass
the fish lands in stands on the shelf from the start. A thing that slides in for the ending, or is suddenly there, looks put
there. A chart, a map, or a video of words has no such place.

Where a line's point is **a count, or a comparison with something no longer in the picture**, draw that one relation on the
word that claims it, in the style's own hand: a ruler with thirty steps to the moon for "thirty Earths wide", last spring's
height left on the door beside today's for "a hand taller". Without it the viewer has only the number. A size the drawing
already shows gets no mark. One mark at a time, gone when its line is over, unless the next is measured against it.

A change they ask for goes into the table and the card is shown again; once they say yes, keep
the table in the project's plan.

## 7. The scene

The scene the directions were drawn from is the start: `motion/NAME/scene.json`, at 1080 by 1920
(`new` takes `--horizontal` for 1920 by 1080, so give it there when the video is wide), already
pointing at `timing.json` beside it and at the voice, which `time` filled in.

```text
engine_exec(engine_id, "cutroom motion kinds STYLE")
```

`kinds` prints every kind of piece the chosen style takes, with its fields, its own first and
the shared ones after. For `words`, `cutroom motion new words --name NAME --from
motion/NAME/timing.json --force` replaces the scene with a whole first draft from the timing,
which you then edit.

Write the scene from the plan: every row of the table becomes its beat, its camera key, and its
pieces, each with an `at` and an `until` cued on a word (`{"word": "lisbon", "off": -2}`).
Write the file the way the script was written (`cat > motion/NAME/scene.json <<'JSON'`). A
ready-made style's reference has its kinds with examples; `kinds` has every field.

## 8. Check and look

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
frame's unsafe top and bottom, type that reads under 2.5:1 on what is drawn behind it (aim for
3:1), a stretch where nothing moves. A problem repeated across many pieces is one line with a
count. Fix each and run it again until it prints none.

`stills` draws frames across the video into one labeled sheet (frame, time, beat);
`--at 120,240` draws the frames you name. Look at it yourself: can every word be read at phone
size, is anything cut off, is each piece where its beat says? Fix the scene and draw the stills
again before anything moves.

## 9. The glimpse, then the video

```text
engine_exec(engine_id, "cutroom motion render motion/NAME --glimpse")
preview(engine_id, path="motion/NAME/NAME-glimpse.mp4", caption="A glimpse of the whole video, small and quick")
```

Half size, quick, with the voice and the sound. `render` runs `check` first and, while it
finds a problem, prints them as `check` does and stops before writing anything. Show it with
`preview` and no `version`, say in a line that it is a glimpse, small and quick, and go on to the
full render, saying its N minutes, N being what `render` printed on its `the full render: about
N min` line. In longer work, ask instead: "Do you like it? Shall I render it in full? It takes
about N minutes"; on a note, change the scene, check, and glimpse again.

Then the full render. `render` prints its estimated minutes first, with as many
workers as the machine's CPUs and free memory allow; anything over three minutes runs as a job:

```text
engine_exec(engine_id, "selkies-modal-job start NAME -- cutroom motion render motion/NAME")
engine_exec(engine_id, "selkies-modal-job wait NAME")
```

It writes `motion/NAME/NAME.mp4`, with the voice and the sound mixed.

## 10. Check the video and deliver it

```text
engine_exec(engine_id, "cutroom sheet motion/NAME/NAME.mp4 --every 2 --out sheets/NAME")
engine_exec(engine_id, "cutroom check motion/NAME/NAME.mp4 --size 1080x1920 --any-length")
```

`sheet` is the contact sheet of the finished video: look at it. `check` gets the video's size
(`--size 1920x1080` for a horizontal one) and `--any-length`, since a motion video is as long as
its voice; a long one's check runs as a job. Fix the cause of a FAIL and check again.

```text
show_ui(title="Lisbon, 1497", components={"type": "video", "src": "film", "caption": "The whole story, 0:48"}, media=[{"name": "film", "engine_id": ENGINE, "path": "motion/NAME/NAME.mp4"}])
preview(engine_id, path="sheets/NAME/sheet_01.jpg", caption="The video, a frame every two seconds", step=true)
library_keep(engine_id, path="motion/NAME/NAME.mp4", save_to={"section": "Videos", "name": "NAME", "tag": "@NAME"})
```

The finished video is delivered on a card with nothing to choose, never as a `preview`, which
reads as work in progress, and kept in the library. Offer the changes in one line: a word that
lands late, a label that is hard to read, the sound under the voice. On their notes, change the
scene, glimpse, render, and deliver the new version the same way.

## Music and sound

The scene's `sounds` is `"synth"` by default: soft slaps, marker squeaks, typing, and whooshes
made on the machine and laid under the voice on each piece's arrival. `"none"` turns them off, for
a scene whose own effects take their place or a person who asked for none.
A piece's `sound` is a built-in name (`slap`, `marker`, `type`, `scribble`, `whoosh`, `slide`,
`pop`) or a file of the scene's own sound folder, never a path. Every video has music too: a file in the scene
folder, `"music": "music.mp3"`, or `{"file": "music.mp3", "gain": 0.16}` to set its level. Generate it
with `generate_audio(kind="music", instrumental=true, ...)` once the length is known, bring it
in with `engine_import`, and copy it into `motion/NAME/`.

## Pictures

Drawing in code is the default: it is quick and exact. A picture can still join a scene: one
the person brings, or a texture, a backdrop, or a cut-out character generated for the look.
Say what it is for before you generate one; in longer work, wait for their yes:

```text
generate_image(prompt="<the texture or the character, in the style's words>", aspect_ratio="9:16", save_to={"section": "Pictures", "name": "NAME sky", "tag": "@NAME-sky"})
engine_import(engine_id, ["@NAME-sky"])                          -> library/NAME-sky/01-<name>.png
engine_exec(engine_id, "cd \"$(selkies-modal-project)\" && cp library/NAME-sky/01-<name>.png motion/NAME/sky.png")
```

A picture a scene uses lives in its folder, and its fields name it from there:

- **As it is**: the `picture` kind, with `fit`, a crop's `focus`, and a `mask` (`kinds` has
  every field).
- **Behind everything**: the `backdrop` kind, or the style's own `background` (styles.md).
- **As a cut-out character or prop**: ask for it on a flat pure green background, or magenta
  when the art is green, and cut it out with `cutroom key motion/NAME/fox-green.png
  motion/NAME/fox.png`; then lay it as a `picture`.
- **As a made thing**: `piece` turns a picture into a printed cut-out (`--look halftone`), a flat
  paper cut (`paper`), or a shadow (`silhouette`):

```text
engine_exec(engine_id, "cutroom motion piece library/harbor/01-harbor.jpg --look halftone --out motion/NAME/harbor.png")
```

Never a real person's face. Never a brand's logo, unless it is the person's own brand and they
supplied the file: then it goes in as they gave it, never redrawn or generated.
