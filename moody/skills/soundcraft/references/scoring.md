<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Scoring: writing music that is played

`cutroom score` on your workspace takes a written score, plays it on recorded instruments, and
leaves the mix, a file for each part, the notes, and a SoundCraft session. The same score gives the
same performance every time, so changing one part changes only that part.

```bash
cutroom score --help                 # the whole format, with a complete example: read it first
cutroom score --instruments          # everything that can play; add a word to search (piano, bells)
cutroom score music/tide/score.json --check      # says all that is wrong with it at once
cutroom score music/tide/score.json music/tide   # plays it
cutroom score music/tide/score.json music/tide --from 38s --to 50s   # a passage, in preview.mp3
cutroom listen music/tide/mix.wav --cues "18 whale, 38 sky, 47 stop" --picture tide.png
```

Write the score as a file, by hand or from a short Python script where a figure repeats with small
changes. Pitches are names (`D4`, or a chord as `D3 A3 F4`), a place is a bar and a beat (`5.3` is
bar 5, beat 3; `"17.3s"` is a time), and a length is in beats.

## In this order

1. **The times.** List what happens in the picture, in seconds, and what the music does there.
2. **The grid** ([below](#meeting-a-pictures-moments)): tempo and meters that put a bar line on
   each of those times.
3. **The harmony**, one chord a bar or two, written out for the whole piece before any melody.
4. **One idea.** Three to five notes a person could hum. Everything else answers it, delays it, or
   moves out of its way.
5. **Who plays when**: a table of bars against instruments. This is the arrangement.
6. **The notes**, the most important part first.
7. **Render, listen, fix**, then show it.

## Described instead of written

Where a finished recording is enough, or you may not write notes yourself, `generate_audio` makes the
piece from the same plan. Take step 1's times and step 5's table and say them in its `prompt`, in
order ("Instrumental, no voice. 92 bpm, bass and brushes alone, clarinet joins at 0:12, everything
stops at 0:42"), with `kind: "music"`, `seconds`, and a `lyrics` sheet of structure tags that holds an
instrumental to its length. Bring it in with `engine_import`, run the same `cutroom listen` with your
times as `--cues`, and where a turn misses its moment, move the cut to it or make the piece again.

## Meeting a picture's moments

Do not stretch music to a cut afterwards: write it so the cut falls on a bar.

- At 60 a beat lasts one second, so meters alone place anything on a whole second: six bars of 3/4
  reach 18 s, two of 4/4 then reach 26 s, four of 3/4 reach 38 s. At 120 a beat is half a second,
  and at 90 a bar of 3/4 is two seconds. A change of meter at a scene's edge is not heard as one.
- Otherwise the tempo is `60 × beats ÷ seconds` for the stretch between two moments. A change under
  about 4 % passes unnoticed at a section's start.
- `seconds` sets the exact length of the mix; `cues` puts a named marker on each moment, in the
  session and for the player.
- **Arrive a little before it is seen.** A swell peaks on the moment, so it starts bars earlier; a
  stop is dead on it; a soft entrance may come half a beat late.
- Prove it: `cutroom listen --cues` says how far each moment is from what happens in the sound. A
  soft entrance reads as no hit, which is right where none was wanted.

## Making it move

What separates a score from a loop:

- **Build by adding and by register, not by volume.** Start with one or two instruments in the
  middle. Bring in one new thing at each section. Keep the lowest octave and the highest one for
  the moment that needs them.
- **Leave room.** After a phrase, let it ring for as long as it lasted. A bar with one note in it
  makes the next bar matter. Silence before a great moment is worth more than a drum roll.
- **Move the voices, not the hands.** From chord to chord each note goes to the nearest one of the
  next, and one or two stay where they are. Keep thirds and closer above C3; below it, roots,
  fifths, and octaves.
- **Color.** Sevenths and ninths for a night mood; a fourth in place of the third to leave it
  open; one chord from outside the key at the turning point (a major chord a half step or a third
  away) lifts more than ten more instruments.
- **Bring the idea back changed**: higher, slower, in another instrument, over another chord, or
  cut short. The end may leave its last note out.
- **Phrases breathe.** Give notes different velocities: up toward the phrase's high point and down
  from it. A melody sits 10 to 20 over what accompanies it. No two bars should be the same line.
- **Shape what is held.** Strings, pads, and brass that keep one level sound like an organ: give
  the track a `volume` that rises and falls with the phrase.
- **Hands are late, not random.** `feel: "loose"` for a solo piano or cello, `human` for most,
  `tight` for a pulse. Swing a pulse at 55 to 60 for a soft lilt.

**Restraint is a style.** When someone asks for cinematic, do not reach for big drums, risers, and
brass by habit. Read what they said and what you remember: "no trailer drama" rules out the hit on
the downbeat, and asks for the same tension from harmony, register, and what is left out.

## Choosing who plays

| For | Try |
|---|---|
| Close and intimate | felt piano, solo cello, nylon guitar, electric piano, played soft |
| Warmth underneath | warm pad, cellos, violas, sub bass |
| Light and air | harp, bowed vibraphone, glockenspiel, high violins held soft |
| Movement | soft pulse on a delay, strings pizzicato or staccato, marimba |
| Size | the whole strings, horns, timpani, low piano octaves |
| Place and time | tape noise under everything, a found recording as an `audio` track |

- Six to ten tracks are plenty. Name each as the person would say it (Piano, Whale, Strings),
  since those are the names they see on the player and in the session.
- **A sound the instruments do not have** (a whale, rain, a voice) goes in as an `audio` track: made
  with `generate_audio`, or found with `cutroom sounds`, placed at its time, and mixed with the
  rest. Clean it first, and tune a sound with a pitch of its own to a note of the chord under it
  (measure it, then shift it by those semitones), so it belongs to the music. A singer, or a lead
  that has to be a real performance, is `generate_audio`.
- The felt piano, `warm pad`, and the others made in code or treated are what they are: say "a soft
  felt piano sound", not that a pianist recorded it.

## Space and balance

- One hall that everything shares puts the players in one room. Send the far ones more (-8 to
  -10 dB) and the near ones less (-14 to -18). A long reverb needs its lows cut (200 Hz) and its
  top rounded (4 to 6 kHz), or it covers the piece.
- A delay in dotted eighths (`"3/4"` of a beat) at a low send turns a few notes into a texture.
- Pan pairs apart (harp left, electric piano right) and keep the bass and the melody near the
  middle.
- **Where the sound should stop, use the track's `volume` with a step to -60**: the notes end and
  the hall goes on ringing. The score's own `volume` silences the hall as well.
- The command prints each part's loudness and warns of one that will not be heard. Trust it over
  the levels you wrote. The first render is rarely balanced: expect to move whole parts by 5 to
  10 dB before the third.
- **The opening has to be heard on a phone.** In the list of sections `cutroom listen` prints, keep
  the quietest stretch that carries music within about 15 dB of the loudest. An opening 25 dB down
  is an opening nobody hears.
- An arrangement held by one section, strings above all, is too loud there: at the peak the melody
  is still the loudest part.
- Quiet music can be delivered quiet: -16 to -18 LUFS keeps a slow build's distance between soft
  and loud. A post for social media wants -14.

## Into SoundCraft

The session is `soundcraft.jsonl`, in the same folder: every command that lays the parts, the
levels, the spaces, and the markers out on SoundCraft's timeline, in a session file of its own, and
saves it. Run `cutroom score` from the project folder with a folder inside it, so the paths in the
file hold on every machine of the project.

1. A SoundCraft engine already running does not see what you wrote after it started:
   `engine_files(action="send", "workspace", "music/tide", engine_id)` carries the folder over. One started a
   minute after the render has it. Look with `engine_files(engine_id, "music/tide/stems")`.
2. `engine_exec` on that engine, in the project folder:

   ```bash
   selkies-modal-soundcraft < music/tide/soundcraft.jsonl
   ```

   Every reply says `"ok":true`, and the status is 0.
3. Bounce it to a file, giving `end` as the length of the mix (without it the bounce stops at the
   last clip and cuts the reverb), and `cutroom listen` to that file.

The person opens it and finds named tracks to move and mix. The parts are there as sound; their
notes are the `.mid`. To change a note, change the score and render again.

## Before you show it

- `cutroom listen` passes on the mix, with no clipping, no holes, and the sections growing where
  they should. Look at its picture too.
- Each moment lands where the picture needs it.
- Twelve files in `stems/` at most, the spaces' returns among them, so the player can show them
  all: past that, give tracks that belong together one `group` ("Harp and stars"). Each still has
  its own track in SoundCraft.
- Every part is heard at least once, and none plays from the first bar to the last without change.
- **No wrong notes.** You cannot hear a clash, so read for one: two parts holding notes a half step
  apart (F against F#, C4 against Db4) for more than a moment. The command lists them. A passing
  melody note or a color you meant can stay; move the rest to a chord tone, or an octave away.
- `credits.md`: where it says a line is needed, that line goes with the published piece.
