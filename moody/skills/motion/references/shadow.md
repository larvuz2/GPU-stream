<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shadow Play (`shadow`)

The Paper Theater's stage lit from behind. Every character, prop, and piece of scenery is a flat
black-blue silhouette against a sky that glows by the time of day, with its sun or moon low over
the horizon. The farther a layer of scenery, the paler and hazier it is, so a city or a forest
reads in depth without any detail. Each puppet has a thin line of light along the edge that
faces the sun or moon. Windows, lamps, and fires glow in the light's color. A `light` element
changes the mood on a cue: dusk deepening into night, a dawn breaking after the dark. Captions
are pale IM Fell English glowing quietly over the sky.

It shares everything else with `theater`: the same stage and places, the same cast and actions,
the same settings and props, the same kinds and fields. Read [theater](theater.md) for the
stage, the cast, and the kinds; this page says what is different.

## What it is for

Any story, above all one whose feeling matters more than its details:

- a myth, a legend, a ghost story, a story told at night;
- a drama: a parting, a loss, a reunion, a decision;
- a quiet moment, a memory, a poem read aloud;
- a journey across a landscape from dawn to night.

Choose `theater` instead when the story is cheerful or busy, or when what the characters wear
and hold must be seen in color: in shadow, a crown and a hat are only outlines.

## The look

- The sky is the color. Dawn is rose and gold, day a pale blue with a white sun, dusk a deep
  orange to violet with a large low sun, night a deep blue with a pale moon and stars.
- The scenery is silhouettes in five layers; the far hills are almost the sky's haze, the ground
  the actors stand on is darkest.
- Puppets and props are one solid shape each, with the edge facing the light picked out in a
  thin line of its color. `"glow": true` on an actor or a prop adds a soft halo of the light
  around it, for the hero or a magic thing.
- Lit windows, lamps, and fires glow at dusk and at night.
- Captions are pale serif type with a soft dark halo, no paper strip.
- Weather is silhouettes too: dark rain and leaves, pale snow, glinting stars and fireflies.

Colors are roles: `paper` (the night sky), `ink` (the silhouettes), `accent` (dusk light),
`glow`, `sheet`, and `on-sheet` color the shared kinds; the cast and the props take the theater's
paper roles only, and `check` names any other word. The cast's colors show only at the rim of a
silhouette, so give characters different shapes rather than different colors.

## Light: changing the mood

A `light` element blends the sky, its glow, the silhouettes' tone, and the rims to another time
of day over `dur` frames (36), and back at its `until` (use `"until": "end"` to keep it); one
whose `until` comes before it has fully blended turns back from where it got. It changes the
setting that is on; a new `scene` starts in its own `time`, and no earlier light carries into it.

```json
{"id": "nightfall", "kind": "light", "at": {"word": "ran", "off": 10}, "until": "end", "mood": "night", "dur": 40}
```

`mood` is `dawn`, `day`, `dusk`, or `night` (or `morning`, `noon`, `evening`, `sunset`, and the
other words a `scene`'s `time` takes). Cue it on the words that turn the story: "when the
sun went down", "until dawn came". A light is a quieter turn than a page: use it to change the
feeling of one place, and a `scene` to go somewhere else.

## The shape of a story

The same as in the theater, told in light:

1. **The event** (first 3 seconds). The first `scene` at `"start"` with `"transition": "cut"` (the
   default opens on a blank page), usually at `dusk` or `dawn`, where the silhouettes read best,
   with the lead already in it (`"arrive": "none"`) and one large thing happening: a lamp goes out,
   a figure turns and walks away, the light falls. The first caption says it. A quiet story opens on
   its one clear act, not on an empty sky.
2. **Where, and who.** Each other character enters from offstage or stands in place on the word that
   names them. Distinct outlines matter more here than anywhere: a child, an old man with a cane and
   a hat, a dog.
3. **The want.** An expression shows only at the edge of a face, so let the body say it: sitting
   down, kneeling, pointing toward the horizon, turning away.
4. **The turn.** A `light` falling into night, or a new `scene` with a `curtain` or a `fade`.
5. **The resolution.** The characters meet in the last light; stars or fireflies come in; the
   last caption in italics; hold the final picture.

`cutroom motion preview shadow --out sheet.jpg` draws the built-in demo, the same story as the
theater's under a dusk that falls to night.

## What differs from the theater's kinds

- `scene`: the same settings and times; `curtain` and `fade` (a dissolve from the last picture of
  the setting before, in the light it had) suit the look better than `page`.
- `actor` and `prop`: also take `"glow": true`.
- `caption`: the same fields; the type glows over the sky rather than sitting on paper.
- `weather`: the same types; `fireflies` and `stars` read best against the dark.
- `light`: only in this style (above).

## Pitfalls

- **Shapes that merge.** Two silhouettes that overlap are one blob. Keep characters apart with
  place offsets (`"right+0.45"`), keep props clear of people, and never stand someone in front
  of a house or a tree of the same darkness: put them against the sky.
- **Characters told apart only by color.** Colors barely show. Vary the outline: age, build,
  hair style, a hat, a cane, a bag, a sword, an animal.
- **Faces that carry the story.** Eyes and mouths are cut out of the silhouette, small. Make the
  action the body's: wave, point, sit, kneel, jump, fall.
- **Too many people.** Two or three silhouettes at once; more become a crowd of shapes.
- **Midday.** The day sky is pale and the silhouettes look flat against it. Dawn, dusk, and night
  are the moods this style is for; use day for contrast, briefly.
- **Lights fighting the page.** Do not change a `light` and a `scene` on the same cue; let the
  mood settle before the place changes.
- **Actions that miss their words.** Cue each action on the word that names it.
- **Nothing moving.** More than 1.5 seconds with nothing arriving, moving, or changing is reported
  by `check`; a light, a camera push, or a walk fills it.
- **Real people and brands.** Silhouettes are generic characters; never trace a real person's
  profile or a brand's logo.
- **Hex colors.** Use the roles.
