<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Map Story (`map`)

Real geography engraved on one big sheet of old paper, and a camera that flies over it, from a
whole ocean down to a single harbor. The story is drawn on the map in one red: regions are
painted in, routes draw themselves with a ship riding the tip, pins stick into places, and X
marks land with the place and the year. The map is true: coasts, borders, rivers, and names come
from Natural Earth, and every place on it is where it really is.

## What it is for

A story whose point is where something happened, or how it moved:

- a voyage, a migration, an expedition ("the Mayflower crosses the Atlantic");
- a war or a campaign, front by front;
- a trade route, or how something spread (a plant, an idea, a disease);
- how a country formed, grew, or split;
- where a single event happened, and what it touched.

It is not for numbers (that is `chart`), for how something works (`sketch`), or for a story
about people with no places in it (`theater`). One place with nothing moving is better as a
`board` or a `theater` scene with the place named.

## The look

- Warm paper (`paper`) with a lighter sheet (`sheet`) for tags and cards, everything engraved
  in one dark ink (`ink`): land hatched in fine diagonal lines, water lined along every coast
  and rippled in the open sea, crisp coastlines, dashed borders, thin rivers, a dotted grid of
  latitude and longitude, and a compass rose.
- Names in an old engraver's serif (IM Fell English). Countries are spaced capitals, seas and
  oceans spaced italics laid in the widest open water, towns small with a ring. A name fades in
  only once the camera is close enough for it to fit, so the map always reads clean.
- One accent, red (`accent`), for the story only: the painted region, the route, the pins, the
  X marks. Everything the story adds is red; everything that was already there is ink.
- Pins, marks, routes, and their tags keep one size on screen at any zoom, so they read on a
  phone both over a whole ocean and over one bay. A painted region grows with the land.
- The same safe margins as every style: the story's names stay out of a vertical frame's top
  tenth and bottom fifth, and a name that would run off a side or sit on another moves to the
  other side of its place.

Colors are roles, never hex: `ink`, `accent`, `paper`, `sheet`, `on-sheet`, `muted`.

## The shape of a video

The camera tells the story: close, then wide, then close, then wide again.

1. **Hook, close on the event** (first 3 seconds): the camera already close on the place, and
   something happens to it on the first words: a `region` floods with red, an X `mark` stamps down,
   or a number slaps on in `letters`. A `card` says the claim, never a title ("Half were dead / by
   spring"), with the year as its `tag`. How it came to that is the question the rest answers.
2. **Pull out wide**: a `pin` on where it began, and the camera flies back to `"wide"`, the whole
   region, so the viewer sees how far it is. This is where the scale lands.
3. **Causes as routes**: each move is a `route` drawn on as the voice says it, with a dated
   `tag` ("Sept 1620") so the time is on the map, not only in the voice. A `ship` (or no prop)
   rides the tip.
4. **Zoom into the event**: the camera flies close where it happened (zoom 30 on a region an
   ocean wide shows a bay and its towns), and a `pin` names the exact place.
5. **A light moment**: a human detail, small and warm, as a handwritten `note` ("Oceanus!") or
   a few `letters`. One per video.
6. **Consequences as marks**: what it changed, as `region` paint over the land it touched and an
   X `mark` with "PLACE YEAR" for what was founded, taken, or lost.
7. **Wide payoff**: the camera pulls back to `"wide"` one last time, with every route, region,
   and mark still on the map: the whole story in one picture, held to the end.

Change the zoom on every beat, and land something on every sentence; a map with nothing moving
for more than 1.5 seconds is reported by `check`.

## Start from the skeleton

```text
cutroom motion new map --name NAME
```

writes a scene with a country as its region (Italy), the camera on it, a title card, and a pin to
copy. Change the region to the story's and the card's lines to the hook's claim, then write the
camera and the pieces from the plan. `cutroom motion preview map --out previews/motion-map.jpg`
draws the style's own demo, the Mayflower's crossing in 1620, as a sheet of stills.

## The world

A scene's `"world"` says which part of the Earth the sheet shows and what to engrave on it:

```json
{
  "world": {
    "region": [-74.0, 37.0, -1.5, 55.0],
    "places": ["London", "Boston", {"name": "Plymouth", "at": [-70.67, 41.96], "side": "left"}],
    "labels": ["Cape Cod", "Bay of Biscay"],
    "borders": "countries",
    "views": {"harbor": {"at": "Lisbon", "zoom": 6}}
  }
}
```

- `region`: the part of the world the frame shows at zoom 1, as a box `[west, south, east,
  north]` in degrees or as the name of a country, state, region, sea, or lake ("France",
  "Massachusetts", "Brittany").
  Leave it out and the map is the box round every place the scene uses. Pick it so the whole
  story fits with a little sea round it: the wide shots are this view.
- `places`: towns to engrave with a ring and a name, by name or `{"name", "at", "side"}`.
- `labels`: more names to engrave: a cape, an island, a sea, a lake, a region. A label reads as
  written, before any comma. For a name Natural Earth lacks, or an old one, give
  `{"text": "New Amsterdam", "at": [-74.01, 40.70], "kind": "place"}`; `kind` is how it is
  lettered: `place`, `point` (a cape or island), `region`, `state`, `country`, `sea`, `ocean`.
- `borders`: `countries` (the default), or `states` for a story inside one country.
- `views`: named camera views the camera list can use by name.
- `names` (`true`) engraves the countries and seas on their own; `compass` (`true`) draws the
  rose.

The sheet reaches past every shot the camera list asks for, so the camera never sees its edge.

### Places

A place is any of:

- a name Natural Earth knows: a city ("Lisbon"), a country ("Portugal", "UK"), a state or
  province ("Massachusetts", "Bavaria"), a region of them ("Brittany", "Wales"), a sea ("North
  Sea", "Atlantic Ocean"), a lake ("Lake Victoria"), or a cape or island ("Cape Cod", "Cape
  Horn"). Case and accents do not matter;
- an element's id (a pin's `place`, a route's last stop);
- `[lon, lat]` in degrees, for anywhere else: a point at sea, an anchorage, a battlefield.
  West and south are negative: Cape Cod is about `[-70.2, 42.0]`.

Many names mean more than one place, and the map takes the one a story most likely means: a
country first, then a sea or lake, a cape or island, a city, a state or region, and last a
county, district, or town. "Armenia" is the country, not a town in Colombia; "Red Sea" the sea,
not a province of Sudan; "Cadiz" the Spanish port. Among places of one kind, the bigger wins.
To mean another, qualify it with its country or state, "Name, Country" or "Name, State"
("Plymouth, United Kingdom", "Portland, Maine"), or give its code ("GEO" for the country, "US-GA"
for the state). `check` names every name that may mean another place too, what it took, and
how to write each one:

```text
world.labels[1]: "Georgia" may mean more than one place and is taken as the country; write "GEO"
to keep it or "Georgia, United States of America" for the state in United States of America
```

Write one of the names it gives, or `[lon, lat]`, until `check` is quiet. A town is always
reported, since a story may mean one of its name that Natural Earth does not list: write it
with its country to keep it.

### The camera

Camera keys take `"wide"` (the region at zoom 1), a named view, `{"at": place, "zoom": z}`,
or `{"area": "Massachusetts", "zoom": 0.95}` (fits that area in the safe area; `zoom` under 1
leaves room round it). Zoom 1 is the whole region; zoom 10 is ten times closer. The frame shows
about the region's width divided by the zoom: on a region 70 degrees wide, zoom 7 shows about
10 degrees (a country the size of France), zoom 30 about 2.5 degrees (a bay and its towns, as
Cape Cod Bay). `{"area": ...}` works the zoom out for you. Use `"arc": 0.25` on a long flight
between two close shots, so the camera lifts and comes down again.

```json
{
  "camera": [
    {"at": "start", "view": {"at": "Plymouth, United Kingdom", "zoom": 16}},
    {"at": {"word": "september"}, "view": {"at": "Plymouth, United Kingdom", "zoom": 22}, "dur": 96},
    {"at": {"word": "crossing", "off": -8}, "view": "wide", "dur": 44, "ease": "smoother"},
    {"at": {"word": "november", "off": -6}, "view": {"at": [-70.15, 42.06], "zoom": 30}, "dur": 50, "arc": 0.25},
    {"at": {"word": "bay"}, "view": "wide", "dur": 54, "ease": "smoother"}
  ]
}
```

## The kinds

Every piece has an `id`, a `kind`, an `at`, and an `until`. `cutroom motion kinds map` prints
every field.

### `region`: a country, state, or sea painted in

The red is laid over the engraving in a ragged sweep from one side, the land's hatching still
showing through, with a cross-hatch over it and the edge inked. Use it for what a story claims,
loses, or changes: a colony, a front, a country that joined.

```json
{"id": "ma", "kind": "region", "at": {"word": "massachusetts", "off": -2}, "until": "end",
 "area": "Massachusetts", "from": "west", "dur": 22}
```

Fields: `area` (a name, or a box), `from` (the side the sweep starts on: `west`, `northeast`,
...), `dur` (frames, 20), `opacity` (0.6), `hatch` (0.45; 0 for none), `edge` (px, 2), `color`.

### `route`: a journey drawn on

A line drawn through places along the Earth's curve (great circles), at one weight on screen,
finishing on its `end` cue. A ship (`"prop": "ship"`) rides the tip, turned to its course and
rocking; without a prop the tip is an arrowhead. A `tag` is slapped beside the route once the
line reaches it: use it for the date, and `{km}` or `{mi}` for the distance.

```json
{"id": "voyage", "kind": "route", "at": {"word": "crossing", "off": 4}, "end": {"word": "november", "off": 18},
 "until": "end", "path": ["Plymouth, United Kingdom", [-4.6, 49.95], [-6.6, 49.35], [-69.6, 42.2], [-70.17, 42.04]],
 "prop": "ship", "size": 150, "dashed": true, "ease": "linear", "tag": "Sept 1620", "tag_at": 0.42}
```

Fields: `path`, `end` (or `dur`), `ease` (`linear` for a voyage, `smooth` otherwise), `dashed`,
`weight` (px, 6), `prop` and `size`, `arrow`, `great` (`false` for straight lines on the
sheet), `bend` (bows a two-place route), `tag`, `tag_at` (0.5), `tag_side`, `tag_size` (px, 30).

### `pin`: a place stuck with a pin

A red teardrop pin, its tip on the place, its name beside the head in the map's serif. The name
goes right of the pin, else left, above, or below, wherever it is inside the frame and clear of
other pins, marks, and names.

```json
{"id": "home", "kind": "pin", "at": {"word": "plymouth"}, "until": "end", "place": "Plymouth, United Kingdom", "text": "Plymouth"}
```

Fields: `place`, `text`, `side` (to force one), `size` (72), `text_size` (46), `color`, `dx`
and `dy` (screen px).

### `mark`: an X with the place and the year

An X drawn in two red strokes, then a small typed tag, "PLACE YEAR", slapped beside it. Use it
for an outcome: a town founded, a battle, a wreck.

```json
{"id": "colony", "kind": "mark", "at": {"word": "settled"}, "until": "end", "place": [-70.67, 41.96], "text": "Plymouth 1620"}
```

Fields: `place`, `text`, `size` (54), `weight` (10), `dur` (10), `side`, `color`, `dx`, `dy`,
`tag_size` (px, 32).

### Shared kinds on the map

- `card`: the hook's claim in two short lines, with the year as its `tag`. Give it `"screen": [0.5,
  0.3]` to keep it inside the margins in both orientations.
- `letters`: a number in cut-out letters ("102", "66 DAYS"), on the frame, not the map.
- `note`: a handwritten aside in red for the light moment.

```json
[
  {"id": "title", "kind": "card", "at": "start", "until": {"word": "plymouth"}, "screen": [0.5, 0.3], "tag": "1620", "lines": ["Half were dead", "by spring"]},
  {"id": "days", "kind": "letters", "at": {"word": "66"}, "until": {"word": "born", "off": -2}, "screen": [0.5, 0.52], "text": "66 DAYS", "size": 120, "accent": [0, 1]},
  {"id": "baby", "kind": "note", "at": {"word": "oceanus", "off": -2}, "until": {"word": "november", "off": -6}, "screen": [0.5, 0.52], "text": "Oceanus!", "size": 104}
]
```

## Pitfalls

- **Every date, number, and place must be real and true.** The map is real geography, so a
  wrong date or a misplaced town reads as a fact. Check every one with `research` before it is
  voiced or drawn: the year on each tag and mark, every number in `letters`, and where each
  place really is. Never make up a place, a route, or a date to fill a beat.
- **Coastlines are generalized.** The map is Natural Earth at 1:10 million: a coast is right to
  a kilometer or so, but small harbors, piers, sandbars, and islands under a few kilometers are
  simplified or missing, and a state's outline is coarser than its coast. Past zoom 40 on an
  ocean-wide region the shapes look rough; keep close shots for bays and towns, not streets.
- **A route crosses land.** Great circles take the shortest way, which can cut over a cape or
  an island. Add waypoints at sea as `[lon, lat]`: round a headland, out of a harbor, into a
  bay. Check each waypoint is in the water on a close still.
- **Pin offsets are screen pixels.** `dx` and `dy` move a pin on the screen, not on the ground,
  so at a close zoom a few pixels are a few hundred meters and the same offset is a different
  distance at every zoom. To put a pin somewhere else, give its place as `[lon, lat]` instead.
- **A name the map does not know, or knows as somewhere else.** A misspelled or unknown place
  is reported by name, and one that may mean another place by what it took (see Places). The
  map lists cities and large towns only: Plymouth in Massachusetts is too small, and "Plymouth"
  alone is the English city, so give a small town as `[lon, lat]`. Old names are a trap: "New
  Amsterdam" is a town in Guyana today, not New York. Use today's place, or `[lon, lat]`, and
  put the old name in the pin's `text`.
- **A close shot that is too wide.** On a region an ocean wide, zoom 7 still shows a whole
  country; a bay needs zoom 30. Look at a still of every close shot.
- **Places too close for their names.** Pins and marks a few kilometers apart sit on each other
  in the wide shots: their names make room for each other and fade where there is none, but
  two pins still overlap. Keep only the pin the wide shot needs (`until` the wide shot's cue,
  with `"leave": "fade"`) and the mark for the outcome.
- **Numbers and notes over the map's names.** `letters` and `note` sit on the frame, not the
  map, so they can cover an ocean's name or the route. Put them where the wide shot is empty
  (`"screen": [0.5, 0.52]` clears the route and the ocean's name on an Atlantic crossing), and
  look at the stills.
- **Hex colors.** Use the roles; the story is `accent`, everything else is already ink.
