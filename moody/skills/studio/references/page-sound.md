<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound in a page, an artifact, or a game

A page with a timeline and no sound is unfinished. Make its music, effects, and voices with
`generate_audio` as [sound.md](sound.md) says, put them in with what follows, and prove that they are
heard before you say the page is ready.

## In a page the artifact tool publishes

The page has no network: `fetch` is refused, and a sound typed in as a `data:` address uses up the
page's one megabyte. The sound is a library file the page plays:

1. Keep the mix in the library as an MP3 (`library_keep` from the workspace, tag `@tide-music`).
2. Publish with `media: [{"name": "score", "tag": "@tide-music", "kind": "audio"}]`, and address it
   in the page as `moody-media://score`.
3. Play it with one `<audio>` element, started by a click, and **let its time drive the picture**.

```html
<audio id="score" src="moody-media://score" crossorigin="anonymous" preload="auto"></audio>
<button id="play">Play</button>
```

```js
const score = document.getElementById('score');
const play = document.getElementById('play');
const cues = [[0, 'breathe'], [18, 'whale'], [38, 'expand'], [47, 'drop'], [48, 'fall']];
let mixer, meter, levels;

play.onclick = async () => {
  if (!mixer) {
    // Only needed for what follows the sound's level; the <audio> element alone already plays
    mixer = new AudioContext();
    meter = mixer.createAnalyser();
    meter.fftSize = 1024;
    levels = new Uint8Array(meter.frequencyBinCount);
    mixer.createMediaElementSource(score).connect(meter).connect(mixer.destination);
  }
  await mixer.resume();
  if (!score.paused) { score.pause(); return; }
  try { await score.play(); } catch { play.textContent = 'The sound could not start. Press again.'; }
};
score.onplay = () => { play.textContent = 'Pause'; };
score.onpause = () => { play.textContent = score.ended ? 'Play again' : 'Play'; };

function frame() {
  const time = score.currentTime;                              // the one clock
  const cue = cues.findLast(([at]) => at <= time);             // which moment this is
  if (meter) meter.getByteFrequencyData(levels);
  const low = levels ? levels.slice(1, 8).reduce((sum, one) => sum + one, 0) / 7 / 255 : 0;
  draw(time, cue[1], low);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
```

- **For more than a level** (a drum, a section, a build to a cue, a landscape of the song), take the kit that
  `moody-sound inline` puts in the page in place of this script: the `sound-and-image` skill's `references/web.md`.
- **One clock.** The picture reads `score.currentTime` on every frame and starts no timer of its
  own, so a pause, a seek, or a slow machine never parts the two. A cue is a time in the piece, the
  same number the score was written with.
- **A click starts it.** Browsers play nothing before the person acts, so the page opens on a still
  or quiet picture with a plain button that says it has sound. Never start the picture on load and
  hope for the sound.
- **`crossorigin="anonymous"` is required** wherever the element goes into Web Audio. Without it
  the page plays pure silence while its time runs on, and only a line in the browser's console says
  so.
- **Do not play parts from several `<audio>` elements**: they drift apart. A page that changes the
  music has one file per version, faded from one to the other at the same `currentTime`, or short
  sounds it makes itself with oscillators and noise.
- **Short sounds made in the page** (a chime on a click, wind) start on the same `AudioContext`,
  with a gain that ramps from 0 in 5 ms and back to 0, so nothing clicks.
- Give a volume or a mute, stop everything when the page is hidden for good, and keep the piece
  quieter than the page's own clicks where it loops as a background.

## In a Three.js game

The game is given the file: `game_play.script` with `files: ["@tide-music"]`, and
`game.sound.play('tide.mp3', { loop: true, volume: 0.4 })` in the script (the `games` skill's
`references/game-scripts.md`). It starts at the player's first key or touch.
A loop has to end where it begins: render it with its tail folded over its start, and listen to
the seam.

## Prove that it is heard

```text
cutroom listen --page site/after-bedtime.html --media score=music/tide/mix.mp3 --click "#play" --seconds 62 --cues "18 whale, 38 expand, 47 drop"
```

It opens the page as the studio does, presses the button, records what the page really plays, and
answers with its loudness, the time from the press to the first sound, any silence, how far each
cue is from the sound's own change, and the page's errors. A silent page is an error there. Fix the
cause and run it again; only then publish, and say to the person that it has sound and which button
starts it.
