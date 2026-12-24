<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Inspect a cut or shot

Use `cutroom inspect` for a timecoded quality report on an existing local video. Start with the
actual export or the one high-risk production shot the brief depends on. Run it in the Cut Room
or in the workspace with FFmpeg, FFprobe, and Pillow. It reads the render and any supplied evidence,
writes a JSON report to standard output, and makes no provider calls.

```sh
cutroom inspect edits/atlas-launch.mp4 --size 1080x1920 --aspect 9:16 --fps 30 \
  --duration 15 --audio required --lufs=-17:-13 \
  --frames review/atlas --out review/atlas.json
```

Read each check's `status`, `evidence`, and `repair` where present. `pass` means the measured
criterion was met. `fail` means a measurement conflicts with a requirement or the primary stream
could not decode. `unverified` leaves a judgment open, including where the expected value or
supporting evidence is missing. Exit 0 means there were no failures, exit 1 means a check failed,
and exit 2 means the arguments or evidence files are invalid.

## Delivery and shot boundaries

- The report lists stream codecs, dimensions, frame rates, color tags, sample aspect ratio,
  rotation, and audio and subtitle streams. `--size` compares display-oriented raster dimensions.
  `--aspect` includes sample aspect ratio and rotation. `--fps` checks average FPS. `--duration` uses
  container duration with a 0.1-second tolerance by default. Set `--duration-tolerance` to the
  required margin. Use `--captions required` for an embedded subtitle track. Verify burned-in
  captions and the content in either kind by reviewing the render.
- FFmpeg decodes the primary picture and audio streams in full. Look at near-black spans from
  0.15 seconds and near-static holds from 0.75 seconds. A deliberate fade, held product card,
  black lead-in, or locked composition can be valid. Use `--reject-black` and `--freeze-seconds N`
  when the brief requires a failure for those findings.
- `--frames DIR` saves PNGs up to 640 pixels per side under a new subdirectory and lists the path
  and timeline second for each sample in the report. The samples include the first and last
  decoded pictures and frames near the earliest scene changes, black spans, holds, and supplied cues. Scene
  changes are visual differences. Compare these with planned cuts and inspect nearby frames before
  moving an edit. Use `cutroom sheet VIDEO --at S1,S2,S3 --width WIDTH` for more frames around a
  suspected glitch or to review small type at the target width.
- The primary mix is checked for decode, integrated loudness, true peak, and quiet intervals below
  −50 dBFS. `--max-silence 0.7` fails when a quiet span reaches 0.7 seconds. Use the quiet ranges
  to find a suspected dropout, then listen to check whether it is intentional. Absolute level
  does not identify words, individual voices, tracks within a mix, or synchronization.

For a transition from an approved closed product shot to an open one, check the actual boundaries
alongside the delivery format.

```sh
cutroom inspect edits/bottle-transition.mp4 --duration 5 --aspect 9:16 --audio required \
  --start-frame library/bottle-closed.png --end-frame library/bottle-open.png \
  --frames review/transition --out review/transition.json
```

A boundary check compares normalized RGB likeness and display aspect. The default mean RGB error
limit is 0.025 on a 0–1 scale. Use the reference and extracted frame side by side for logo, type,
silhouette, or product details. Pixel-identical delivery requires using the approved artwork in the
edit and checking pixels at delivery size. If the first frame passes and the last fails at 4.958,
review the last shot. Insert the approved closing art or take another pass at that shot, then check
the frames on both sides of the join.

## Script and dialogue

With the approved plain-text script and a transcript for the same export, compare the heard words
with timecodes. `cutroom words` can supply the transcript. Existing evidence in its JSON word format
also works. Preserve version and time alignment when you reuse a transcript.

```sh
cutroom words edits/atlas-launch.mp4 --lang en --vad --out review/atlas-words.json
cutroom inspect edits/atlas-launch.mp4 --transcript review/atlas-words.json \
  --script drafts/atlas-approved.txt --out review/dialogue.json
```

To check one line at 43 seconds, supply a script containing that line and
`--dialogue-range 42.8:45.2`. The report lists substitutions, extra words, and omissions with
the closest supported time or surrounding interval. If the ASR returns `$20` at 43.6 and the
script says `$12`, check that timestamp by ear. Replace and resynchronize just the line if needed.
Inspect the dialogue, picture, and audio around both ends of the replacement. The transcript
supports text comparison. Confirm speaker identity, pronunciation, delivery, and lip sync in review.

## Attention and readability

Use the opening measurements and review frames to identify the first clear proposition, product
appearance, proof, call to action, and whether the critical copy is legible. Treat these as
editorial observations about this cut. Actual retention and conversion require audience data.

Give `--attention` a JSON array with up to one entry per cue. Use `phrase` for a spoken proposition,
proof cue, or CTA, with `--transcript` from the reviewed export. The command looks for the first
matching word sequence. For visual cues, review the frames at phone or intended display size and
record the observed `start`, optional `end`, and a concrete `evidence` description. Inspect critical
copy when it animates in and out as well as at its settled frame. Use an optional `deadline` when the
brief sets a latest acceptable time. A cue outside its deadline fails. A cue without supporting
evidence stays unverified.

```json
[
  {"kind":"proposition","phrase":"Drinks stay cold for twelve hours","deadline":3},
  {"kind":"product","start":0.7,"evidence":"Bottle and label are both visible on the counter.","deadline":1},
  {"kind":"proof","start":6.1,"end":7.8,"evidence":"Thermometer reading is visible beside the glass after twelve hours."},
  {"kind":"cta","phrase":"Shop Atlas today","deadline":13},
  {"kind":"readability","start":12.1,"end":14.8,"evidence":"Shop Atlas and the offer are legible at phone width and above the bottom controls."}
]
```

```sh
cutroom inspect edits/atlas-launch.mp4 --transcript review/atlas-words.json \
  --attention review/atlas-cues.json --frames review/attention --out review/attention.json
```

The report identifies transcript evidence and reviewer-supplied observations separately. If the
first supported proposition lands at 4.4 seconds against a 3-second deadline, look at the opening
frames and the interval around the line. Try moving the clear proposition over the 0.7-second
product reveal, keeping later proof and the offer in place. When the CTA's text is hard to read,
address its contrast, location, or time on screen before changing the picture. Product identity,
visual continuity, exact on-screen copy, safe areas, creative quality, and synchronization require
review of the cited frames or playback. Report what was observed and what remains unverified.
