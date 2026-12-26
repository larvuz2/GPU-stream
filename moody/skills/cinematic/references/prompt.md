<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The take's prompt

Every take is generated from a prompt of the same structure, in the same order, so nothing is
forgotten across a long project and a retake changes one known thing. It is long and exact on
purpose: a model given a vague minute invents one. How each shot is written is
[shot-writing.md](shot-writing.md), the one standard; this file is the structure around the
shots.

## How the call carries it

```text
generate_video(model="cinematic", prompt="<the prompt below>",
  references=["@mara", "@jonas", "@locket", "@kitchen-night"],
  duration_seconds=43, aspect_ratio="9:16",
  save_to={"section": "Takes", "name": "P1 C02", "tag": "@p1-c02"})
```

`model="cinematic"` is the film route: the person's own video model makes the take, Kling 4.5
draft unless they chose another (3 to 43 seconds, up to 9 pictures, always with sound, 480p).

Write each reference's tag in the prompt where it is named, and list `references` in the order
the tags first appear. The control plane sends each tag's newest image, video, or sound and
writes it into the prompt in the form the model reads; you write tags, never positions. A
character is named by their own tag (`@mara`), and their character sheet is what is sent for it
(casting.md); a character with no sheet is refused until one is made. Every take names its
place. A storyboard panel is never a reference: what each panel shows is written into its shot
in SHOTS (storyboard.md, "From the grid to the take's beats"). A take that continues an action
from the one before also takes that take's last lit frame (`@p1-c01-end`, taken with
`video_frame`), and an episode's first take the last frame of the episode before (`@p1-end`);
no other frame is sent. `@style` is not among a take's references: the sheets and the place
pictures, all made in the style, carry it, and LOOK names it. Count the pictures: at most 9,
the ones that matter most first. Voices are described in words beside their lines in SOUND, since Kling 4.5
takes no recorded voice; a recording or a reference clip the person gave is a reference like any
other and sends the take to Happy Wan by itself (clips and sounds 2 to 45 seconds each, 45 in
all of each). `duration_seconds` is the take's length, which the SHOTS add up to: always give
it. Leave `audio` out (on): the take's own sound carries the dialogue and the room. Before the call, the person reads and approves the take on a
`show_take` card (the skill's "Time"): its references with what to take from each (the `note`
of a reference, this template's REFERENCES line), one beat a shot of SHOTS with its seconds and
its five parts (`camera`, `frame`, `action`, `world`, `sound`), and the standing paragraphs
`look`, `staging`, `lighting`, `camera`, `acting`, `music`, `continuity`, and `avoid`. The card is the prompt
that is sent: it assembles this template from those fields (`takes.TimedFamily`) and folds the
detail for the person, so each beat is written for the video model in full. The call is
`generate_video` with the approved `take`, never the prompt written again. Leave `resolution`
out: the take is a 480p draft, and `finish_draft` makes it in 1080p as soon as the person likes it.

## The template

```text
[TITLE - ##s - # SHOTS]

REFERENCES
@[character] - [Name]. [Role in the story, age, build, height beside the others, face, hair, clothes head to shoe, marks, what
they carry.] Take face, build, and clothing; ignore the plain ground and the layout of the views.
@[prop] - [Prop]. [What it is, size, material, wear, its mark.] Take shape and material; ignore the background.
@[location] - [Place, light]. [Its layout and light in a sentence or two.] Take layout, materials, and light; never copy its framing.
@[piece]-[take-before]-end - Only where an action runs on from the take before: its last frame. Continue from it: the same positions, light, and costume.
@[piece]-end - Only in an episode's first take: the last frame of the episode before. Begin from it: the same positions, light, and costume.
@[character]-voice - Only with a recording the person gave: [Name]'s voice. Voice, pitch, and manner only; ignore its words.

LOOK
[The look line from cast.md, word for word.] The same style in every shot, as the character sheets and the place
pictures show it.

STAGING
[The whole place as a map: what stands where, doors and windows, the direction of the key light. Who is always
frame left and who frame right, and the side of the line the camera stays on.]

LIGHTING
[Every source: where, how high, how big, how warm, hard or soft. What each lights and what stays dark, where the
shadows fall, what the air does, and how it all changes over the take, by seconds or shots.]

CAMERA
[Lens family, favored height, how it moves, and how it cuts.]

ACTING
[Name]: [the goal, in a verb aimed at the other person; the obstacle; the tactic, a thing the body does; how they walk,
hold their hands, and look at people; one habit].
[Rules for everyone.]

SHOTS
1. [0-3s] [camera] [frame] [action] [world]
2. [3-8s] ...

SOUND
[0-3s] [what is heard in shot 1, each effect tied to what is seen; a line in full after @[name] (their voice in words; how it is said)]
[3-8s] ...

MUSIC
[A take that is the whole piece: the score by seconds. Left out of a film of several takes.]

CONSTRAINTS
[continuity: the same people, costumes, props, and place; who stays on which side.] [avoid: two sentences at most;
"No music" only where the music paragraph is empty.]
```

### The rules of each part

- **Title.** The title, the piece and take (`P1 C02`) where the film has several, and a name for
  the beat.
- **REFERENCES.** One line per reference, its tag, then its reference line from
  `cast.md`, word for word: who or what it is, then what to take and what to ignore. Only what is in this take: its characters, its places, its props
  (a prop that matters is a library entry with role `prop`), a recording the person gave where
  there is one, and the frame it continues from where it has one.
- **LOOK.** The look line, word for word, as in every picture of the film: the medium first,
  then the palette, the light, the lens, and the texture.
- **STAGING.** A map that holds for the whole take, the same as in the takes before with the same
  pair (`cast.md`, "Side"). A cinematic or long take always has it.
- **ACTING.** Never an emotion. "She is sad" gives the model a face to pull; "she keeps her
  eyes on the locket and does not answer" gives it something to play. A character with limits (a
  child, an animal, a mask, a creature) gets the clearest tactic of all.
- **SHOTS.** Numbered, each with its seconds from the start of the take, ending exactly at the
  take's length. Each is its five parts in order, written as [shot-writing.md](shot-writing.md)
  says: the size, lens, angle, and move in the words of [Film grammar](#film-grammar); the frame
  as a map of planes and places; one large action and its reaction, two in a shot of 4 to 5
  seconds; two or three large things moving by themselves.
- **SOUND.** By shot. A line of dialogue is written here, in full, after its speaker's tag, with
  their voice in words (the same words for every line and take, from `cast.md`; with a recording
  the person gave, its tag) and how it is said; one or two short sentences, fitting the shot at
  about two and a half words a second.
- **MUSIC.** A take that is the whole piece, up to 43 seconds (45 on Happy Wan), is scored here, second by second,
  and keeps its own score. A film of several takes leaves it empty, and `avoid` says "No music":
  one score is laid over the whole film in the edit (movie.md).
- **CONSTRAINTS.** The sides of frame, hard cuts, no text. Limits on anatomy and lists of things
  that must not appear are not repeated in the shots.

## Film grammar

The vocabulary SHOTS is written in. Pick from it for every shot (a size, an angle, a lens, a
move, and how the frame is composed) and write the phrasing as given, so the model reads the
words it knows. The person never sees these words: they see the grid, and you say in plain
words what each choice does ("we stay close on her when she finally turns").

### Shot sizes

| Size | When | Phrasing |
|---|---|---|
| Establishing, extreme wide | Where we are, before or right after the hook | "Establishing extreme wide shot, 24mm: the whole kitchen, the two of them small in it" |
| Wide | A place and everyone in it; geography | "Wide shot, 24mm, full room in frame" |
| Full | A whole body in action | "Full shot, head to feet, 35mm" |
| Cowboy | A stance, a hand near a hip or a pocket | "Cowboy shot, mid-thigh up, 35mm" |
| Medium | Talk with gesture | "Medium shot, waist up, 50mm" |
| Medium close-up | Most dialogue | "Medium close-up, chest up, 50mm" |
| Close-up | A face that decides | "Close-up, face fills the frame, 85mm" |
| Extreme close-up | Eyes, a mouth, the instant of truth | "Extreme close-up on her eyes, 100mm" |
| Insert, detail | An object or a hand that tells the story | "Insert, macro, 100mm: her thumb on the clasp" |

### Conversation coverage

| Shot | When | Phrasing |
|---|---|---|
| Master two-shot | Sets who is where; holds the scene together | "Two-shot master, 35mm, profile, Mara frame left, Jonas frame right" |
| Over-the-shoulder on A | A listens, B speaks, or the reverse | "Over-the-shoulder shot over Mara's right shoulder, soft in frame-left foreground, on Jonas frame right, medium close-up, 50mm" |
| Over-the-shoulder on B | The matching reverse: same size, same lens, mirrored | "Reverse over-the-shoulder over Jonas's left shoulder, soft in frame-right foreground, on Mara frame left, medium close-up, 50mm" |
| Clean single | A alone, cut off from the other | "Clean single on Mara, close-up, 85mm, no one else in frame" |
| Dirty single | A, with a sliver of B to keep them together | "Dirty single on Jonas, a blur of Mara's shoulder at frame left" |
| Reaction shot | The listener's face as the line lands | "Reaction close-up on Jonas, 85mm, locked off; he says nothing" |

Eyelines match: A looks frame right, B looks frame left, both a little off the lens. The line
between them (the 180 rule) is never crossed inside a take, and the sides of frame stay fixed
from take to take. Cut on a look ("she looks toward the door; cut to the door") or on a move
(a hand begins to rise; the next shot finishes it): the cut hides itself.

### Angles and placement

| Angle | When | Phrasing |
|---|---|---|
| Eye level | Neutral, most shots | "eye level" |
| Low angle | Power, threat, resolve | "low angle, looking up at her" |
| High angle | Smallness, being watched | "high angle, looking down on him" |
| Overhead, top shot | Pattern, a body on a floor, a table | "overhead top shot, straight down" |
| Dutch tilt | Unease; once a piece at most | "Dutch angle, frame tilted 15 degrees" |
| Point of view | Through a character's eyes | "point-of-view shot from Mara: the door handle turning" |
| Profile | Two faces in opposition, a silhouette | "in profile, facing frame right" |

### Camera moves

One move a shot, or one in two phases said in order ("crane down from above the lamp, then push
in"), named right after the size and lens, with where it starts, where it ends, and how fast.

| Move | When | Phrasing |
|---|---|---|
| Locked off | Tension, a line that must land | "Locked off, no camera movement" |
| Push-in | A realization, the turn | "Slow push-in toward her face" |
| Pull-out | A reveal, someone left alone | "Slow pull-out, the room growing around him" |
| Dolly track, lateral | Moving beside someone | "Dolly track right, keeping pace beside her" |
| Dolly track, following | Behind someone into the unknown | "Following track behind him down the corridor" |
| Dolly track, leading | Ahead of someone, their face toward us | "Leading track, backing away ahead of her as she walks" |
| Walk-and-talk | Two talking on the move | "Leading Steadicam, both walking toward camera, two-shot, 35mm" |
| Pan | Following across the frame | "Slow pan left following her to the window" |
| Whip pan | A sudden turn of attention | "Fast whip pan right to the door" |
| Tilt | Up or down a body or a building | "Tilt up from his boots to his face" |
| Crane, jib | Opening or closing on the place | "Crane down from high above to eye level" |
| Handheld | Urgency, a fight, a chase | "Handheld, close, breathing with her" |
| Steadicam follow | Smooth pursuit through spaces | "Steadicam follow behind her through the doorway" |
| Orbit, arc | A turning point around one person | "Slow arc around him, from profile to three-quarter" |
| Rack focus | Moving attention near to far | "Rack focus from the locket in the foreground to her face" |
| Slow zoom | A quiet pressure | "Slow zoom in, barely perceptible" |
| Reveal from behind foreground | Uncovering what waits | "The camera slides out from behind a doorframe to reveal him" |
| Two phases | Arrive, then decide | "Crane down to table height, then a slow push-in to her eyes" |

### Move speeds

| Speed | Phrasing |
|---|---|
| Barely moving | "a barely perceptible push, arriving only by the last second" |
| Slow | "slow, ending two seconds before the cut" |
| Steady | "steady, at walking pace with her" |
| Fast | "fast, overtaking him" |
| Snapping | "a snap push as the hand lands, then dead still" |

### Blocking patterns

| Pattern | Phrasing |
|---|---|
| Crossing behind | "a waiter crosses behind her from left to right, a beat before she speaks" |
| Entering from the foreground | "his shoulder slides in from bottom left, huge and soft, and stops" |
| Exiting past the lens | "she walks toward camera and out past its right edge" |
| Reflection | "in the dark window behind her, the reflection of the door opening" |
| Staggered depth | "she is near at frame left; he is far at frame right, small" |
| Blocking the view | "he steps between the lens and the lamp, and her face goes dark" |

### Lenses and depth

| Lens | What it does | Phrasing |
|---|---|---|
| 24mm | Wide space, faces stretch near the lens | "24mm, deep focus" |
| 35mm | Natural space for masters and two-shots | "35mm" |
| 50mm | The eye's own view, honest | "50mm" |
| 85mm | Flattering faces, soft background | "85mm, shallow depth of field, background soft" |
| 135mm | Compressed space, watched from afar | "135mm telephoto, background compressed" |
| Anamorphic | Wide scope look, oval bokeh, horizontal flares | "anamorphic lens, horizontal flare from the lamp" |

Shallow focus isolates a face; deep focus keeps the room in play. Foreground framing (a
doorframe, a shoulder, a window bar) puts the viewer in the room: "framed through the doorway,
the frame dark and soft in the foreground".

### Composition

| Rule | Phrasing |
|---|---|
| Rule of thirds | "her eyes on the upper third line, frame left" |
| Lead room, headroom | "looking frame right with space in front of her; little headroom" |
| Leading lines | "the rails lead from the corner of frame to her" |
| Frame within a frame | "seen through the window frame" |
| Three layers of depth | "foreground: the kettle; middle: Mara; background: the door" |
| Nine cells | "top left the clock, center her face, bottom right his hand" (shot-writing.md, "The frame as a map") |
| Symmetry | "symmetrical frame, the door centered" |
| Negative space | "small in the lower left, empty wall above her" |
| Silhouette | "in silhouette against the bright window" |

- **Vertical, 9:16.** Depth is stacked top to bottom: foreground low, subject in the middle,
  background high. Sizes run tighter (medium close-up and closer carry the drama), the face
  sits in the upper middle, headroom is small, two people are staggered in depth rather than
  side by side, and the bottom fifth stays clear for the platform's buttons and the captions.
  Favor moves along the height: tilt, crane, push-in.
- **Horizontal, 16:9 and 21:9.** Depth runs side to side and back: thirds, lead room, people
  at opposite sides of frame. 21:9 rewards wides, negative space, and anamorphic flares; keep
  close-ups a little looser so the face does not crowd the width.

### Light and look

The sources are the location plate's and stay where they are in every shot: LIGHTING says them again in
words, with what changes in them over the take (a lamp dies, a cloud passes), and each shot names what
the light does there.

| Light | Phrasing |
|---|---|
| Motivated key | "key light from the pendant lamp above, warm" |
| Backlight, rim | "rim light from the window outlining her hair" |
| Practicals | "practical lamps glowing in frame" |
| Golden hour | "low golden-hour sun, long shadows" |
| Hard or soft | "hard noon light, crisp shadows" or "soft overcast light" |
| Color contrast | "warm tungsten inside, cold blue moonlight outside" |
| Haze | "light haze catching the beams" |

### Scene patterns

| Pattern | The shots |
|---|---|
| Open and move in | Establishing extreme wide, wide, then medium and closer as the scene tightens |
| A dialogue | Master two-shot; an over-the-shoulder pair at matching sizes; clean close-ups as tension rises; a push-in for the turn; a reaction to end |
| Walk-and-talk | One leading Steadicam two-shot, cut to singles only for the turn |
| A reveal | Hold on the one who sees; pan or rack focus to what they see; back to their face |
| An entrance | Wide on the door; the figure in it; the reaction of whoever is already in the room |
| A chase | Lateral tracks, handheld close shots, inserts of feet and hands; direction kept left to right |
| A quiet ending | Hold a face in close-up, locked off, or pull out to a wide that leaves them small |

## Timing a take

A piece of up to 43 seconds is one take of its length, every shot of it a beat: one generation
carries the performance, the light, and the room through every cut, which takes stitched
together never match at their joins. A longer film is cut into the fewest takes that hold it,
each break where a scene changes (a new place, a jump in time), never to make takes shorter.

A take of 43 to 45 seconds holds 10 to 15 shots of 2 to 6 seconds, a 30-second one 7 to 10, and a
15-second one 4 to 6 (shot-writing.md, "The numbers"). A hook is 2 or 3 seconds, the
establishing shot and a line that must land 4 to 6, an insert 2 or 3.

- **Where the turn falls.** The climax at seconds 29 to 33 of a 43-second take and the twist, the
  answer nobody saw coming, at 37 to 41, each about as far in as that for another length.
- **A vertical drama opens on its hook.** The first shot, two or three seconds, shows the
  question: a face reacting to something we do not see yet, an object that should not be there.
  The establishing shot comes right after it, so the viewer is hooked before they are oriented.
- **Pacing.** Wide and long early, closer and shorter toward the turn, then one held shot after
  it. A line of dialogue gets a shot long enough to say it and see it land.
- **The end pulls.** The last shot ends on an unanswered thing: a look toward a door, a line
  cut off, a hand about to open something. The next take answers it.
- **Never pad a take to fill seconds**, and never squeeze a beat to fit one: the take is the
  length its shots need.

## Example: a vertical take, 43 seconds, 12 shots

A suspense story told in one take, so it is scored inside it, and written to the standard: a
general part that says who and what every reference is, and each shot in full. This is the take as `show_take` gets
it; after approval, `generate_video` sends it by its `take_id`. Its plan line, the starts of its
shots, is `0,3,7,10,14,18,21,25,29,32,35,39`. The story, the names, and the place are the
example's own.

```json
{
 "take_id": "p1-c01", "title": "Return to Sender", "model": "cinematic",
 "duration_seconds": 43, "aspect_ratio": "9:16",
 "references": [
  {"tag": "@letter", "role": "prop", "note": "The letter that tells Odile what to do: a small cream envelope with a torn-open flap and one folded sheet of the same paper, soft as cloth, a looping flourish in dark blue ink on the front, a brown water stain at one corner. Take its shape, paper, fold, and stain; ignore the plain ground."},
  {"tag": "@odile", "role": "character", "note": "Odile, the night sorter and the lead, about sixty, small and round-shouldered, a head and a half shorter than Fabian. Needle-felted face with rosy nose and black glass-bead eyes, round wire spectacles, gray hair in a low bun with a pencil stub behind the left ear, moss-green cardigan with one loose cuff stitch, brown canvas apron with crossed straps, gray wool skirt, black buttoned shoes. Take face, build, and clothing; ignore the plain ground and the layout of the views."},
  {"tag": "@sorting-room", "role": "place", "note": "The night sorting room where the whole story happens: a low wooden room with dark rafters, a long counter across the middle, a wall of pigeonholes with a rolling ladder, a conveyor out of a black hatch, a frosted street door with a brass bell, one hanging enamel lamp. Take layout, materials, and light; never copy its framing."},
  {"tag": "@parcel", "role": "prop", "note": "The parcel the two of them want: the size of a loaf of bread, brown paper gone soft at the corners, tied crosswise with thick red string knotted on top, no label and no address. Something inside it knocks. Take its shape, paper, and string; ignore the plain ground."},
  {"tag": "@fabian", "role": "character", "note": "Fabian, the man who comes to claim the parcel, about sixty-five, tall, thin, and stooped. Long needle-felted face, short gray beard, one eyebrow higher than the other, pale blue glass eyes, thin gray hair, a long yellow oilskin raincoat with a hood and four horn buttons, dark trousers, black rubber boots, long careful fingers. Take face, build, and clothing; ignore the plain ground and the layout of the views."}],
 "beats": [
  {"start": 0, "end": 3,
   "camera": "Insert, 85mm, straight down on the counter from a little above @odile's own eyes; a fast short push that stops dead as her hand stops, focus sharp on the two loops of ink.",
   "frame": "Center: @letter, the only cream envelope, huge, just under the lip of the brass mail chute at top left, whose flap hangs open. Bottom right: her open shift book, one looped pencil signature on its page. Top right: the rim of the hanging lamp's round pool on dark wood. Left edge: the moss-green sleeve of her cardigan.",
   "action": "0 to 0.8 s the envelope shoots out of the chute, spins once across the wood, and stops beside the shift book. 1 s her left hand slaps down on it from the left, the whole arm behind it, and drags it until its looping flourish lies a finger above her own signature: the two are the same hand. 2 s her fingers spring open and stay spread in the air above it, stiff, the thumb drawn back.",
   "world": "The hanging lamp's warm pool swings across the counter from left to right and back, lighting both loops and then leaving them in shadow. Broad shadows of rain run down the wood from top to bottom. The chute flap clacks back and forth on its hinge, each swing smaller.",
   "sound": "The chute flap banging, paper skidding on wood, the slap of her hand; one breath drawn in and held; rain far above on the roof."},
  {"start": 3, "end": 7,
   "camera": "Establishing extreme wide, 24mm, from high among the roof beams at the back of the room; a slow crane down past the hanging lamp, then a push toward @odile. Deep focus.",
   "frame": "Center left: @odile, small in her green cardigan, behind the long counter of @sorting-room, facing right, the envelope in her hands. Left: a wall of stuffed pigeonholes to the rafters and a rolling ladder. Middle right: the one street door, its frosted pane blue, the brass bell curled above it. Background right: the conveyor coming out of its black hatch. Foreground bottom: a slumped canvas mail sack and the wheels of a delivery bicycle, huge and soft.",
   "action": "0 to 1.5 s she turns head and shoulders to the door and holds there, the envelope clutched to her apron. 2 s she turns back, hunches over the counter, and tears the flap open with one long pull of her right hand, elbow flying up. 3 s she draws out the single folded sheet and shakes it open at arm's length.",
   "world": "The lamp's pool of light swings across the counter and the pigeonholes, leaving the rafters black. Rain pours down the frosted pane in broad sheets. Steam billows up from the iron radiator at bottom left and rolls toward the ceiling.",
   "sound": "Rain drumming on the roof, the clock's heavy tick, the long rip of the flap, the sheet snapping open."},
  {"start": 7, "end": 10,
   "camera": "Close-up on @odile, 65mm, eye level, from across the counter between two leaning stacks of letters; a very slow push from shoulders to eyes.",
   "frame": "Foreground: the two stacks, soft, leaning in from left and right and framing her. Center, sharp: her face filling the upper middle, round wire spectacles low on her nose, chin lowered. Bottom center: the top edge of the open sheet held in both her hands. Top left: pigeonholes blurred into warm squares. Middle right, soft: the rain-blue door she keeps glancing toward.",
   "action": "0 to 0.8 s her eyes run along the lines, stop, and jump back to the start, and her brows climb above the rims. 1.2 s she reads it aloud, barely above a breath, lips shaping each word, the sheet creeping down from her face as she goes. 2.5 s on the last word her eyes lift past the lens to the door at right, her chin follows, and she pulls the sheet in against her chest with both hands.",
   "world": "The lamp's warm light slides over her cheek and the bridge of her nose as it swings, then off again, leaving that side as blue as the other. Behind her broad rain shadows stream down the pigeonholes.",
   "sound": "Paper crackling in her fingers. @odile (a woman of about sixty, high, dry, and quiet; a small flat whisper, reading): \"A man in yellow will ask for the parcel. Say no.\""},
  {"start": 10, "end": 14,
   "camera": "Low angle from the belt's height, 35mm, right beside @parcel; a slow slide right to left that rides with it and lands with the parcel large in front and @odile small behind.",
   "frame": "Foreground right and center: @parcel, brown paper soft at the corners, thick red string crossed and knotted on top, huge, on the dark slats of the conveyor. Middle left: her two hands on the counter's edge, one still holding the sheet. Background left: her face and shoulders. Top right: the door's frosted blue rectangle. Bottom left: the belt's brass end roller.",
   "action": "0 to 1.8 s the belt carries the parcel from the right hatch end toward her, tips it over the roller, and drops it flat on the counter in front of her. 2.2 s something inside punches the paper: a lump as big as a fist rises on the side, the whole parcel hops and lands, and she jerks back, shoulders to her ears. 3 s she creeps forward again, bends from the waist, and lays her ear a finger above the knot, eyes wide toward us.",
   "world": "The lamp's swing drags warm light across the brown paper and takes it away again. The slats of the belt roll steadily right to left. Rain sheets down the door behind.",
   "sound": "The belt's slats clicking, the heavy thump of the parcel landing, one hollow knock from inside, the roller's squeak."},
  {"start": 14, "end": 18,
   "camera": "Medium wide, 35mm, eye level, over the counter toward the street door; locked off, the whole room alive in it.",
   "frame": "Foreground bottom left, soft and large: @odile's shoulder and the open sheet in her hand. Center right: the street door, its frosted pane filling with a tall yellow shape. Top center: the brass bell on its spring. Top left: pigeonholes. Middle left: the parcel on the counter. Bottom right: the slumped mail sack and the bare boards in front of the door.",
   "action": "0 to 1 s the yellow shape grows in the glass until it fills it. She folds the sheet fast and thrusts it deep into her apron pocket, her whole arm going down. 2 s the door swings in and @fabian ducks through under the bell, very tall in yellow. 2.5 s he pushes back his hood, shuts the door with his heel, and straightens to his full height, looking down at her. She draws herself up and still comes only to his chest.",
   "world": "A gust blows slanting rain in through the open door from right to left and throws a long blue band across the boards to the counter, narrowing as the door shuts. The hanging lamp swings wide in the wind, its light running up his wet coat and off it.",
   "sound": "Rain suddenly loud, the bell's jangle, the hinges, wet boots on boards, then the door thudding shut."},
  {"start": 18, "end": 21,
   "camera": "Over-the-shoulder over @odile's right shoulder onto @fabian, medium close-up, 50mm, eye level; a slow drift right that slides her shoulder half out of the way and settles on his face, shallow focus.",
   "frame": "Foreground left third, soft: her shoulder and the crossed strap of her apron. Center right, sharp: Fabian, facing left, short gray beard, hood down, the yellow collar standing up. Bottom center: the parcel between them on the counter. Bottom right: his long hand. Behind him: the blue pane and the bell.",
   "action": "0 to 0.8 s his eyes go down to the parcel and his whole face softens. 1 s he stoops to her height, lays a damp paper claim slip on the wood, and slides it forward with two long fingers until it touches the brown paper. 2 s he tips his head, almost smiles with one side of his mouth, the higher eyebrow lifting, and speaks, leaving his fingers on the slip.",
   "world": "Warm lamplight on his near cheek and blue street light on the far one, the line between them crossing his face as the lamp swings. Rain runs down the pane behind him in fast broad streams. Water pours off his sleeve in a thin string onto the counter.",
   "sound": "Water pattering on wood, the soaked slip sliding. @fabian (a man of about sixty-five, low, warm, and slow; gentle, tired): \"I think that one's mine.\""},
  {"start": 21, "end": 25,
   "camera": "Two-shot, 40mm, in profile at counter height; locked off, so the lamp's swing is the only thing that seems to move the room.",
   "frame": "@odile frame left, small and upright; @fabian frame right, a head and a half taller, leaning in; the parcel dead center between them under the lamp. Foreground bottom: the counter's edge and the claim slip under his two fingers. Behind her: pigeonholes rising out of the top left, the ladder. Behind him: the door, a blue pane. Top center: the enamel lamp. Bottom left: the radiator.",
   "action": "0 to 1 s she looks down at the slip, then all the way up at him. 1.2 s she claps her right hand, fingers spread, on top of the parcel and drags it across the wood toward her until it bumps her apron, leaving his fingers on the bare slip, his arm stretched out. He stays bent, waiting, head tipped. 2.5 s she lifts her chin, shoulders squared, and answers without blinking.",
   "world": "The lamp swings between them, lighting him gold while she is in shadow, then her while he darkens. Steam rolls up from the radiator in thick slow folds behind her skirt. Rain streams down the pane behind him.",
   "sound": "The parcel rasping across wood, the radiator hissing. @odile (a woman of about sixty, high, dry, and quiet; quiet, steady): \"It says it isn't.\""},
  {"start": 25, "end": 29,
   "camera": "Close-up on @fabian, 85mm, slightly low, from the parcel's height; a slow push that ends on his eyes, the focus holding them as the parcel in front goes soft.",
   "frame": "Center: his face, upper middle, filling the width, deep lines beside the mouth, one eyebrow higher than the other. Foreground bottom left, soft: the parcel with its red knot, huge. Foreground bottom right: her hand flat on the paper. Top right: the bell, a blur of brass. Behind: blue glass and running rain.",
   "action": "0 to 1 s he reads her face. 1.2 s the parcel knocks twice, and each knock bucks it up under her hand. His eyes drop to it at once and his mouth falls open. 2 s his long hand rises from the bottom right toward the knot, fingers spread and trembling, and halts in the air just above it. He looks from the knot to her, brows drawn up in the middle, pleading without a word.",
   "world": "The headlights of a passing car sweep the pane from right to left, throwing the shadow of his head and the bell across the wall and leaving his face dark, then the lamp's warm light swings back onto it. Rain pours down the glass behind him.",
   "sound": "Two heavy knocks from inside, the car hissing past on the wet street, his breath catching."},
  {"start": 29, "end": 32,
   "camera": "Extreme close-up, 100mm, level with the counter's surface; a snap push as her hands come down, then dead still for the rest of the shot.",
   "frame": "Center: both her hands, small, felted, the knuckles rubbed pale, on the parcel with the red string between them. Top left: her mouth and chin, soft. Right edge: his long open fingers hovering, a wet yellow cuff behind them. Bottom: the grain of the wood and the claim slip. The lamp's pool covers her hands and nothing else.",
   "action": "0 to 0.4 s his fingers come down toward the string. 0.5 s her second hand slams onto the parcel beside the first, so hard that the paper flattens and the counter jumps. 1.2 s she shakes her head once, slowly, the chin leading, and says the word, lips pressed hard after it. 2 s his fingers hang a moment more, then curl shut one after another, and the hand draws back out of frame right.",
   "world": "The lamp jolts from the blow and its light rocks across her knuckles, bright and dark, smaller each time. A broad rain shadow slides down over her chin and hands. His dripping cuff sheds a sheet of water onto the wood that spreads toward her fingers.",
   "sound": "The flat bang of hands on paper, the lamp chain creaking. @odile (a woman of about sixty, high, dry, and quiet; barely voiced): \"No.\""},
  {"start": 32, "end": 35,
   "camera": "Medium, 35mm, from behind @odile at her shoulder height; a slow pull back that leaves the parcel growing large in the foreground and the door small, the whole room returning around them.",
   "frame": "Foreground center and left: her back, the crossed apron straps, the parcel on the counter in the curve of her left arm. Middle right: Fabian by the door, the yellow coat the one bright thing in the room. Top left: pigeonholes and the ladder. Top center: the lamp. Bottom right: his wet footprints shining across the boards to him.",
   "action": "0 to 1 s he looks at her guarding arm a long moment, nods to himself, straightens, and turns his back. 1 to 2 s he walks right with heavy slow steps, shoulders low, and takes the door handle. Her shoulders drop as she lets out her breath. 2 s her free right hand pulls the sheet out of her apron pocket and flips it over: writing covers the back. 2.5 s her head snaps down to it.",
   "world": "The door opens a crack and a band of blue light widens along the floor toward her, with rain blowing in across it. The lamp's swing has almost died, so its pool sits still on the counter. The sack of the stopped belt slumps and settles.",
   "sound": "Boots on boards, the handle turning, the first hiss of rain at the sill, the sheet coming out of the pocket and flipping over."},
  {"start": 35, "end": 39,
   "camera": "Close-up on @odile, 85mm, eye level, matching the reading shot; a slow push that ends tighter than before, on her eyes and the rims of the spectacles.",
   "frame": "Center: her face, upper middle, the letter's top edge at the bottom center. Right third, soft and far: the yellow shape standing in the open door, facing away. Top right: the bell. Top left: pigeonholes in warm blur. Bottom left: the parcel's red knot.",
   "action": "0 to 1 s her eyes race along the line and stop. Her lips part and nothing comes. 1.8 s she reads it aloud, slower toward the end, her eyes filling. 3.2 s she lifts her eyes, wet, to the yellow shape, then her whole head turns after them, and her hand sinks with the sheet until it lies on the counter. Her free hand comes up and covers her mouth.",
   "world": "Blue light from the open door now lies on the right side of her face against the warm lamp on the left, the two meeting down the line of her nose. Rain blows in slantwise behind her in a bright blue curtain. A row of loose envelopes slides off the shelf at top left and falls in a flurry.",
   "sound": "Rain loud through the open door, the paper shaking. @odile (a woman of about sixty, high, dry, and quiet; reading, her voice thinning): \"Unless he calls you little wren.\""},
  {"start": 39, "end": 43,
   "camera": "Over @odile's right shoulder to the doorway, 50mm, eye level; a slow push past her ear toward the door, then on the last second a fast tilt down to the parcel.",
   "frame": "Foreground left, soft: her shoulder, ear, and the pencil stub. Center: @fabian in the doorway, his back to us, rain lit blue around the yellow coat. Bottom right: the parcel on the counter, sharp, the red knot on top, the letter lying open beside it. Top center: the bell. Far behind him: one street lamp, a gold dot.",
   "action": "0 to 1 s he stands with one hand on the door. He turns only his head, profile first, then his eyes, and looks at her with no surprise at all. 1.5 s he says it softly, steps out, and pulls the door to behind him. 2.8 s it slams, and the slam shakes the counter. 3 s the parcel heaves, the red string snaps and whips open, and the brown paper starts to unfold by itself. Her shoulder stops rising.",
   "world": "The blue band of street light thins across the floor to a line and goes as the door closes, leaving only the warm lamp on the parcel. Rain drives slantwise past the gold street lamp until the gap shuts. The hanging lamp swings again from the slam.",
   "sound": "@fabian (a man of about sixty-five, low, warm, and slow; warm, from the doorway): \"Goodnight, little wren.\" The door's slam, the bell, then the string's sharp snap and the paper creaking open."}],
 "standing": {
  "look": "Stop-motion miniature film: needle-felted figures with glass-bead eyes, a set of painted wood, real paper, brass, and enamel, warm lamp amber against rain blue. Soft fuzzy outlines with no drawn line, shading from real light on real material; visible felt fibers on skin and hair, wool knit on clothes, brush marks on painted boards, water as glossy beads and threads. Shallow miniature depth of field, gentle bloom, fine grain. Movement has the hand-made step of animation on twos, and weight lands. The same in every shot.",
  "staging": "One room, @sorting-room, deep at night. The long counter crosses the middle from left to right, waist high to Odile. Behind it on the left is her place, a tall stool she does not use, and the brass mail chute over the counter's left end. The back wall at left is all pigeonholes to the rafters, with a rolling ladder. A conveyor comes out of a black hatch in the back right corner and ends at the counter's right end. The radiator stands low on the left wall. The street door with its frosted pane and curled brass bell is in the right wall, three long steps from the counter; a canvas mail sack and a delivery bicycle stand near the front. Outside is a wet street with one lamp. The round clock hangs high at back right. Odile is always frame left and Fabian always frame right; his one way in and out is the door. The camera stays on the near side of the counter, on one side of the line from her place to the door.",
  "lighting": "The key is one enamel lamp hanging from a chain over the middle of the counter, a forearm above head height, small, warm as candlelight, fairly hard: it lights faces from above and to one side, lays a round pool on the wood, and leaves the rafters and corners nearly black. The second source is the street: cold blue through the frosted pane and, when the door opens, a long slant across the floor. The fill is the soft warm bounce off the paper in the pigeonholes. Shadows fall down and away from the lamp. Steam shows in its cone. From 3 s the lamp sways slightly; at 16 s the gust swings it wide; by 32 s it is nearly still; the blue grows from 33 s as the door opens and dies at 42 s as it shuts.",
  "camera": "Miniature lenses from 24mm to 100mm, mostly near the height of Odile's eyes or lower, close to the things on the counter. It moves slowly and with weight, like a small crane: crane down then push, slide, drift, pull back, one snap push on the hands. Two shots hold still and the room moves inside them. Hard cuts where a shot begins, no dissolves, and the same side of the line throughout.",
  "acting": "Odile: her goal is to keep the parcel from him; her obstacle is that he is gentle and it knocks; her tactic is her hands, spread on whatever she wants to keep, and a stare without blinking. She walks in small quick steps, holds her elbows close, looks at things before people, and touches her spectacles when unsure. Fabian: his goal is to take the parcel home; his obstacle is her; his tactic is patience, the claim slip, and standing still. He moves slowly, ducks under doorways, keeps his hands open, and tips his head while he waits. For both: eyes lead, then the head, then the hands, then the body; lips move only on a written line; nothing is ever in step with anything else.",
  "music": "0 to 3 s: one music box note on the envelope, then a slow lullaby figure in a minor key, long gaps. 3 to 10 s: the music box alone, the clock's tick as its beat. 10 to 18 s: bowed double bass joins underneath, a brushed snare keeping time, swelling as the door opens. 18 to 29 s: plucked strings climb by small steps, quiet under the voices. At 29 s: everything stops dead on her hands, only rain. 32 to 35 s: one soft clarinet line, as if it were over. 35 to 39 s: low strings return and swell. At 40 s: they thin to one held note. At 42 s: one high music box note with the snapping string, then silence.",
  "continuity": "The same faces, clothes, props, and room as the references in every shot. Odile holds the letter from the first shot; the one parcel rides the belt to the counter in shot 4 and stays on the counter from then on. The sheet goes into her apron pocket in shot 5 and comes out in shot 10. The claim slip stays on the wood from shot 6. Fabian's hood is down once he is inside, his coat stays wet, and his puddle and footprints remain.",
  "avoid": "No text, subtitles, numbers, logos, watermarks, or readable writing on any paper. No one speaks but Odile and Fabian, only the lines written."}
}
```

What it does: the hook shows a thing that cannot be and opens a question (who wrote this?) that
is held to the last second; every shot has one or two large things happen and the face that answers
them; the parcel that knocks is set up at 10 and breaks its string at 42; he leaves, it seems over,
and the second half of the letter turns it. What makes the next thing happen is in the picture:
the chute throws the letter, the belt brings the parcel, the slammed door shakes it open.

**A horizontal take** has the same five parts, with depth running side to side and thirds and lead
room in `frame` (shot-writing.md's chase shot is one). **A shorter piece** is one take of its
length, never padded to 43 and never split: fewer shots, each written as fully.

## Fixing a take

A take is shown the moment it lands, and one is made again when the person asks or when it is
unusable (movie.md, "The takes"). Change one thing per retake, and say which, so the person learns
with you what moves it. Show it under the same `take_id` with only the shots or paragraphs that
change: the rest, the person's own edits among it, stays as it was.

| What went wrong | Change |
|---|---|
| A face drifts from the sheet | Make the sheet again from the locked face, with the face larger in its front view; repeat its line in REFERENCES; a closer size in the shot |
| Characters swap sides | Say the sides in STAGING and CONSTRAINTS, and in each shot who is frame left and who frame right |
| A step was not drawn | Give it a close shot of its own, where it is the one large action, or cut it |
| A shot skipped or out of order | Fewer shots in the take; the shot's panel written out more fully in its beat; its action shorter |
| The wrong person speaks a line | The speaker's name and voice words at the start of the line, and the other one silent in that shot |
| Lip sync is off | A shorter line, a closer shot, the speaker facing the camera |
| Music appears in a film of several takes | A new take with "No music" first in `avoid`; or separate it (`audio_stems` with `music: true`) and leave that stem off the edit |
| A shot comes out flat or empty | Its `frame` in three planes and its `world` with two or three large things moving (shot-writing.md) |
| An acted close-up misses its feeling | The feeling as what the body does, in that shot's beat; where it still misses, the emotion sheet (casting.md) read into the words |
| The camera does another move | The move right after the size and lens, said once, with its start, end, and speed |
| Too much happens at once | Keep one large action, two in a shot of 4 to 5 seconds, each with its reaction; split the shot or cut the rest |
| The light changes between shots | The light in words in STAGING, and the plate's line in REFERENCES |
| The style drifts from the film's | The look line in LOOK word for word, the medium first; the sheets and place pictures made with `@style` |
