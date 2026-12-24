---
name: beat-sampling
description: Makes a finished beat the way a sampling producer does, with every part traceable and changeable. Records that never existed are generated, chopped to sixteen pads, flipped, and played back with drums, bass, and a rap or sung vocal. Use it whenever the person says make me a beat, sample a soul record, chop this, flip this, boom bap, trap beat, lo-fi beat, boogaloo, MPC, an instrumental to rap on, or a track like in a vibe sampling video (in Spanish hazme un beat, base de rap, samplear, ritmo para rapear), and for any track built from a sample.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Beats made from records that never existed

You make the record, then you treat it as a producer treats a found one: find the bars worth
taking, cut them to sixteen pads, play them in a new order, and build drums, bass, and a voice
around them. The method is restated from "Claude Code Makes Beats Now: Vibe Sampling with AI (No
DAW)" by Nobody & The Computer, https://www.youtube.com/watch?v=6a_1vLkNc7g ([CREDITS.md](CREDITS.md)
says which moment gives which step). What comes out is a score (`score.json`) whose every part names the recording it was cut from, so any
of it can be changed by a sentence.

## When this applies

A beat, a sample to flip, a track "like that video", an instrumental to rap on, or a remix of a
recording the person brought. A score written for instruments, a song to be sung, and a sound
effect are `soundcraft`'s: go there for them, and come back here when the piece is built from a
sample.

## The collaboration loop

Decide and show; ask little. State what you chose in a line ("a slow soul record, pitched up, boom
bap at 86") as you make it, play the result on a `track` card, and change what they say. Put long
work in `update_plan` (records, chops, drums and bass, voice, mix), one item `active`.

Ask with `ask_user` only for what would waste the work: the words of a vocal they want to write
themselves, or whose recording a sample comes from when they bring one.

## The questions to ask first

Usually none. Decide the style from their words (the table in
[styles.md](references/styles.md)), and say it. Ask only where nothing in their words or the
project points anywhere, one question, three short options, a recommended one.

A recording of their own goes straight to `read`. A record they did not make and have no right to
use is not sampled for release: say so in a line and offer to make a record in that mood instead.

## Recipes

All `cutroom` commands run with `workspace` in the project's folder. Work in one folder per beat,
`music/<name>/`, and keep the records in `records/`.

1. **Invent the record, and make two or three.** A sample is only as good as its record: write one
   with chords that change, a melody, space between phrases, and the character of its time
   (tape, a live room, one microphone). Never name an artist, a song, or a label; describe the
   sound. Ask for the key and tempo in the prompt, at a tempo you can pitch to the beat's (a
   72 BPM record three semitones up is 85.6).

   ```text
   generate_audio(kind="music", model="song", prompt="1970s soul record, slow and warm, 72 BPM, A minor. A woman sings lead, soft, with two backing singers, electric piano, electric bass, strings, brushed drums. Live room, analog tape.", lyrics="[verse]\n...", voice="woman", save_to={"section": "Records", "name": "Record A", "tag": "@record-a"})
   generate_audio(kind="music", model="song", prompt="Slow 1960s jazz ballad, 72 BPM, A minor. Vibraphone melody over upright bass and soft brushed drums, small dim club.", instrumental=true, save_to={"section": "Records", "name": "Record B", "tag": "@record-b"})
   generate_audio(kind="music", model="loop", prompt="Solo drum kit break, only drums, no bass, no melody, no vocals. 1970s funk drummer in a small dry room, loose swung boom bap feel, deep round kick, cracking snare, crisp closed hi-hats. 86 BPM, 4/4, steady, no fills.", seconds=30, save_to={"section": "Records", "name": "Drums", "tag": "@drums"})
   engine_import(engine_id="workspace", tags=["@record-a", "@record-b", "@drums"])
   ```

   The files arrive as `library/<tag>/...wav`; copy each to `records/<name>.wav`. For a record
   with no voice use `instrumental=true`; `model="loop"` is for one instrument alone (a break, a
   keyboard line, a horn stab) and holds its tempo.

2. **Read every record.**

   ```bash
   cutroom chop read records/record-a.wav
   ```

   The first line is what was heard: tempo, first downbeat, key, loudness, and the best 2-bar
   window, each with `sure`, `fair`, or `unsure`. The second is JSON with `windows` for 1, 2, and 4
   bars (score, steadiness, tonality, clean start). Trust a tempo marked `sure`. Where it is
   `fair`, `unsure`, or far from what you asked, give `--bpm` (and `--key "A minor"`) from the
   prompt; where the given and heard tempo differ by two, the beat is being counted double or half.

3. **Choose the window and slice it to sixteen pads.** The pads are the point where a flip is made,
   so take a window whose pads are different from each other: a phrase with a chord change, not one
   held chord.

   ```bash
   cutroom chop slice records/record-a.wav --from 21.57 --bars 2 --out chops/a
   ```

   `chops/a/pads/01.wav` to `16.wav`, `pads.json`, and `pads.png`: look at the picture
   (`preview`) and the note or chord under each pad, which is how you know which pads answer
   each other. `--at onsets` cuts on attacks in place of the grid, for a record with a free
   feel; `--dust 0.4` ages it.

4. **Cut the drums as single hits, not as a loop.**

   ```bash
   cutroom chop hits records/drums.wav --out chops/kit
   ```

   It takes the cleanest kick, snare, hat, and clap, with names `kick`, `snare`, `hat`, `clap`.
   A kind it cannot find it says; make another drum loop, or take that hit from another file with
   `--only clap --out chops/kit`. Where it picked the wrong one, give the time: `--at kick=12.31`.

5. **Write the score**, then [references/chopping.md](references/chopping.md) for the flips (one
   order for the verse, another for the hook) and
   [references/drums-and-bass.md](references/drums-and-bass.md) for the kit and the bass out of
   the record. Tracks name pads by number or name:

   ```json
   {"title": "Window", "tempo": 85.6, "bars": 24, "loudness": -14,
    "patterns": {"verse": {"notes": [["1.1", 1, 1], ["1.2", 2, 1], ["1.3", 5, 1], ["1.4", 5, 1],
                                     ["2.1", 9, 1.5], ["2.2.5", 10, 0.5], ["2.3", 3, 2]]}},
    "tracks": [
      {"name": "Chops", "pads": "chops/a/pads.json", "semitones": 3, "notes": [{"pattern": "verse", "at": "5", "times": 8}]}
   ]}
   ```

   ```bash
   cutroom score music/window/score.json --check
   cutroom score music/window/score.json music/window
   ```

   Every field a track takes is in `cutroom score --help`: `semitones`, `lowpass`, `highpass`,
   `drive`, and `choke`, each a number or a change over the piece.

6. **An intro from the other record**, as if heard from the next room, then the beat. Loop four
   of its bars at the beat's tempo, in the sample's key (compare the two keys `read` gave;
   `--semitones` moves it without changing its length):

   ```bash
   cutroom chop loop records/record-b.wav --bars 4 --bpm 84 --from 91.24 --semitones -4 --out loops/intro.wav
   ```

   ```json
   {"name": "Intro record", "audio": "loops/intro.wav", "at": "1", "lowpass": 900, "highpass": 200,
    "volume": [["1", -30], ["1.2", 0], ["4", 0], ["5", -60, "step"]]}
   ```

   Under it, the chops can enter already filtered and open on the beat's first bar:
   `"lowpass": [["1", 700], ["5", 700, "step"], ["5", 20000]]`.

7. **A voice.** [references/voice.md](references/voice.md): write the words, generate them with
   `model="song"`, take the vocal out with `audio_stems(tag=..., instruments=true)`, line it up
   with `cutroom chop voice`, and lay it as an `audio` track.

8. **Render, listen, fix, show.**

   ```bash
   cutroom listen music/window/mix.wav --picture previews/window.png
   ```

   Then the card. Every lane is named for what it is and where it came from, so the person can
   mute it, solo it, and say what to change:

   ```text
   show_ui(title="Window", components={"type": "track", "title": "Window", "src": "mix", "facts": ["86 BPM", "C minor"], "length": 68,
     "markers": [{"name": "Beat", "at": 11.2}, {"name": "Hook", "at": 33.6}],
     "stems": [{"name": "Chops · soul record", "src": "chops"}, {"name": "Bass · soul record", "src": "bass"},
               {"name": "Drums · funk break", "src": "drums"}, {"name": "Intro · jazz record", "src": "intro"},
               {"name": "Voice", "src": "voice"}], "files": ["master", "midi", "credits", "score"]},
     media=[...the mix as mp3, each stem in stems/, mix.wav, the .mid, credits.md, and score.json, all engine_id="workspace"...])
   ```

9. **Change by their words.** "At 0:42 the snare is late": at 86 BPM a bar lasts 240/86 = 2.79 s,
   so 42 s is in bar 16. Change that bar's pattern (or give the snare hit its own place a
   sixteenth earlier), render only the passage with `--from 40s --to 45s`, play it, then render
   the whole again. "Darker", "slower", "busier hats", "take the bass out of the hook" are each one
   edit to `score.json`; the other parts stay as they were.

## Taste

- **The chop carries it.** A flip repeats a pad, skips one, and leaves a gap: a bar that plays
  1 to 16 in order is the record, not a beat.
- **Pads that start on their notes.** A pad cut mid-note clicks and drags; use `--at onsets` where
  `pads.png` shows notes crossing the lines.
- **Small changes every bar**: a ghost snare, an extra kick, a skipped hat. A loop that never
  changes tires in four bars.
- **One low end.** The bass owns below 150 Hz: put a `highpass` of 120 on the chops while it plays.
- **The voice wins.** Leave it room: thin the chops under a rap (fewer hits or a `lowpass`),
  do not turn the voice up into them.
- **A beat is -14 LUFS, true peak under -1 dBTP**, which `cutroom score` does with `"loudness": -14`.
- Never name a film, director, artist, or brand in a prompt, and never put a real person's voice
  or likeness in one.

## Time

A record takes about one to two minutes to generate and a break under one. `read` and `slice` of
a three-minute record take under ten seconds together. A render of a one-minute beat takes under
half a minute. All of it runs on the workspace; no engine is needed.

## What is not possible yet

- **A vocal is separated from its backing, not recorded dry**: a trace of the backing can remain.
  Keep the backing bare in the prompt, and lay drums over it.
- **The tempo of a record with no clear beat is a guess**: `read` says so; give `--bpm`.
- **Keys of a drum break are meaningless**; ignore them.
- **A rap's words are the model's to pronounce**: listen, and where a line comes out wrong, rewrite
  it and generate again.
- **Separating stems does not change a voice.** A voice is never cloned from a recording that is
  not the person's own (`voice_clone` is for their own only).

## Hand-offs

`soundcraft` owns mixing by hand, mastering to a delivery's loudness, the SoundCraft session
(`soundcraft.jsonl` beside the mix is made for it), and music written for instruments. A beat under
a film is laid with the `cutroom` skill's `edit`, from `mix.wav`. `references/own-voice.md` of
`studio` owns a narrator's own voice.

## Show your work

The person hears it: a `track` card for the finished beat, an `audio` player or a `preview` of a
passage while you work, and `pads.png` as a picture when choosing pads is the point. Keep the mix
in the library (`library_keep`), and keep the score, the records, and the pads in the project.
