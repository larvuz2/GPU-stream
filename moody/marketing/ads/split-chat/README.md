# Split-chat ads

Renders a vertical ad (1080x1920, 30 fps): a film on top, the studio's chat below it, built from the studio's own
components, with a hand that works its cards, captions that follow the voice, and a mixed soundtrack. A frame is a
function of its time, so renders are repeatable. An ad is one file, `ads/<name>.ts`; no media is kept here.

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
