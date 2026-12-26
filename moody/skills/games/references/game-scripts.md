<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Game scripts

A script is behavior the world's data cannot say: things to collect, a score, a moving platform,
an enemy, a goal, sound. It is plain JavaScript, run inside the game with one object, `game`, and
nothing else: no network, no page, no `fetch`, no `setTimeout` (use `game.after` and
`game.every`, which stop with the script and stand still while the game is paused).

Write the world first (`game_world`): a thing that is just there, spins, or bobs needs no script.
A script is for what reacts or changes.

## The rules

- The one browser feature a script may also use is Web MIDI (`navigator.requestMIDIAccess()`, the
  `studio` skill, "Playing a page from a MIDI keyboard"). Its listener outlives a replaced script,
  so have it only collect notes, and act on them in `game.onFrame`.
- A script runs once, top to bottom, when it starts. It reacts later only through the hooks it
  registers (`game.onFrame`, `game.onTouch`, `game.after`, `game.every`).
- Everything a script adds (things, hooks, timers, its line on the screen, sounds) is taken away
  when the script is replaced, removed, or fails. Replacing a script restarts it from the top.
- A script that throws, while starting or in a hook, is stopped and reported in `problems` with
  its line; the game and the other scripts go on. Fix the line and write the script again.
- Places are meters: `[x, y, z]`, y up, the floor's top at 0, the player starting at `[0, 0, 0]`
  facing +z. A thing's place (`at`) is the middle of its bottom.
- Ids are shared with the world: a script's thing cannot take an id the world already has.
- At most 12 scripts, each at most 64 KB.

## `game`

| Name | What it does |
|---|---|
| `game.thing(id)` | The thing with that id (the world's or a script's) as a handle, or `null`. |
| `game.things(prefix)` | Handles to every thing whose id starts with `prefix` (all of them without one). |
| `game.add(fields)` | Adds a thing with the world's fields (`shape`, `at`, `size`, `color`, `glow`, `spin`, `solid`, ...; `shape` defaults to `box`, `id` to the script's name and a number) and returns its handle. A wrong field throws. |
| `game.onFire(fn)` / `game.onHit(fn)` / `game.onKill(fn)` | Calls the function when the player fires, when a shot hits (`{ thing, at, distance, damage }`), and when a target falls (its handle). |
| `game.aim()` / `game.ammo` / `game.reload()` | What the player aims at now (`{ thing, at, distance }` or `null`; `thing` a handle or `null`), the shots left before a reload, and a reload. |
| `game.burst(at, options)` / `game.mark(at, options)` | A burst of particles, or a flat stain on a surface, at a place; `options` takes `color` and `count` or `size`. |
| `handle.name` | What the game calls a thing on screen (its `label`, else its species or kind): use it in words the player reads, never its id. |
| `game.banner(text)` / `game.restart()` | Words across the middle of the screen; the game started over. |
| `game.sound.effect(name, volume)` | A built-in sound, with no file: an action's name (`rifle`, `bow`, `water`, `camera`, ...), `hit`, `down`, `reload`, `empty`, `win`, or `bite`. |
| `game.player` | The player: `at` (`[x, y, z]` of its feet), `speed`, `grounded`, `place(x, y, z)`, `launch(speed)` (throws it up, in m/s), `distanceTo(thing or [x, y, z])` (meters, middle to middle). |
| `game.onFrame((dt, time) => ...)` | Calls the function every frame with the seconds since the last frame and since the script started. |
| `game.onTouch((thing) => ...)` | Calls the function when the player begins to touch a thing (once per touch; walking through a thing with `solid: false` touches it too). |
| `game.after(seconds, fn)` / `game.every(seconds, fn)` | Calls `fn` once later, or again and again; each returns a function that cancels it. |
| `game.time` | Seconds since the script started. |
| `game.hud(text)` | Shows one line of text at the top right for this script; `''` hides it. |
| `game.file(name)` | The bytes (`ArrayBuffer`) of one of the game's files, or `null` (see [Files a script reads](#files-a-script-reads)). |
| `game.sound.play(name, { loop, volume })` | Plays an audio file of the game's (`.mp3`, `.ogg`, `.wav`); returns `{ playing, stop() }`, `playing` false again once a sound that does not loop has ended. Sound starts at the player's first key or touch. |
| `game.sound.tone(frequency, seconds, volume)` | Plays a short beep (hertz, seconds, 0 to 1). |

A creature or a thing with `health` also has `health`, `down`, and `hurt(damage)` on its handle.
A thing's handle has `id`, `at` (read it, or set it to move the thing), `visible` (set `false` to
hide it; hidden things are not solid), `removed`, `get(field)`, `set({ field: value, ... })`, and
`remove()`. `set` takes only the fields to change (`thing.set({ color: '#3ddc84' })`,
`gate.set({ at: [x, y, z] })`); the others stay as they are. Moving a solid thing under the player
carries the player with it, and a solid moved into the player lifts it onto the solid's top, or
leaves it where it is if it does not fit there.

## Files a script reads

A script reads only the files it was given. Give `game_script` the Library tags of what it reads in
`files` (`files: ["@theme"]`): each entry's newest file joins the game's files under its own file
name (`theme.mp3`, or `theme-2.mp3` where the game already has a file of that name), as the
result says, and the script reads it by that name with `game.file` or `game.sound.play`. A file the
script was not given is not there: `game.file` returns `null` and `game.sound.play` throws.

## Collect coins with a score

```js
// Eight spinning rings around the start; touching one collects it.
const total = 8;
let score = 0;
for (let i = 0; i < total; i += 1) {
  const angle = (i / total) * Math.PI * 2;
  game.add({
    id: `coin-${i + 1}`,
    shape: 'torus',
    at: [Math.sin(angle) * 5, 0.4, Math.cos(angle) * 5],
    size: [0.7, 0.7, 0.15],
    color: '#ffc83d',
    glow: 0.4,
    metal: 0.6,
    rough: 0.3,
    spin: 120,
    bob: 0.2,
    solid: false,
  });
}
game.hud(`Coins 0 / ${total}`);
game.onTouch((thing) => {
  if (!thing.id.startsWith('coin-')) return;
  thing.remove();
  score += 1;
  game.sound.tone(660 + score * 60, 0.12);
  game.hud(score === total ? `All ${total} coins!` : `Coins ${score} / ${total}`);
});
```

## A score for a hunt

```js
// A point for every animal brought down, and a word when the last one falls.
let score = 0;
game.hud('Score 0');
game.onKill((thing) => {
  score += thing.id.startsWith('bear') ? 5 : 1;
  game.hud(`Score ${score}`);
});
```

## A platform that moves

```js
// A lift that glides out and up and back again, carrying whoever stands on it.
const lift = game.add({ id: 'lift', shape: 'box', at: [3, 1, -4], size: [2.5, 0.3, 2.5], color: '#7aa2ff' });
game.onFrame((dt, time) => {
  const t = (1 - Math.cos(time * 0.8)) / 2; // 0, out to 1, and back, smoothly
  lift.at = [3 + t * 6, 1 + t * 1.5, -4];
});
```

## A switch that opens a gate

```js
// Touching the button turns it green and raises the gate overhead, so the way on is open.
const button = game.add({ id: 'button', shape: 'cylinder', at: [0, 0, 4], size: [1.2, 0.2, 1.2], color: '#e04848', solid: false });
const gate = game.add({ id: 'gate', at: [0, 0, 7], size: [6, 2.4, 0.4], color: '#8a8f99' });
game.onTouch((thing) => {
  if (thing.id !== 'button' || button.get('color') === '#3ddc84') return;
  button.set({ color: '#3ddc84', glow: 0.6 });
  game.sound.tone(520, 0.15);
  gate.set({ at: [0, 3, 7] });
});
```

## Music from a file

```js
// Loops the game's music quietly once the player presses a key or touches the screen.
// game_script was given files: ["@theme"], and its result named the file theme.mp3.
const music = game.sound.play('theme.mp3', { loop: true, volume: 0.4 });
game.hud('♪');
game.every(1, () => game.hud(music.playing ? '♪ Music' : '♪'));
```

The file must be one the script was given, read by the name the game keeps it under.
