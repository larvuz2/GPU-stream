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
A script is for what reacts or changes. The first version of a game sends its scripts in the same
`game_world` call, as `scripts` (`[{"name": "rules", "code": "..."}]`); `game_play.script` replaces one
later.

**Keep that first call short**, under about 7,000 characters, up to about 9,000 where it needs a
map and an enemy: the person waits while it is written. Anything repeated (board squares, windows,
walls, roofs, holes, customers) is a list and a loop in the script, never typed out in `things`.
**Short is never bare**: a backdrop (skyline, stands, hills, a moon), lights, and one detail cost
a loop each.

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
| `game.sound.effect(name, volume)` | A built-in sound, with no file: an action's name (`rifle`, `bow`, `water`, `camera`, ...), `hit`, `down`, `reload`, `empty`, `win`, `bite`, `ding`, `cash`, `sizzle`, `knock`, `plop` (into a cup), `meow`, `purr`, `footstep`, `growl`, `heartbeat`, `kick`, or `crowd`. |
| `game.player` | The player: `at` (`[x, y, z]` of its feet), `speed`, `grounded`, `facing` (degrees, as `turn`; from the eyes, where the view looks), `place(x, y, z)`, `launch(speed)` (throws it up, in m/s), `distanceTo(thing or [x, y, z])` (meters, middle to middle), `wear(things)`. |
| `game.onFrame((dt, time) => ...)` | Calls the function every frame with the seconds since the last frame and since the script started. |
| `game.onTouch((thing) => ...)` | Calls the function when the player begins to touch a thing (once per touch; walking through a thing with `solid: false` touches it too), and when a `chase` creature reaches and bites it. |
| `game.camera` | `at`, `direction` (a unit vector), `look(thing or [x, y, z], seconds)` (turns to it and back; without `seconds` the view stays, so a first-person game starts facing its way in), `shake(meters, seconds)`. |
| `game.path(from, to)` / `game.sees(a, b)` | The corners to walk round solid things, and whether nothing solid is between: each a place, a thing, or `'player'`. A `chase` creature already does both. |
| `game.after(seconds, fn)` / `game.every(seconds, fn)` | Calls `fn` once later, or again and again; each returns a function that cancels it. |
| `game.time` | Seconds since the script started. |
| `game.hud(text)` | Shows one line of text at the top right for this script; `''` hides it. |
| `game.file(name)` | The bytes (`ArrayBuffer`) of one of the game's files, or `null` (see [Files a script reads](#files-a-script-reads)). |
| `game.sound.play(name, { loop, volume })` | Plays an audio file of the game's (`.mp3`, `.ogg`, `.wav`); returns `{ playing, stop() }`, `playing` false again once a sound that does not loop has ended. Sound starts at the player's first key or touch. |
| `game.sound.tone(frequency, seconds, volume)` | Plays a short beep (hertz, seconds, 0 to 1). |
| `game.stat(name, value, { max, color })` | A named number on screen, with a bar where `max` is given; `null` takes it away. |
| `game.button(id, label, press, { key })` | A button on screen, for the pointer, a finger, and a key; a `null` label takes it away. |
| `game.dialog(title, text, { label: fn })` | Holds the game still with words and choices; a choice closes it and runs. |
| `game.win(text, { title, button })` / `game.lose(...)` | Ends the round with words and a play-again button. The title and button are already in `play.language`; give them only for other words. Use these, never a dialog, to end a game. |
| `game.onTap((thing, at, on) => ...)` | A tap or click: the thing under it, or `null`, and the place. It passes lights, paths, and anything less than half opaque. `on({ z })` (or `x`, `y`) is where the tap meets that plane: a goal, a wall, a dartboard, with nothing to catch it. |
| `game.onDrag((thing, at, onto) => ...)` | Lets things be dragged: `at` is where it was let go, and `thing.at` still where it was lifted from; `false` leaves it there. |
| `game.onSwipe((way) => ...)` | A swipe, an arrow, or W A S D: `way` is `'left'`, `'right'`, `'up'`, or `'down'`. |
| `game.onFall(() => ...)` | The player fell 12 m below the floor and is back at the start. For a shallower fall (a roof to a street), test `game.player.at[1]` yourself. |
| `game.pointer` | `at`, `thing`, `down`, and `on(plane)` of the mouse or finger. |
| `game.onKey((code) => ...)` / `game.held(code)` | A key going down, and whether it is held (`'KeyD'`, `'Space'`). |
| `game.control(1)` / `game.control(2)` | `{ x, y, fire }` of one player on a shared keyboard: W A S D and Space, or the arrows and Enter. |
| `game.onCollide(a, b, (first, second) => ...)` | Things whose ids start with `a` and with `b` begin to meet; `b` may be `'player'`. |
| `game.meter({ type, label, zone, speed, seconds }, (value, good) => ...)` | A gauge the player works with the action button: `charge` (hold, let go), `sweep` (press as the marker passes), `tug` (hold and ease off). |
| `game.random()` / `game.shuffle(list)` | Chance, the same every time the game plays itself. |
| `game.save(key, value)` / `game.load(key, fallback)` | A small value kept in the player's browser for the next visit (a best score). |
| `game.solve(() => move)` | How a good player plays, for `game_play` (below). |

A thing also moves itself: `handle.slide([x, y, z], seconds, done, hop)` (to a place), `fling([vx, vy, vz],
{ seconds, gravity, done })` (a projectile), `follow(way, speed, { loop, side, done })`, `stop()`,
and `moving`. `slide({ at, turn, tilt, lean }, seconds)` also turns and tips it: `tilt` leans it
forward, `lean` sideways (both are fields too, to lie down, fall, or dive; drawn only). An animal
holds a `pose`: `sit`, `lie`, `dive`, `cheer`, or `none`. `way` is a list of places, or a `path` thing (its handle or id): onward from where the
thing stands, all the way round a closed one, `side` meters right of the middle. A creature or a thing with `health` also has `health`, `down`, and `hurt(damage)` on its handle.
A thing's handle has `id`, `at` (read it, or set it to move the thing), `visible` (set `false` to
hide it; hidden things are not solid), `removed`, `get(field)`, `set({ field: value, ... })`, and
`remove()`. `set` takes only the fields to change (`thing.set({ color: '#3ddc84' })`,
`gate.set({ at: [x, y, z] })`); the others stay as they are. Moving a solid thing under the player
carries the player with it, and a solid moved into the player lifts it onto the solid's top, or
leaves it where it is if it does not fit there.

## A rolling ball

`ball.roll([vx, vz], { friction, bounce, into, done, hit })` rolls a thing on the level at that
speed in m/s: golf, pool, bowling, pinball, air hockey, marbles. It slows by `friction` (m/s each
second, default 3, so it goes `v * v / (2 * friction)` meters), bounces off solid things (`bounce`
is the share of speed kept), and knocks other rolled things; `ball.roll([0, 0])` makes one that
waits to be hit. `into` is a thing, `[x, z, radius]`, or a list of them; `done(target)` is called
once, with the one it went into or `null` where it came to rest; `hit(thing)` at each bounce.

## The player as something else

`play.ride` `cat` or `dog` (or another animal) makes the player that animal, which walks, jumps,
and faces as the player does: never glue a made body over the person. For a body no `ride` has,
add its parts around `[0, 0, 0]` facing +z and call `game.player.wear(parts)`.

## Words in the player's language

Set `play.language` (`en`, `es`, `fr`, `de`, `it`, `pt`, `ja`, `ko`, `zh`): the end card, hints,
and buttons follow. Write your own words (stats, banners, signs, `hintText`) in it too. A word that
must be read is a `sign`, which stands and faces the viewer; a `tile`'s text lies on its top.

## Roads, trails, and rivers

One `shape: "path"` thing draws it: `points` (world `[x, z]`, curved through), `width`, `closed` for a
loop, `color`, and `style` (`road` adds edge and middle lines in `ink`, `water` ripples). Never build
one from turned boxes. Its handle measures it: `along(share, side)` is the place `share` (0 to 1) of
the way along, `side` meters right of the middle, and `locate(place)` answers `{ share, off }`: how
far along the nearest point is and how many meters off the middle the place lies. A lap is `share`
passing from near 1 back to near 0; off the road is `Math.abs(off) > width / 2`; a good driver in
`solve` steers `{ to: road.along(share + 0.05) }`.

## Jumps a person can make

At the default knobs (`jumpHeight` 1.3 m, `runSpeed` 5 m/s, gravity 24) a running jump is in the
air about 0.66 s and covers about 3.3 m; letting go early cuts it short. Make gaps at most 2.5 m
and steps up at most 0.9 m. With other knobs, air time is `2 * sqrt(2 * jumpHeight / gravity)`
seconds, and the reach is that times `runSpeed`; keep a quarter in hand.

## Saying how to play it

`game_play` cannot guess a board or a race. End every such script with `game.solve`, which gives
the next move of a good player, or `null` to wait:
`{ tap: thing or [x, y, z] }`, `{ drag: [thing, onto or [x, y, z]] }`, `{ key: 'KeyF' }`,
`{ button: 'id' }`, `{ move: [right, forward], jump, fire }`, or `{ to: [x, y, z] }` (drive, walk,
or fly there; on foot round solid things, stopping `within` meters where given). A thing is its
handle or id.

- It is asked five times a second. `move` and `jump` are held until the next answer; `jump: true`
  is a full jump.
- `button` presses a `game.button` by its id or label. A `game.dialog` is answered by itself, with its first
  choice.
- Play stops at `win` or `lose`; only they (and `goal: "clear"`) count as an ending. The facts give
  the end card in `end`. The picture has no words of the screen.

Prove it can be won with `steps: [{"seconds": 60, "solve": true}]`, and that it can be lost with
steps that do nothing (`[{"seconds": 30}]`) or, where waiting never loses, bad moves
(`[{"seconds": 30, "move": [1, 0]}]`).

## Patterns by genre

A board or cards (`play`: `view: "top"`, `move: "none"`): `shape: "tile"` things with `icon`, `text`,
`color`, `back`, and `down: true` for a face-down card; `onTap`, `onDrag`, or both where a piece
moves; `slide` to move a
piece. A side view (`view: "side"`): boxes for ground and ledges, `onCollide` with `'player'` for
pickups, `follow` for a patrolling enemy. A race (`move: "drive"`, `ride: "car"`): a closed
`style: "road"` path, a start line of tiles across it at `along(0, side)`, rivals as `car` scenery
that `follow(road, speed, { loop: true, side })`, laps from `locate` in `onFrame`. A tower defense:
a `plain` path, enemies that `follow` it with `done` for the one that gets through, tiles beside it
to build on. A trail or a walk: an open path, goals placed at `along(share)`, `off` for straying. A
sky seen from above (`view: "fixed"`, `move: "fly"`, `ride: "ship"`, `action`, `auto: true`):
enemies with `health` flung at the player, `onKill` for the score. Lanes to a beat
(`view: "fixed"`, `move: "none"`): a note tile per beat that `slide`s to a pad, `onKey` and `onTap`
for the pads.

**Cook or serve** (`view: "fixed"`, `move: "none"`, `span: [across, up]`): a row of stations
in front, one loop over `{ name: color }`; customers behind, facing the viewer
(`shape: "animal"`, `species: "person"`, `behavior: "stand"`, `turn: 0`), each with an order card
of small copies of what they want and a patience bar (a box whose `size` shrinks in `game.every`);
`onTap` adds to a stacked product, or serves it when it matches. Win at so many served, lose at so
many walked out.

**Aim and roll** (`view: "top"`): boxes for walls, a flat dark cylinder for the cup, `onDrag` on
the ball, pulled back like a sling:
`ball.roll([(x - at[0]) * 3, (z - at[2]) * 3], { into: cup, done })`, where `[x, , z]` is `ball.at`.
Give the ball back its place after water.

**Fixed cameras** (`view: "fixed"`): at a low `angle` (10 to 20) `span`'s second number is the
height seen at `center`; on a phone the first number, the width, sets the distance, so keep it
under 10 and what matters inside it.

**Hunted in the dark** (`view: "first"`, `torch: true`, `ambience: "room"`, `look` with low
`sunStrength`, `ambientStrength` 0.5, `fog` 24, a `ground` of its own, and `spawn` on the map's
start): the map is strings, walls a loop of 2 m boxes, keys that glow and `spin`, a few lamps, and
the hunter one `animal` (`zombie`, `behavior: "chase"`, `pace` under the player's 5) that already
goes round walls and loses the player out of sight:

```js
const MAP = ['#########', '#K..#..K#', /* ... */ '#...S...#', '#########'];
const at = (c, r, y = 0) => [(c - 4) * 2, y, (r - 7) * 2]; // the spawn is at the S
game.camera.look([0, 1.4, 0]); // face into the maze
const it = game.add({ id: 'it', shape: 'animal', species: 'zombie', behavior: 'chase', pace: 2.2, at: at(4, 5) });
const keys = [], far = [at(1, 1), at(7, 1), at(1, 13), at(7, 13)]; // and push each key as the map is read
let got = 0;
game.onTouch((thing) => {
  if (thing.id === 'it') { game.camera.look(thing, 1.5); game.camera.shake(0.25, 1); return game.lose('It got you.'); }
  if (thing.id.startsWith('key')) { thing.remove(); got += 1; }
});
game.onFrame((dt) => {
  if (game.sees(it, 'player')) { /* growl once, heartbeat faster as distanceTo falls */ }
});
// solve: head for the goal whose way keeps furthest from it.
const apart = (way) => Math.min(99, ...way.map((p) => Math.hypot(p[0] - it.at[0], p[2] - it.at[2])));
game.solve(() => {
  const goals = got < 3 ? keys.filter((k) => !k.removed).map((k) => k.at) : [at(4, 9)]; // then the exit
  const safe = goals.find((g) => apart(game.path('player', g)) > 2);
  return { to: safe || far.sort((a, b) => apart(game.path('player', b)) - apart(game.path('player', a)))[0] };
});
```

**Aim at a target** (penalties, darts, basketball; `view: "fixed"`, `move: "none"`, `ride: "none"`,
`angle` 14): `onTap((t, p, on) => { const aim = on({ z: GOAL }); ... })`, the ball `slide`s there with
a `hop`, a miss grows with how near the edge they aim, and a keeper is a person who dives:
`keeper.set({ pose: 'dive' }); keeper.slide({ at: [side * 1.2, 0.9, GOAL + 0.3], lean: side * 60 }, 0.45)`.
`cheer` on a goal. `solve` answers `{ tap: [x, y, GOAL] }`.

**Snake and other grids** (`view: "top"`): squares made in a loop, the body a list of cells,
`onSwipe` to turn, a step in `onFrame` every so often, `slide` for each part. Wait for the first
swipe before moving. `solve` answers `{ key: 'ArrowUp' }` from a search of the free cells.

**A platformer played by an animal** (`view: "side"`, `ride: "cat"`, `floorSize: [0, 0]` or a
check of `at[1]` for falls): roofs from a list of `[x, width, height]`, a pickup on each, a `dog`
that `follow`s back and forth, `onFall` for the lost life. `solve` holds `move` toward the next
pickup and jumps near a roof's edge.

## Files a script reads

A script reads only the files it was given. Give `game_play.script` the Library tags of what it reads in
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
// game_play.script was given files: ["@theme"], and its result named the file theme.mp3.
const music = game.sound.play('theme.mp3', { loop: true, volume: 0.4 });
game.hud('♪');
game.every(1, () => game.hud(music.playing ? '♪ Music' : '♪'));
```

The file must be one the script was given, read by the name the game keeps it under.
