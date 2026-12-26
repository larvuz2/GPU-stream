<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# How a shot is written

The one standard for every shot of every video prompt: a take's beats, a single clip, an
animated short. A video model fills whatever the words leave open, so a shot is written until
it has **nothing left to invent**, with every word spent on something **large enough to see**. The
detail is written once, on the take card, which is the prompt that is sent: a beat is written
for the video model in full, and the card folds it for the person.

**What is measured, and what is judgment.** Measured: a take a person loved ran 1,680 words in
all over 10 shots and 45 seconds, its shots about 660 of those words, with near, middle, and far
said in them and 4 cameras of 10 locked off. A take they found thin was 9 shots with 6 locked
off and not one word of depth; it spent its words on limits and hands. The person asks for
prompts far fuller than either, every shot and the general part alike, and the numbers below are
that standard. In one test, one 45-second clip from each of two prompts, a long prompt showed
105 written details in full against a short one's 55, but only 9 of its 43 later steps in chains
of small actions and 16 of its 82 tiny motions. Everything else here is craft judgment, not a
fact about a model.

## The five parts

Every beat has five written parts, in this order.

### `camera`: where we look from

- Shot size (extreme wide to insert) and lens in millimeters.
- Angle and height: floor, table, knee, eye, above the head, straight down.
- Where the camera stands: over whose shoulder, behind what, through what (a doorway, glass,
  branches).
- The move: kind, direction, start, end, speed, and what it lands on.
- Focus: what is sharp, and any rack from one plane to another.

| Weak | In full |
|---|---|
| "Medium shot, locked off." | "Medium shot, 50mm, table height, from behind the sugar jar; a slow slide left to right that ends with her face clear of the jar, focus racking from the jar to her eyes." |

### `frame`: the picture as a map

- Foreground, middle, background, each with something in it.
- Where each thing is: top left, top center, top right; middle left, center, middle right;
  bottom left, bottom center, bottom right.
- Who is in front of whom, how large, facing which way.
- What is soft and what is sharp; what frames what.

| Weak | In full |
|---|---|
| "Nora in the kitchen with her father." | "Foreground bottom left: the dark, soft edge of her father's shoulder. Center, sharp: Nora, chest up, facing right. Top right, far and soft: the back door with its curtained pane, ajar. Top left: the wall clock, small." |

### `action`: what the people do

- One large action and the reaction it causes; two and the reaction in a shot of 4 to 5 seconds
  ([The action](#the-action)).
- Each told fully: which hand, how the weight shifts, the path across the frame, how the face
  changes, and where it ends.
- In order, with times inside the shot where it helps ("0 to 1.5 s: ..."), counted from the shot's
  own start, so they hold when the shot moves.
- The one who is not speaking reacts.

| Weak | In full |
|---|---|
| "She looks scared and hides the letter." | "0 to 1.5 s her left hand slaps down over the letter and drags it off the table edge into her lap, elbow flying back. Then she hunches over it, shoulders up to her ears, mouth tight, eyes wide on the door." |

### `world`: the light and what moves by itself

- Where the key light comes from, what it falls on, what it leaves dark, and how it moves or
  changes during the shot.
- Two or three things large enough to read on a phone, each with its direction, its speed, and
  what it does to the people or the light ([The living world](#the-living-world)).

| Weak | In full |
|---|---|
| "Cozy kitchen ambience." | "Lamp light from the upper right falls on her hands and leaves the left wall dark. Rain pours down the window in broad sheets; steam rolls off the pot to the left and veils the door; the hanging lamp swings, carrying its light across her face and back." |

### `sound`: what is heard

- The place (rain on glass, a far road).
- Each effect tied to something seen, at its moment.
- A line of dialogue in full: the speaker's tag, their voice in words (the same words for every
  line and take; with a recording the person gave, its tag), how it is said, and the words.
  At about two and a half words a second it must fit the shot. When two lines in a film begin
  alike or echo each other, word them differently, because the model repeats the first.

| Weak | In full |
|---|---|
| "Rain and dialogue." | "Rain ticking on the pane; the paper scraping off the table as her hand drags it; the handle's small click at 2 s. @nora (a young woman, light and breathy; under her breath, too fast): \"It's only a bill.\"" |

## The frame as a map

A viewer reads the whole picture, so write the whole picture: walk the nine cells and put
something, or a named emptiness, where it matters.

| | Left | Center | Right |
|---|---|---|---|
| Top | top left | top center | top right |
| Middle | middle left | center | middle right |
| Bottom | bottom left | bottom center | bottom right |

- **Vertical, 9:16.** Depth stacks from bottom to top: the near thing low and soft, the subject
  in the middle, the place high above the head. A face sits in the upper middle. The bottom
  fifth holds nothing that must be seen, since captions and buttons cover it. Two people are
  staggered near and far, not side by side.
- **Horizontal, 16:9 and 21:9.** Depth runs side to side and back: thirds, lead room ahead of a
  look or a run, two people at opposite sides, something passing through the near edge.
- **Layers that work:** over a shoulder; a frame within the frame (a window, a doorway, a
  mirror, the gap between jars); a reflection that shows what is behind the camera; a
  near thing huge and soft against a far thing small and sharp, which also gives scale.

## The living world

**Two or three large things move by themselves** in every shot: each a mass that reads on a
phone, with a direction, a speed, and what it does to the people or the light. "The curtain
billows in from the left and throws its shadow across his face" is one; "the curtain moves" is
none. Take them from the place:

| Source | What moves |
|---|---|
| Light | a sweep of headlights, a cloud's shadow, a swinging lamp, ripples over a wall |
| Air | steam, smoke, loose pages in a flurry, snow |
| Water | rain down a window, a flood across a floor, surf, a fountain |
| Cloth | a curtain, a coat in the wind, washing on a line, a flag |
| Machines | a fan, a conveyor, a turning washer drum, a passing train |
| People and animals | traffic, a crowd, a waiter crossing, a flock lifting |

Leave out what is not drawn: dust, single hairs, clock hands, a glint on varnish, a count of
flickers. A **locked-off shot is alive inside**: the camera holds still and the world does not.

## The action

- **Up to 3 seconds, one large action and the reaction it causes; 4 to 5 seconds, two and the
  reaction.** Each is told fully (which hand, how the weight shifts, the path across the frame,
  how the face changes, where it ends) rather than as five small ones in a row, whose later steps
  drop out.
- **A small event the story needs is the whole of its own close shot**, or it is not seen.
- A character never "is" anything: say what their body does.
- **Times** fix the order where it matters, counted from the shot's own start: "0 to 1 s", "at 2.4
  s", "on the last half second". The `music` and `lighting` paragraphs count from the start of the take.
- **Cross the frame** with a named start and end: "enters bottom right, passes in front of her,
  exits middle left".

**Before the take, check each shot:**

- **Causes are drawn**: what makes the next thing happen is in the picture and large (the mop and
  the painted sea it drains, both in one frame).
- **Changes are seen**: a prop that changes place is seen going there, and the place's state
  carries over a cut or is seen to change (a flood drains on screen).
- **Sides agree**: "over his right shoulder" never contradicts the side `staging` gives him.
- **One prop of a kind**: a mop in his hand and a mop in the foreground come out as two mops, so
  say where the only one is.

## The camera

- **Vary the size** from shot to shot; two neighbors of the same size and angle read as a
  mistake.
- **At most a third of the shots are locked off**, and each of those is alive inside.
- **Say a move as what it does to the picture**: from where to where, how fast, and what it
  lands on. "Slow push-in from waist up to her eyes, arriving on the last half second."
- **Speeds**: barely perceptible, slow, steady, fast, snapping.
- **Two phases**, said in order: "crane down from above the lamp to table height, then push in".
- **Hand over** to the next shot through a look (she looks left; we cut to the left), a move (a
  hand starts to rise; the next shot finishes it), a shape (a round clock, then a round plate),
  or a sound (the knock is heard before the door is seen).
- Keep one side of the line between two people, and keep their sides of the frame.

## Light

Say where the key comes from (upper left, from below, behind them), its color, what it hits,
what stays dark, and what changes in the shot: a door opening, a screen flashing, a shadow
sliding across a face. Where the film's light and colors are fixed, they arrive by themselves:
write no other palette, grade, or exposure into the prompt. The shot still says where that
light comes from, what it falls on, and how it moves.

## Sound and music

- **Sound is tied to what is seen**: every effect belongs to a thing in the frame or just
  outside it, and lands when it is seen.
- **A piece that is one take** (up to 43 seconds, 45 on Happy Wan) is scored inside the take. The `music`
  paragraph is written by seconds: instruments, mood, tempo, where it builds, where it stops
  dead, the last hit. "0 to 11 s: a lone plucked bass, slow; 11 to 30 s: brushes join and it
  quickens; 30 s: everything stops; 41 s: one low piano note, then silence."
- **A film of several takes has no music in any of them** ("No music"): its one score is laid
  over the whole film in the edit, since music made separately in each take cannot agree across
  the joins.

## The general part

Everything that is true from the first second to the last is said once, ahead of the shots, in
about 1,000 to 1,300 words. It is written **once a film**, on its first take; every other take,
reshoot, and episode names that take in `like`, which brings the same general part, and gives only
its shots. A model that reads "her cardigan" in shot 9 knows which one because the general
part said it.

In the order the prompt holds them:

| Part | Field | What it holds | Words |
|---|---|---|---|
| REFERENCES | each reference's `note` | For a reader who cannot see the picture: who or what it is, then what to take from it and what to ignore | 30 to 60 each |
| LOOK | `look` | The look line word for word first; then line and shading, the textures of skin, cloth, wood, and water, how color behaves, the lens (depth, grain, bloom), and how things move in this medium | 60 to 100 |
| STAGING | `staging` | The place as a map: left wall, right wall, back, ceiling, floor, doors, windows, furniture and the distances between, who is always on which side, the entrances, what lies beyond the windows, and the line the camera stays on one side of | 130 to 200 |
| LIGHTING | `lighting` | Every source by where, how high, how big, how warm, hard or soft; key, fill, rim, and practicals; what each falls on and what stays dark; where shadows fall; what the air does; how it all changes over the take, by seconds or shots | 100 to 160 |
| CAMERA | `camera` | The lens family, the favored height, how the camera moves, and how it cuts | 40 to 80 |
| ACTING | `acting` | For each character the goal, the obstacle, and the tactic, how they walk, hold their hands, and look at people, and one habit; then the rules for everyone | 40 to 70 a character |
| MUSIC | `music` | The score by seconds: instruments, mood, tempo, where it builds, stops, and hits | 80 to 130 |
| CONSTRAINTS | `continuity`, `avoid` | What stays where, what each wears or holds from which shot on, and two sentences of what to avoid | 60 to 100 |

A **reference line** of a character gives the name, the role in the story, age, build, height
beside the others, face, hair, clothes from head to shoe, marks, and what they carry. A place
gives its layout and light; a prop its shape, wear, and mark; a voice its age, pitch, pace, and
manner. **`acting` is always written for the film**: left out, it is only the rules for everyone,
with no one in it. **LIGHTING is where light is designed**: a project's fixed palette and
exposure arrive by themselves, and this paragraph says where the light comes from, what it does,
and how it changes.

One film's general part, four of its parts in full. A character:

```text
@jun - Jun, the night keeper of the glasshouse and the lead, 34, lean, a head shorter than the
director, with a long face, a nicked left eyebrow, and black hair in a loose knot; rust-brown
quilted jacket, linen shirt, dark green trousers, muddy black boots, red-corded keys. Take
face, build, and clothing; ignore the ground and pose.
```

A place:

```text
@glasshouse - The old palm house at night: a long iron-and-glass hall with a high curved roof, a
brick path down the middle, raised beds on both sides, a round stone pool at the far end, a
potting bench by the door, and one gas heater. Take layout, materials, and light; never copy its
framing.
```

LOOK:

```text
Live action, photographed on a 35mm cinema camera: fine organic grain, gentle halation around
lamps, no drawn lines. Skin shows pores, sweat, and flush; wet glass carries beads that join and
run; brick drinks the water dark; iron paint flakes to rust; leaves are waxy and catch hard
highlights. Color stays natural, deep greens against warm amber and cold night blue. Shallow
depth of field on faces, deep focus down the hall. Motion is real weight and real blur, with no
slow motion. The same in every shot.
```

STAGING:

```text
One long hall, about twenty paces by eight. The double iron doors are at the near end; the
potting bench stands just inside them on the left, with seed drawers above it and a black
telephone on the wall. The brick path runs straight from the doors to the stone pool at the far
end, three paces across. Left of the path: raised beds of ferns to waist height and the gas
heater halfway down. Right of the path: tall palms in wooden tubs, a spiral iron stair to a
narrow gallery that circles the hall under the roof, and the watering cart. The glass walls look
onto a dark garden on the left and a lit street lamp beyond the railings on the right. The
curved roof is highest over the pool. Jun is always frame left and the director frame right. The
only way in is the doors. The camera stays on the left side of the path, never crossing it.
```

LIGHTING:

```text
The key is a single work lamp clamped to the seed drawers, at head height, small, warm as a
candle, and hard: it lights faces from the near left and throws long leaf shadows up the right
wall. The fill is cold blue night through the whole glass roof, soft and weak, so the far pool
reads as a pale disc. A rim comes from the street lamp beyond the right wall, sodium orange,
edging hair and palm trunks. The gas heater gives a low red glow on boots and brick. Corners
under the gallery stay black. Steam from the heater and breath show in the lamp's cone. Hail at
8 s streaks the blue fill; at 21 s the work lamp dies, leaving blue and orange; at 33 s a
flashlight from the gallery sweeps down, hard and white; from 42 s first gray dawn lifts the roof.
```

The story comes first (the `storytelling` skill): a question opened in the first 2 seconds and
held, new information every shot, and a last shot that lands.

## The numbers

| Length | Shots | Whole prompt, characters | Sent back once under |
|---|---|---|---|
| 10 s | 2 to 4 | 5,000 to 7,500 | about 4,500 |
| 15 s | 4 to 6 | 8,000 to 11,000 | about 5,500 |
| 30 s | 7 to 10 | 13,000 to 17,000 | about 8,800 |
| 45 s | 10 to 15, 2 to 6 s each | 18,000 to 22,000 | about 12,000 |

- **A shot**: 140 to 220 words over `camera`, `frame`, `action`, and `world` (an insert of 2
  seconds or less, 80 or more), and 15 to 30 words of `sound`. A fuller shot holds more things to
  see, never the same thing twice.
- **The general part**: 1,000 to 1,300 words, 400 to 600 for 10 seconds or less. With one or two characters, write the staging, the
  lighting, and the acting toward the top of their sizes.
- **The most a prompt holds** is 25,000 characters; leave room below it.
- **A model that takes a short prompt** (an older Kling, Hailuo, or Vidu they chose: 2,000 to
  5,000 characters) gets the shots first, then the look and who each reference is.
- **A one-shot take** keeps one beat, its action and camera described in phases with times.
- **A shorter piece** keeps the same words a shot and has fewer shots.

## What not to spend words on

Words go to what is seen: the body, the face, the path, the composition, and the light. Leave
out: the later steps of a chain of small actions; tiny motion (dust, single hairs, clock hands, a
glint, "twice fast and once slow", three things stirring at once in the back); limits said again
in each shot; how many fingers a hand has; lists of things that must not appear (two sentences in
`avoid` at most); costume detail a character sheet already shows, beyond the one mark that names
them; feelings with no body in them; praise words ("stunning", "cinematic", "epic"). An endpoint
that reads one paragraph gets the same content as one paragraph. A clip made from its first frame
is not told what the still already shows: its words go to the motion.

## Four shots written in full

Each is one beat as the take card takes it. Every tag in a beat is one of the take's
references.

**A thriller's establishing shot** (vertical):

```json
{
  "start": 0,
  "end": 4,
  "camera": "Extreme wide, 24mm, from the landing above a laundromat's back stairs, looking down; a slow crane to counter height toward the lit machine. Deep focus.",
  "frame": "Top: a strip window, the wet street beyond. Center: @iris, small, back to us, on a cracked orange chair, a laundry basket at her feet. Left: a wall of dark drum doors like portholes. Right: the one turning machine, lit from inside. Foreground bottom right, soft and huge: the stair rail.",
  "action": "0 to 2 s only her heel taps, the whole knee bouncing. At 2 s the machine stops dead; her heel stops a beat later, mid-tap, and hangs. 3 s she turns her whole head up to the window, where a tall figure with no umbrella passes right to left, stops, and stands with its back to the glass. She pulls the basket hard against her ankle.",
  "world": "A cold tube upper left lights the floor and leaves the corners black; the drum's warm glow slides off her cheek and the chair as it stops, so that she turns blue. Rain pours down the window in broad crooked sheets; the headlights of a passing car sweep the wall of drum doors from left to right.",
  "sound": "Rain on the window, the tube's buzz, the drum's wet thumps slowing to a last thud at 2 s; her heel on tile, stopping; one drip in the bucket."
}
```

**A romance, over the shoulder** (vertical):

```json
{
  "start": 12,
  "end": 17,
  "camera": "Over @teo's right shoulder onto @lena, medium close-up, 65mm, eye level, at a ferry's rail; a slow drift right to left that ends on her eyes.",
  "frame": "Foreground left, soft: the back of his shoulder, brown collar flicking. Center right, sharp: Lena, facing left, black hair across her mouth. Top right: harbor lights, small and blurred. Bottom: the wet rail, his hand a finger's width from hers. Middle left, far: a deckhand coiling rope.",
  "action": "0 to 2 s her eyes drop to their hands on the rail, then she draws the wet hair off her mouth with the whole of her left hand and looks out at the water, chin raised. At 3 s she slides her right hand along the rail until it covers his; his shoulder rises with one breath and stays up, and his head turns toward her. 4 s she speaks without looking at him, the corner of her mouth fighting a smile.",
  "world": "A low warm deck lamp, upper left, lights her cheek and his ear; the sea behind darkens from blue to slate. Her long scarf streams out to the right, lifting across the harbor lights; the wake slides past right to left in broad white seams.",
  "sound": "Engine thrum through the deck, water along the hull, the scarf snapping. @lena (a young woman, low and soft; quiet, almost lost in the wind): \"You could miss your stop.\""
}
```

**An action comedy's chase** (horizontal):

```json
{
  "start": 18,
  "end": 23,
  "camera": "Full shot, 24mm, knee height, tracking fast right to left with @pim through a street market; on the last second it overtakes him, swings round, and faces him.",
  "frame": "Center: Pim sprinting left, a three-tier cake box in both arms, chin over the top. Top: striped awnings and paper pennants rushing past. Foreground bottom, streaking: orange crates and a sack of onions. Background right: @aunt-vera on a delivery tricycle, standing on the pedals, gaining. Far left: two men carry a pane of glass into the path, their legs seen through it.",
  "action": "0 to 2 s Pim throws his weight back, drops to his knees, and slides under the pane of glass on his shins, both arms stretched high to keep the box level, eyes on the lid. 2.5 s he springs up, running again, chin clamping the top tier. 3 s Vera swerves through the orange crates, leaning hard, and fruit bounces across the street behind him; he glances back and grins.",
  "world": "Hard late sun from the left stripes everything through the awnings, his face flashing bright and dark. The striped awnings billow above; grill smoke rolls left to right, against the chase; a flock of pigeons bursts up in front of him and clears to the top of the frame.",
  "sound": "Slapping soles, the tricycle bell, oranges thumping, the men shouting. @pim (a young man, high and quick; breathless, cheerful): \"Coming through! It's three tiers!\""
}
```

**A mystery's insert** (vertical):

```json
{
  "start": 24,
  "end": 26,
  "camera": "Insert, 100mm macro, straight down on a hotel desk; a very slow push to the key hooks, racking from fingertip to paper tag.",
  "frame": "Center: the brass hook, its tag still swinging on a loop of green thread. Bottom left, soft: @marek's knuckles on an open ledger. Top left: three empty hooks furred with dust.",
  "action": "0 to 1 s his hand comes in from bottom left and catches the swinging tag between finger and thumb. 1.2 s he flips it over: the back is clean.",
  "world": "Green lamplight from the right cuts across the hooks and leaves the drawer below black; the swaying lamp slides it off the tag and back.",
  "sound": "The tag's dry tick on brass, the ledger creaking under his wrist, a lift cable humming far above."
}
```
