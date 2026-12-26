# Split-chat ads

Renders a vertical ad (1080x1920, 30 fps): a film on top, the studio's chat below it, built from the studio's own
components, with a hand that works its cards, captions that follow the voice, and a mixed soundtrack. A frame is a
function of its time, so renders are repeatable. An ad is one file, `ads/<name>.ts`; no media is kept here.

## The ads

| Ad | What it shows | Render |
| --- | --- | --- |
| 01 `angrier` | A baby dragon who cannot breathe fire is made angrier until the chat burns. | `node render.ts --ad angrier --media <media>` |
| 02 `closer` | Two black holes, drawn by shaders, are pushed together until one swallows the chat. | `node render.ts --ad closer --media <media>` |
| 03 `channel` | One chat runs a whole channel: twenty videos posted, the second where viewers leave found and cut, the winning lane grown, an ad approved, and a first sale. | `node render.ts --ad channel --media <media>` |
| 04 `episode` | A candle ad that is an episode of a micro show: its brand makes the candle a season, picks who lit it, posts it, and the film cuts to black on a second candle. | `node render.ts --ad episode --media <media>` |

Ad 03 must not be posted until Growth is live and ads are open to everyone: it shows both. Its numbers are
examples, and the frame says so.

## The media folder

`--media <folder>` holds what an ad names, relative to it:

- `clips/<clip>.mp4` (or `.mov`, `.webm`), 9:16, one per shot name. A shot may list `stills`, pictures of `keys/`
  shown in turn until its clip exists, so an ad can be timed before its clips are made.
- `keys/<name>.jpg` (or `.png`, `.webp`), the look tiles' pictures and the stills.
- `../audio/...`: the voice, the effects, and the music the ad names. The voice is one take with its transcript,
  `{"words": [{"text", "start", "end", "type"}]}`. Only the times are used: captions show the ad's `SCRIPT` words,
  which take the spoken words one for one, so the two must have as many words. `audio_event` entries are skipped.

Angrier's clips are `c01` to `c11`: the egg hatching and the sketch hero, the blush and puff, anime, clay, 3D,
grumpy, furious, inhale, fire, the flight, the cliff.

Episode's clips are `hall`, `ring`, `label`, `feed`, `street`, `bakery`, `sneaker`, `sauce`, `ex`, `neighbor`,
`double`, `post`, `behind`, `hand`, and `match`. `feed` (dull ads flicked past until the hall stops the thumb) and
`post` (the episode flying to the networks' marks) are pages drawn frame by frame outside this folder; `FEED` and
`POST` in `ads/episode.ts` mirror the times inside them.

## Shader ads

An ad whose film is drawn by shaders needs no media but its sound: its clips are rendered beforehand from
`shaders/<ad>/` by `shade.ts`, and its look tiles are stills of the same shaders.

```sh
node shade.ts shaders/closer/c04.glsl --seconds 10 --out <media>/clips/c04.mp4 --scale 0.3 --workers 2
node shade.ts shaders/closer/c02.glsl --still 1 --out <media>/keys/look_blueprint.jpg
```

A shader is written as Moody's `shaders` skill has it: `mainImage`, `iTime`, `iResolution`, `iFrame`, the skill's
library by name, and `#include "file.glsl"` for a file beside it. It has no passes or channels, so a long clip can
be rendered in parts with `--from` and `--seconds` and joined. A clip that plays through a beat of the ad carries
that beat in its own timing constants, counted from the shot's `at`.

## A wall

An ad with a `wall` draws its film instead of playing shots (`src/wall.ts`): screens standing in a hall, each a
clip, with its audience as points of light, a camera on keys, a retention curve and a filmstrip over the hero, and
moments hung from the voice (the cut, the winner growing, the sale). Ad `channel` is made this way. Its clips are
named from the media folder itself, as `clips/<name>` or `tiles/<name>`, each screen listing what it may play in
order of preference; `clips/knock_a` opens on the title card and `clips/knock_b` on the knock. It is drawn with
WebGL on swiftshader, so any machine draws the same frame. `loop` fades an ad's last frames into its first.

```sh
node render.ts --ad channel --media <media> --scale 0.5 --workers 2 --out <media>/../out/draft.mp4
```

## The exit, the labels, and the panel's parts

`exit` is how the panel leaves: `burn`, from the top down in flames, `dark`, its light drawn out, or `swallow`,
drawn whole into the point `into` of the film (`src/swallow.ts`). For a swallow, each render page first pictures the
panel and then bends that picture; `--serve` shows a plain panel in its place. `blackout` holds the film pure
black, uncaptioned.

`labels` are facts set over the film, centered at `x` with their top at `y`, in CSS pixels of the 432x768 frame:
`text`, a smaller `sub`, `from`, `until`, and a `leader` to a point or a dimension `span` between two, which draw
on. `quiet` makes a small credit and `title` a show's title card. Embers with `toward` are dust falling into a point.

Besides cards, the conversation takes `part` entries (`src/parts.tsx`): among them `season`, a list of episodes
that slam in, with later seasons stacking over it; `post`, the studio's approval card with the networks' marks; and
`clear`, which as a `fresh` entry empties the panel.

## Making the next ad

1. Copy `ads/angrier.ts` to `ads/<name>.ts`. Write its cards, shots, and `SCRIPT`, a caption line each.
2. Record the voice as one take, transcribe it, and set `TAKE` and `words`. `CUT` and `RESUME` split it once, where
   the picture needs more room than the take left.
3. Set `B`, the beats no word sets, and each shot's in-point and speed. What lands on a word follows the transcript
   through `said`.
4. Look at stills, then render.

Keep important text out of the top 250, right 130, and bottom 370 pixels of the 1080x1920 frame.

## Commands

Run in this folder; the studio's `moody/web/node_modules` provides the dependencies, and Playwright is the global one.

```sh
node render.ts --ad angrier --media <media>                      # <media>/../out/angrier.mp4, mix included
node render.ts --media <media> --still 1,6.4,14.7 --scale 0.5    # a contact sheet of those times
node render.ts --media <media> --from 14 --to 18 --scale 0.5     # part of the ad, quickly
node mix.ts --media <media>                                      # the soundtrack alone, with its loudness
node render.ts --media <media> --serve 5300                      # the page in a browser, ?t=12.5
```

`--audio <file>` uses a finished soundtrack instead of the mix; `--out`, `--workers`, `--clips`, `--words`, and
`--keys` override the defaults.
