<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Paper Theater (`theater`)

A toy theater of layered cut paper. The settings are sheets of torn and cut paper standing one
behind another, so when the camera trucks across the stage the far hills drift and the near
fences slide past. The cast are jointed paper puppets with brass split pins at their shoulders,
elbows, and knees: they walk, run, point, wave, sit, kneel, jump, fall, and talk, on the words
that name what they do. Storybook captions in IM Fell English sit on torn strips of paper at the
top of the frame, a change of place turns the page or draws the curtain, and rain, snow, leaves,
and stars fall as bits of paper. Everything is drawn in code; no picture is needed.

## What it is for

Any story with someone in it who wants something:

- a fable, a parable, a fairy tale, a legend;
- a moment of history told through the people in it;
- an anecdote or a family story ("my grandfather's first job");
- how a company or a product began, told as the people who made it;
- a day in someone's life, a lesson learned the hard way.

It is not for numbers (`chart`), places on a map (`map`), how something works (`sketch`), or a
line that is the point by itself (`words`). The same story told as silhouettes against a glowing
sky is `shadow`; choose it for a myth, a drama, or a quiet, moody story.

## The look

- Warm cut paper: cream, ochre, terracotta, rose, leaf, sky, deep blue, charcoal, and the
  tones mixed from them. Every color is a role, never hex.
- Each sheet of paper has a fine tooth and fibers, a torn white edge where it was torn, a soft
  shadow on the sheet behind it, and a slight bevel, so the stage reads as real paper under a
  lamp.
- The puppets are flat shapes, one per limb, pinned at the joints; they turn by narrowing to an
  edge and widening the other way, as a paper puppet is turned in the hand. They move on twos,
  as stop motion does.
- The time of day colors the whole stage: dawn is rose and peach, day is clear, dusk is warm
  and long-shadowed, night is deep blue with a moon, stars, and lit windows. Puppets darken
  with the night, but less than the scenery, as if lit by the stage lamps.
- Captions are IM Fell English on a torn strip of pale paper over a strip of colored paper,
  tilted a little.

## The stage

The stage is three frames wide. A grown person is 28% of a vertical frame tall (half of a
horizontal one), and everyone stands on one ground line. The named places stand on that line:

| Place | Where |
| --- | --- |
| `center` | the middle of the stage |
| `left`, `right` | a quarter of a frame either side of the middle, inside the wide shot |
| `near-left`, `near-right` | an eighth of a frame either side of the middle |
| `far-left`, `far-right` | most of a frame either side, outside the wide shot (truck the camera there) |
| `offstage-left`, `offstage-right` | just outside the wide shot, for entrances and exits |

Any place takes an offset in heights of a person: `"right+0.4"` is four tenths of a person to
the right of `right`, `"far-right-0.45"` a little left of `far-right`. Use offsets to stand two
people side by side rather than on top of each other (a person is about half a height wide).

Named views: `wide` (the middle at zoom 1), `close` (the middle at 1.5), `close-left` and
`close-right` (at 1.6), `far-left` and `far-right` (the ends of the stage at zoom 1). A view on a
place, `{"at": "left", "zoom": 1.35}`, frames the people standing there: the closer the zoom,
the more it tilts down to their faces. No view pulls out past zoom 1, where the paper ends. A
scene's `world` can name more: `"world": {"views": {"dock": {"at": "far-right+0.3", "zoom": 1.4}}}`,
and places of its own, `"world": {"places": {"balcony": [1900, 700]}}` in stage pixels; a view on
a place off the ground line (a balcony, a window) centers on it as given. A view on an element's
id, `{"at": "mara1", "zoom": 1.35}`, frames the place that element first stands at, just as a
view on that place does: it does not follow an actor that walks away, so frame where a walk ends
by the place it goes `to`.

The opening setting can also be given as `"world": {"setting": "village", "time": "day"}`; it
shows only in a scene with no `scene` element. The first `scene` is on from the first frame,
whatever its cue, and arrives from a blank page.

## The cast

Every character is an entry in the scene's `cast`, named by a short id that the `actor`
elements use as `who`. A person takes:

- `age`: `child`, `adult` (the default), or `elder`;
- `build`: `slim`, `average`, or `broad`; `height` (1.0 is an adult's);
- `skin`: 0 (lightest) to 5 (deepest);
- `hair`: `{"style": S, "color": ROLE}`, with S one of `short`, `long`, `bun`, `curly`,
  `ponytail`, `bald`;
- `outfit`: `{"top": T, "colors": [ROLE, ROLE]}`, with T one of `shirt`, `coat`, `dress`,
  `robe`, `armor`, `suit` (the first color is the top, the second the trousers or trim);
- `extras`: any of `hat`, `crown`, `glasses`, `scarf`, `beard`, `bag`, `cane`, `sword`,
  `staff`; an extra can be `{"name": "hat", "color": "deep-blue"}`, which paints the hat, the
  crown, the scarf, the bag, the cane or staff, a sword's hilt and sheath, the frames of the
  glasses, or the beard (a beard otherwise takes the hair's color).

A color is one of the paper roles: `white`, `cream`, `sky`, `deep-blue`, `leaf`, `moss`, `ochre`,
`terracotta`, `rose`, `charcoal`, `umber`, `stone`. `check` names any other word in the cast,
with the words it could be.

An animal is `{"kind": K, "color": ROLE}` with K one of `dog`, `cat`, `fox`, `horse`, `bird`, and
`size` to make it bigger or smaller. Animals take the same actions: a dog walks on four legs, a
bird hops where others walk and flies where others run.

```json
{
  "cast": {
    "mara": {"kind": "person", "age": "child", "skin": 2, "hair": {"style": "ponytail", "color": "terracotta"},
             "outfit": {"top": "dress", "colors": ["leaf", "cream"]}},
    "sailor": {"kind": "person", "age": "elder", "build": "broad", "skin": 4, "hair": {"style": "short", "color": "white"},
               "outfit": {"top": "coat", "colors": ["deep-blue", "ochre"]}, "extras": ["hat", "beard", "cane"]},
    "pip": {"kind": "dog", "color": "ochre"}
  }
}
```

Make the characters tell apart at a glance: a different age or build, a different hair style,
and outfits in colors that differ from each other and from the setting behind them (a leaf dress
in a forest disappears). A hat, a beard, a cane, or a crown is what a viewer remembers.

## The shape of a story

1. **The event** (first 3 seconds). The first `scene` at `"start"` with `"transition": "cut"` (the
   default turns a blank page first), the lead already on it (`"arrive": "none"`), the
   camera already on them, and something happens to them on the first words: a boat leaves without
   them, a stranger runs through, a storm breaks. They react, and the first caption says it ("The
   boat left without her"), never "Once upon a time".
2. **Where, and who.** Pull back to `wide`: the place and the time in a few words. Each other
   character walks in from `offstage-left` or `offstage-right`, or stands in place, on the word
   that names them; a wave or an expression on their name.
3. **The want.** What they wait for, look for, or need: a sad expression, sitting down, a
   point toward the far end of the stage. Come back in to `close`.
4. **The turn.** Something changes: a new setting turns the page (often a new time of day),
   a new character arrives, someone runs. Truck the camera after the action
   (`far-left`, `far-right`).
5. **The resolution.** The want is met: the characters meet, wave, jump; weather or stars come
   in; the last caption in italics. Push in on the ending and hold it.

Two or three settings is plenty for a minute. `cutroom motion preview theater --out
sheet.jpg` draws the built-in demo, a girl waiting for her father's boat, as a sheet of stills.

## The kinds

Every element has an `id`, a `kind`, an `at`, and an `until`. `cutroom motion kinds theater`
prints every field.

### `scene`: a setting

`setting` is `city`, `village`, `forest`, `mountains`, `sea`, `desert`, `field`, `castle`,
`room`, `space`, or `snow`; `coast`, `beach`, and `harbor` are the sea, `countryside`, `farm`,
and `meadow` the field, `town` the village, `woods` the forest, `interior` and `house` a room,
`palace` the castle, and `winter` the snow. `time` is `dawn`, `day`, `dusk`, or `night`
(`morning` and `sunrise` are dawn, `noon` is day, `evening` and `sunset` are dusk, `midnight` is
night); space is always night. `seed` gives another arrangement of the same place. `transition`
is how it replaces the one before: `page` (the default) turns the page from the right, `curtain`
closes the curtains before its cue and opens them after, `fade` dissolves from the last picture
of the one before, or `cut`; `dur` is the frames it takes. A setting lasts until the next one
begins, whatever its `until`.

```json
[
  {"id": "village", "kind": "scene", "at": "start", "until": {"word": "evening"}, "setting": "village", "time": "day"},
  {"id": "harbor", "kind": "scene", "at": {"word": "evening"}, "until": "end", "setting": "sea", "time": "dusk", "transition": "page"}
]
```

Night falling on the same place is a second `scene` of the same setting with `"transition":
"fade"`.

### `actor`: a member of the cast on the stage

`who` names a cast entry; `place` is where it first stands; `face` is `right` or `left`.
`actions` each have their own `at` cue:

- `{"at": CUE, "do": "walk", "to": PLACE}`, `run` likewise: it turns, goes there at its own
  pace (faster if the next action comes sooner), and stands;
- `stand`, `wave`, `talk` (the mouth moves on the voice's words until the next action),
  `point` (`"aim"` in degrees up), `sit` (`"seat": false` to sit on the ground), `kneel`,
  `jump` (with `to`, a leap there), `fall`;
- `{"at": CUE, "expression": E}`, E one of `neutral`, `happy`, `sad`, `angry`, `surprised`,
  `scared`;
- `{"at": CUE, "face": "left"}` turns it round.

`scale` makes an actor bigger or smaller (above 0). Give each action its own cue, with one
exception: actions on the cue of a `walk` or `run` with `to`, or of a `jump`, wait for it to end,
so a walk to `left` and a `wave` on one cue walks there and then waves. Two other actions on
one cue would leave only the last, and `check` says so.

```json
{"id": "sailor", "kind": "actor", "who": "sailor", "at": {"word": "evening"}, "until": "end", "place": "offstage-right", "face": "left",
 "actions": [{"at": {"word": "walking", "off": -6}, "do": "walk", "to": "right"},
             {"at": {"word": "pointed"}, "do": "point", "aim": 12}, {"at": {"word": "pointed"}, "face": "right"},
             {"at": {"word": "harbor", "off": 4}, "expression": "happy"}]}
```

An actor belongs to one setting: when the page turns, end it (`until` the new scene's cue) and
start a new `actor` element for the same cast member in the new place.

### `prop`: a thing on the stage

`prop` is one of tree, pine, palm, poplar, bare-tree, cactus, bush, house, tower, castle, boat,
cart, car, lamp, table, chair, bench, bed, door, window, chest, crown, sword, key, letter, book,
phone, bag, cup, candle, fire, rock, flower, sign, fence, well, tent, ladder, flag, bridge,
windmill, lighthouse, cloud; or `file`, a picture in the scene's folder, with `height` in heights
of a person. `place`, `scale`, `flip`, `color` (a paper role for its main paper), `seed`, and
`dx` and `dy` to move it, in heights of a person, `dy` up (a letter on a table: `"dy": 0.45`).
Props stand behind the actors.

```json
{"id": "boat", "kind": "prop", "prop": "boat", "at": {"word": "evening"}, "until": "end", "place": "far-right+0.85", "scale": 0.62}
```

### `caption`: a storybook line

`text` (a sentence or two), `italic` for the last line, `position` `top` (the default) or
`bottom`, which sits on the bottom of the safe area over the actors' legs: keep it for a moment
when no one stands in the middle. One caption at a time; cue each to leave a few frames before
the next arrives.

```json
{"id": "c1", "kind": "caption", "at": {"word": "once", "off": 8}, "until": {"word": "every", "off": -4},
 "text": "Once upon a time, in a village by the sea, there lived a girl named Mara."}
```

### `weather`: paper bits falling

`type` is `rain`, `snow`, `leaves`, `stars`, or `fireflies`; `density` (1.0).

```json
{"id": "stars", "kind": "weather", "type": "stars", "at": {"word": "there", "nth": 1}, "until": "end"}
```

## Pitfalls

- **Too many people.** Two or three characters on stage at once is what reads on a phone; more
  crowd the ground line and cover each other. Bring characters on and off rather than leaving
  everyone standing.
- **People on top of each other.** Two actors on one place overlap. Spread them with
  offsets (`"right+0.4"`), and keep props a little apart from where people stand.
- **Look-alike characters.** Two adults of one build in one outfit color are one character to a
  viewer. Vary age, build, hair, and outfit colors, and keep outfits apart from the setting's
  colors.
- **Actions that miss their words.** Cue each action on the word that names it ("ran" starts the
  run, "pointed" the point), not on the start of the sentence. A walk takes time: start a walk a
  few frames before the words that need the character to have arrived.
- **Nothing moving.** More than 1.5 seconds with nothing arriving, moving, or changing is
  reported by `check`. A camera push, a turn of the head, an expression, or a walk fills it.
- **The camera fighting the action.** Move the camera after a character starts moving, not
  before, and hold it while a caption is read.
- **Actors left behind.** An actor element lives in one setting; end it when the page turns.
- **Captions over the puppets.** Captions sit at the top, above the stage; a long caption grows
  down toward the heads. Keep a caption to a sentence or two.
- **Real people and brands.** Puppets are generic characters. Never make a puppet look like a
  real person or draw a brand's logo on a prop.
- **Cues on the wrong repeat.** A word said twice needs `"nth"` (0 is the first).
- **Hex colors.** Use the roles; a scene with `"#ff0000"` is refused.
