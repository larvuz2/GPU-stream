<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A voice: written, generated, and lined up

## Write the words

Eight or sixteen lines of the person's subject, four beats a line at the beat's tempo, plain words,
rhymes that land on the bar. Structure tags on lines of their own (`[verse]`, `[chorus]`). Show the
words in your reply before generating; a change of words is a new take.

## Generate it

A rap over almost nothing, at the beat's tempo and key, so the split comes out clean:

```text
generate_audio(kind="music", model="song", prompt="Boom bap rap, 86 BPM, C minor. A calm low male voice, half spoken, close to the microphone, unhurried, every word clear, no ad-libs, no singing. Very bare backing: soft kick and snare only.", lyrics="[verse]\n...", voice="man", save_to={"section": "Records", "name": "Verse voice", "tag": "@verse"})
audio_stems(tag="@verse", instruments=true)          -> stems/verse-vocals.wav
engine_import(engine_id="workspace", tags=["@verse"]) -> library/verse/..., the song it came from
```

Sung hooks: the same with "sung" and a `voice="woman"` or `"man"`.

## Line it up

```bash
cutroom chop voice stems/verse-vocals.wav --song records/verse.wav --bpm 86 --at 9 --out voice/verse.wav
```

It reads the tempo of the song (`--song`, or `--source-bpm` where you know it), stretches the
voice by at most 8% to the beat's tempo, puts its first word on the asked bar (keeping a pickup
before it where the song had one), moves each phrase to the nearest sixteenth, and prints each
phrase's bar and beat. A tempo more than 8% off the beat's: generate it again at the beat's tempo.
A file it writes starts at the piece's first beat, so it lays at bar 1:

```json
{"name": "Voice", "audio": "voice/verse.wav", "at": "1", "level": 0}
```

`--snap 8` places it on eighths, `--snap 0` leaves the timing as performed. Listen to the vocal
alone (`--only Voice`): a phrase out of time is moved by giving `--snap 0` and editing the
track's `at`, or by generating the take again.
