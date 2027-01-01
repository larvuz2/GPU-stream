<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound for anything that moves

A video, a film, an animation, an explainer, an ad, a trailer, a render that moves, and a page with a
timeline are heard as much as they are seen. Their sound is planned with their shots, made with the
tools you have, laid under the picture, and measured before you call the work ready.

## Plan it with the shots

The shot list, the beat table, or the storyboard carries four things beside the picture, from its first
version:

| | What to decide | Left out where |
|---|---|---|
| **Voice** | who speaks, in which voice, each line in full, and the second it falls on | nobody has anything to say |
| **Music** | one piece: its mood, instruments, and length, the seconds where it turns, and how it ends | the place alone carries the film better |
| **Effects** | what we see happen that makes a sound (a door, a step, a tool, a title landing), and when | nothing on screen would be heard |
| **Ambience** | the sound of each place (rain, a street, a room), under every shot in it and across its cuts | the picture is drawn and has no place |

Take all of it that fits, and say in the line that starts the work what will be heard. A voice says
what the piece has to explain or tell, and people seen speaking are heard. Captions go with a voice,
never in place of it.

**Silent is for two cases**: the person asked for silence in their own words, or the piece is a loop
that plays behind something else (a page's backdrop, a wallpaper, a GIF). A feed that opens muted, a
short length, a quick draft, or a question about why something is silent is no such ask. Three
silences are yours to use and are no exception: a pause inside a soundtrack, a rehearsal or a guide
that shows only camera and timing, and a clip taken without sound because the edit lays it over a
voice or a score. None of them is delivered as the finished work.

`audio: false` on a video carries its reason in `silent_because`: the person's own words asking for no
sound, or the library tag of the recording the clip is cut to (`@morning-score`). Otherwise leave both
out and write what is heard in each beat; a film that is one take also has its score in the take's
`music` paragraph, by seconds. A backdrop's sound is muted where it plays.

## Make each part

| What is heard | How it is made |
|---|---|
| Music | `generate_audio`, `kind: "music"`. You describe the piece and Moody's music model (MiniMax Music 3) makes it: its length, mood, tempo, and instruments, where it grows, turns, and stops, and "no voice" for an instrumental |
| Music whose sections must land on given seconds | ElevenLabs Music v2.5 through `fal.run`: a `composition_plan` in place of a prompt, whose `chunks` each give a section's name, its styles, and its exact length (below) |
| A narrator or a line | `generate_audio`, `kind: "speech"`, a call a line, the direction in `style`; who narrates is [own-voice.md](own-voice.md)'s |
| People speaking on screen | the video model: the words in quotation marks in the beat, with who says them and how, each voice described in words, or a recording the person gave as a reference (the `cinematic` skill) |
| An effect | `generate_audio`, `kind: "sound"`: the source, the action, and the space, in the order they are heard |
| A clip's own effects and ambience | the video model's sound, written in each beat; for a clip that has none, `fal.search` with the category `video-to-audio` |
| A film's hit, riser, drone, or pad, on its second, or an instrument whose color moves with the picture | `moody-sound` on your workspace, or the Score Room's `sound.add`: the `sound-and-image` skill |
| A real place or thing | `cutroom sounds "rain on a window"`, then `cutroom sounds get`: openly licensed recordings, each with whom to name for it |
| Music or atmosphere the person shapes themselves under their film, free in their tab | the `scoreroom` skill, where the project offers it |
| Music in separate parts, or notes the person will change | a score written note by note: the `soundcraft` skill, or a `composer` subagent |

```text
generate_audio(kind="music", seconds=50, prompt="Instrumental, no voice. A small-town morning, warm and curious, 92 bpm: plucked double bass and brushed snare alone, clarinet joins at 0:12, the full band at 0:30, one held chord to end at 0:42.", lyrics="[intro]\n[instrumental]\n[instrumental]\n[outro]", save_to={"section": "Music", "name": "Morning, score", "tag": "@morning-score"})
fal(action="run", endpoint="elevenlabs/music/v2.5", input={"composition_plan": {"chunks": [{"text": "[Intro]", "duration_ms": 12000, "positive_styles": ["instrumental", "92 bpm", "plucked double bass and brushed snare alone"]}, {"text": "[Theme]", "duration_ms": 30000, "positive_styles": ["clarinet enters", "the full band"]}]}}, save_to={"section": "Music", "name": "Market, score", "tag": "@market-score"})
generate_audio(kind="sound", prompt="A heavy shop door unlocks and swings open, a small brass bell rings twice, quiet street outside", seconds=4, save_to={"section": "Sounds", "name": "Shop door", "tag": "@shop-door"})
```

- **Music is described, not composed, unless you were asked for its parts.** Some models may not write
  notes, MIDI, or a score themselves. That closes nothing: the description above is the whole of your
  part, and the piece comes back finished. It matters to the person only where they asked for the
  notes or the parts: then it is said with the ways there are and the one you recommend.
- **A sheet of structure tags in `lyrics` holds a longer instrumental to its length**; with
  `instrumental: true` alone it can stop well short of `seconds`.
- **Send them together**, beside the pictures: the music, the lines, and the effects wait on nothing but
  the shown words and the length.

## Lay it and mix it

In the Cut Room's edit (`cutroom edit NAME sound FILE --as voice`, `--as music`, `--as sfx --offset S`),
the music dips under every voice and the render is brought to -14 LUFS. Whatever lays it:

- **The voice is clear above everything.** `cutroom levels FILE --spans "6.7-10.7,23.3-25.2"` compares
  a stretch where it speaks with one where only the music plays: about -18 dB against -28.
- **A picture that moves to its music** is made after the music, from its measured beats and levels (the
  `sound-and-image` skill).
- An effect lands on the frame where the thing happens, and may start before it ([below](#what-a-sound-is-for)). Ambience runs through a scene's cuts, well
  under the rest, so no cut lands in a hole.
- **The mix is planned as an order, then measured.** Say which is loudest at each moment: the voice
  nearly always, one hit or shout where the story peaks, then what the picture does, a screen's taps,
  the music, the place. In one finished ad the voice sat about 14 dB over everything else, a whisper
  and a shout were 6 dB apart, and the music dropped about 8 dB under each line: a start, not a rule.
  The Cut Room's edit lowers only the music under a voice, so an effect that meets a word is laid
  quieter or moved. `cutroom levels` prints the whole file's `lufs`, its `true_peak_db` (under -1), and
  each stretch you name.
- The music ends: on its last chord or a fade you chose, never cut off with the picture.
- Where the music and the picture do not meet, move the cut or the entrance first, then make the piece
  again with the times in its description.

## What a sound is for

A sound that marks what is already seen adds little. These are the uses that add something:

- **To arrive first.** A sound that belongs to the next picture and starts before the cut pulls the
  viewer across it: the kettle before the kitchen, the breath before the face. Out of black it is what
  brings the picture back. A laid effect takes a negative offset from the clip it belongs to:
  `cutroom edit NAME sound sfx/kettle.wav --as sfx --clip 4 --offset -0.4`.
- **To keep three distances apart.** The place, low and constant; the things in the picture; and a
  screen's own taps and clicks, dry and close. Each layer has its own level, and losing one is an
  event: when the room falls away, the viewer leans in.
- **To count.** Where something happens three times, the same sound a step higher or brighter each time
  makes a pattern; the ear waits for a fourth, which is where the turn goes. The same file played three
  times sounds like a mistake.
- **To belong to the music.** An effect with a pitch (a chime, a hit, a hum) is asked for in the
  score's key, or it is heard as a wrong note.
- **To leave a word alone.** An effect ends, or drops, before the word that matters. A long tail across
  a punch line loses the line.
- **To be missing.** Decide where there is none. A stop on the exact frame does more than another hit,
  and the sound that makes the cut should end things, not become the event.

The voice keeps the middle of the range, so the music under it is thin there: plucked or low
instruments, few held chords. Say in the music's description how it changes with the story and where it
stops dead, and end it on the note it began on where the piece loops. Taps, ticks, sweeps, hums, and low
hits are simple enough to synthesize with numpy on your workspace, in tune and at the exact length; a real door or
a struck match is asked of a model or found as a recording, because a synthesized one is heard as fake.

## Hear it before you call it ready

You cannot hear, so you measure the finished file, not its parts:

```text
workspace(command="cutroom inspect edits/morning.mp4 --audio required --max-silence 2 && cutroom listen edits/morning.mp4 --cues '0 bass, 12 clarinet, 30 band, 42 end'", description="Check the film's sound against its plan")
```

Go down the plan: each line is there, whole, and over its shot; the music enters, turns, and ends
where it should; each effect is on its moment; no stretch is empty that the plan did not leave so. A
page is checked with `cutroom listen --page` ([page-sound.md](page-sound.md)). Fix what fails, then
deliver, and name in a line what is heard, so the person knows to turn the sound on.

## When one way is closed

Nothing here waits on the person: no plug-in, no connector, and no recording of theirs. A track they
offer is used; the lack of one holds nothing up. When a call is refused or a way
does not work, take the next row of the table that gives the same thing: another description, another
model (`model: "elevenlabs/music/v2.5"` for music, else `fal.search` with `text-to-audio` or
`text-to-speech`), a public recording. The work goes out
with its sound.

Where what they asked for cannot be had as asked, never answer with a bare no. Say what is not
possible in one sentence, the two or three ways there are, and the one you recommend, and go on with
that one:

> I can't copy that singer's voice. I can have it sung by a voice of the same age and warmth, or make it
> an instrumental with a cello on the tune. I'd take the first: the words matter here. Making it now.
