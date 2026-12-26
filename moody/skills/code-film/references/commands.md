<!--
This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this
file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# `cutroom codefilm`, in full

Every command runs in the project folder on your workspace, through `workspace()`. Numbers are
the style numbers the `video_styles` tool and `find` give (`cf-503` is style `503`).

## Finding and reading a style

| Command | What it prints |
|---|---|
| `cutroom codefilm find WORDS...` | up to three styles that fit the words, each with its number, name, family, mood, and one line of what it looks like |
| `cutroom codefilm find WORDS... --simple` | the same, favoring styles with one clear visual idea and restrained staging |
| `cutroom codefilm show N` | the whole recipe: form, surface, optics (light and lens), timing, the frame to judge it by, and what to check there |
| `cutroom codefilm code N` | where its C++ starts, which file draws the subject, what to keep, and what to change for a new subject |
| `cutroom codefilm extract N [--name NAME]` | writes the working C++ into `codefilm/NAME` (default `codefilm/N-name-of-style`), then prints what `code N` prints |
| `cutroom codefilm extract N --new-subject` | the style's second example, where it has one: the same look carried to another subject, a model for adapting |

`extract` refuses a folder that already exists, so an adaptation is never overwritten: give a new
`--name` to start again from the stock study.

The folder holds `run.sh`, `recipe.json`, `README.md`, `reference.webp` (the reviewed still of
the stock study, to compare against), and `src/<unit>/` with the C++ and its `build.sh`.
Results go to `out/` inside it.

## Proofs

`cutroom codefilm proof DIR [--at 0,72,143] [--width 512] [--height N] [--solo shot.cpp] [--jobs N]`

Builds the program and draws only the frames named, one per core, as `out/proof-NNN.png`, and
`out/proof.jpg`, the frames side by side, three across. It prints the sheet's path, the frames, the
size, the time, and each picture. Use `--width 1024` for a full-size crop of one frame. A build
error prints the compiler's message and stops.

## The film

`cutroom codefilm render DIR [--name NAME] [--width 1024] [--height N] [--start 0]
[--frames 144] [--cover-frame N] [--solo shot.cpp] [--jobs N]`

- Builds once, draws the frames in short runs (at most twelve frames, at least one run for each core), encodes each run (H.264, film
  tune, CRF 17, a key frame a second, BT.709, 4:2:0), and joins them without encoding again.
- Writes `out/NAME.mp4` (default name: the study's take, such as `126c`), its cover
  `out/NAME.jpg` (the recipe's judging frame, or the middle, or `--cover-frame`), and
  `out/NAME-sheet.jpg` (twelve frames evenly spaced, four across, read left to right and down).
- Checks the film has the frame count, rate, and size asked for, and prints its facts, the
  build time, the render time, the cores used, and the time a frame.
- Prints the first frame's brightness. Below 24 of 255 the film is kept but the command fails:
  a video never opens on black, so start later (`--start`) or light the opening in the C++.
- Widths are multiples of 32; the height is 16:9 of it (1024 gives 576, 1920 gives 1080).
  With `--height`, any even size: `--width 1080 --height 1920` for a phone, proofed at
  `--width 270 --height 480`.
- A study draws frames 0 to 143. `--start` and `--frames` take part of it; more than 144 frames
  needs a `--solo` program of your own (references/adapting.md).

## Sound and joining shots

A render has no sound yet. `cutroom edit` lays it and joins shots:

```
cutroom edit NAME add codefilm/DIR/out/FILM.mp4      # once per shot, in order
cutroom edit NAME sound score.mp3 --as music         # or --as voice, --as sfx
cutroom edit NAME render                             # edits/NAME.mp4, leveled to -14 LUFS
cutroom check edits/NAME.mp4 --any-length            # the delivery check
```

`cutroom edit --help` and `cutroom check --help` print every option.

## Measurements

On a Cut Room workspace (18 cores, clang 21, FFmpeg 8), with `render`; the three stock rows drew
on 12 of the cores, the adapted row on all 18:

| Style | Build | Whole command, 144 frames at 1024x576 | File |
|---|---|---|---|
| 286 Mexican papel picado | 5.6 s | 15 s | 6.5 MB |
| 4 Thumbprint clay | 9.5 s | 21 s | 4.1 MB |
| 503 Wet streets at night | 8.0 s | 29 s | 7.2 MB |
| 503 adapted (references/adapting.md) | 7.0 s | 17.5 s, drawn on 18 cores in 10.5 s | 7.4 MB |
| 503 at 1920x1080, 24 frames | 7.6 s | 57 s on 2 cores (about 4 s a frame on a core) | 4.0 MB |

`find` took 0.3 s, and `proof` of three frames at 512 wide 9 s with the build.

For comparison, the same studies drawn by one renderer on one core, as upstream's own `run.sh`
does it, on a shared, heavily loaded development host:

| Style | Family | Build | A frame | Whole study |
|---|---|---|---|---|
| 286 Mexican papel picado | paper | 4.6 s | 0.52 s | 81 s |
| 4 Thumbprint clay | puppetry | 8.2 s | 0.78 s | 118 s |
| 503 Wet streets at night | cinematography | 9.3 s | 1.3 s (2.6 s at its triple-exposure frames) | 190 s |

Every film came out H.264 High, 1024x576, 4:2:0, BT.709, 24 fps, 144 frames, 6.0 s, 6.7 to 9.7 MB.

The adapted 503 (references/adapting.md): built in 25 s, rendered with `render` on 4 cores in
268 s on the same loaded host.
