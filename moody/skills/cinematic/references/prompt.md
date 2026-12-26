<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The take's prompt

Every take is generated from a prompt of the same structure, in the same order, so nothing is
forgotten across a long project and a retake changes one known thing. It is long and exact on
purpose: a model given a vague minute invents one.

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
the ones that matter most first. Voices are described in words in DIALOGUE, since Kling 4.5
takes no recorded voice; a recording or a reference clip the person gave is a reference like any
other and sends the take to Happy Wan by itself (clips and sounds 2 to 45 seconds each, 45 in
all of each). `duration_seconds` is the take's length, which the SHOTS add up to: always give
it. Leave `audio` out (on): the take's own sound carries the dialogue and the room. Before the call, the person reads and approves the take on a
`show_take` card (the skill's "Time"): its references with what to take from each (the `note`
of a reference, this template's REFERENCES line), one beat a shot of SHOTS with its seconds, its
camera, and its sound, and the standing paragraphs for LOOK, CAMERA, ACTING, and CONSTRAINTS.
The card assembles this template from them (`takes.TimedFamily`), so the call is
`generate_video` with the approved `take`, never the prompt written again. Leave `resolution`
out: the take is a 480p draft, and `finish_draft` makes it in 1080p as soon as the person likes it.

## The template

```text
[TITLE - P# C## - INT./EXT. PLACE, TIME, KEY LIGHT - BEAT NAME - ##s - # SHOTS, CAMERA STYLE, LENSES, 180 RULE]

REFERENCES
@[character] - [Name], their character sheet. [Take this, ignore that, from cast.md.]
@[prop] - [Prop]. Shape and material only.
@[location] - [Place, light]. Environment, layout, and light only; never copy its framing.
@[piece]-[take-before]-end - Only where an action runs on from the take before: its last frame. Continue from it: the same positions, light, and costume.
@[piece]-end - Only in an episode's first take: the last frame of the episode before. Begin from it: the same positions, light, and costume.
@[character]-voice - Only with a recording the person gave: [Name]'s voice. Voice, pitch, and manner only; ignore its words.

LOOK
[The look line from cast.md, word for word.] The same style in every shot, as the character sheets and the place
pictures show it.

STAGING
[Name] is always frame left, [Name] always frame right. [Where each stands or sits, what is between them, where
the door and the window are.] The camera stays on one side of the line between them for the whole take.

ACTING
[NAME]
GOAL: [what they want from the other in this take, in a verb].
OBSTACLE: [what stands in the way].
TACTIC: [what they physically do about it: hands, posture, eyes, distance, voice].
[NAME]
GOAL: ...
OBSTACLE: ...
TACTIC: ...

SHOTS
1. [0-6s] [Size], [lens], [angle]. [Camera move, exactly]. [Who enters from where, who is where in frame and how
   near, what moves, the hands, the eyes, what the light does, what we hear: the storyboard panel in words.]
2. [6-13s] ...
...
[n]. [..-##s] [The last image: what pulls into the next take.]

DIALOGUE
[NAME] ([their voice in words: age, tone, accent, pace], [shot number], [how]): "[The line.]"
[NAME] ([their voice in words], [shot number], [how]): "[The line.]"

SOUND
NO MUSIC. Dialogue and natural sound only: [the room tone, the weather, the objects that sound]. Music is added in
the edit.

CONSTRAINTS
NO MUSIC. The same people, costumes, and place as the references in every shot. [Name] frame left and [Name] frame
right throughout; never cross the line. Hard cuts between shots, no dissolves. No text, subtitles, logos, or
watermarks. No one speaks but the characters named in DIALOGUE.
```

### The rules of each part

- **Header.** The title, the piece and take (`P1 C02`), interior or exterior, the place, the
  time, the key light, a name for the beat, the length, the number of shots, the camera style
  (locked off, handheld, smooth dolly), the lenses used, and `180 RULE`. It is the same for
  every remake of a take.
- **REFERENCES.** One line per reference, its tag, then its "take this, ignore that" line from
  `cast.md`, word for word. Only what is in this take: its characters, its places, its props
  (a prop that matters is a library entry with role `prop`), a recording the person gave where
  there is one, and the frame it continues from where it has one.
- **LOOK.** The look line, word for word, as in every picture of the film: the medium first,
  then the palette, the light, the lens, and the texture.
- **STAGING.** Sides of frame fixed for the whole take, and the same as in the takes before
  with the same pair (`cast.md`, "Side"). Say where the furniture and the doors are.
- **ACTING.** Never an emotion. "She is sad" gives the model a face to pull; "she keeps her
  eyes on the locket and does not answer" gives it something to play. A goal is a verb aimed at
  the other person, an obstacle is what they do or are, a tactic is a thing the body does. A
  character with limits (a child, an animal, a mask, a creature) gets the clearest tactic of
  all.
- **SHOTS.** Numbered, each with its seconds from the start of the take, and the seconds end
  exactly at the take's length. Each shot one size, one angle, one lens, one camera move, and
  its composition, named in the words of [Film grammar](#film-grammar), as its storyboard panel
  shows them. Then the action as a director would block it: who enters from where, who is where in frame, what moves and in which direction, what each
  hand does, where each pair of eyes goes, what the light does (a door opens and lets in cold
  light), what is heard.
- **DIALOGUE.** Each line with its speaker, the speaker's voice in words (the same words in
  every take, from `cast.md`; with a recording, its tag), the shot it falls in, and how it is
  said in a few plain words. One or two short sentences a line; a line must fit its
  shot's seconds spoken at an easy pace (about two and a half words a second).
- **SOUND.** NO MUSIC, first. Then what the world sounds like.
- **CONSTRAINTS.** NO MUSIC again; the sides of frame; hard cuts; no text.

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

One move a shot, named right after the size and lens.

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

Light is the location plate's, the same in every shot of the take: say it again in words.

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

| The scene | Seconds a shot |
|---|---|
| A dense dialogue scene, vertical | 5 to 7 |
| A scene, horizontal | 7 to 10 |
| A finale or a reveal | 6 to 10 |
| A hook | 3 or 4 |

- **Where the turn falls.** Two thirds in: by second 27 to 30 of a 43-second take, by 15 of a
  22-second one. The tightest shot of the take is saved for it.
- **A vertical drama opens on its hook.** The first shot, three or four seconds, shows the
  question: a face reacting to something we do not see yet, an object that should not be there.
  The establishing shot comes right after it, so the viewer is hooked before they are oriented.
- **Pacing.** Wide and long early, closer and shorter toward the turn, then one held shot after
  it. A line of dialogue gets a shot long enough to say it and see it land.
- **The end pulls.** The last shot ends on an unanswered thing: a look toward a door, a line
  cut off, a hand about to open something. The next take answers it.
- **Never pad a take to fill seconds**, and never squeeze a beat to fit one: the take is the
  length its shots need.

## Example: a vertical drama take, 43 seconds, two characters, dialogue

References for the call, in this order: `@mara`, `@jonas` (each sent as their sheet),
`@locket`, `@kitchen-night`; `duration_seconds=43`,
`aspect_ratio="9:16"`. Its plan line is `0,4,10,17,24,31,38`, the starts of its SHOTS, each
shot written from its storyboard panel.

```text
[THE KEY - P1 C02 - INT. MARA'S KITCHEN, NIGHT, AMBER PENDANT AND BLUE WINDOW - THE ASK - 43s - 7 SHOTS, CRANE, OTS
COVERAGE, HANDHELD, 24/35/50/85/100mm, 180 RULE]

REFERENCES
@mara - Mara, her character sheet. Face, hair, build, and costume only. Ignore the gray background and the pose.
@jonas - Jonas, his character sheet. Face, build, and costume only. Ignore the gray background and the pose.
@locket - The locket. Shape and material only.
@kitchen-night - Mara's kitchen at night. Environment, layout, and light only; never copy its framing.

LOOK
Live action, 35mm lens, fine film grain, natural skin, warm lamplight against cold window light. The same style in
every shot, as the character sheets and the place pictures show it.

STAGING
Mara is always frame left, at the counter, the rain-streaked window behind her. Jonas is always frame right, in the
back door and then one step inside it. The kitchen table is between them. The camera stays on the window side of the
line between them for the whole take.

ACTING
MARA
GOAL: make Jonas admit why he came back before she gives him anything.
OBSTACLE: he will not say it; he only asks.
TACTIC: keeps her back half turned, closes her fist around the locket and puts that hand in her coat pocket, answers
without looking at him, then turns and holds his eyes without blinking.
JONAS
GOAL: get the locket and leave before she asks the question.
OBSTACLE: she will not move from the counter.
TACTIC: stays in the doorway dripping, keeps his voice light, takes one slow step in and holds out an open palm,
then lowers it when she turns.

SHOTS
1. [0-4s] Insert, extreme close-up, 100mm macro, high angle. Locked off. Shallow focus: Mara's thumb on the clasp of
   @locket in her palm, the amber pendant light glinting on the silver. A hard knock on the door; her thumb stops.
2. [4-10s] Establishing wide, 24mm, high angle from the corner above the window. Crane down to eye level. Deep focus,
   the whole kitchen in three layers: the table in the foreground, Mara frame left at the counter in the middle,
   back half to the door, and frame right in the background the back door swinging open on Jonas, soaked, rain
   behind him, cold blue light spilling across the floor toward her.
3. [10-17s] Over-the-shoulder over Mara's right shoulder, soft in the frame-left foreground, on Jonas frame right,
   medium close-up, 50mm, eye level. Gentle handheld. Jonas in the upper middle of frame, looking frame left. He
   wipes the rain from his face with the back of his hand and smiles too quickly; his eyes drop to her hand as he
   speaks.
4. [17-24s] Reverse over-the-shoulder over Jonas's left shoulder, soft in the frame-right foreground, on Mara frame
   left, medium close-up, 50mm, eye level, matching shot 3. Locked off. Mara in three-quarter, eyes on the window,
   not on him. Her hand closes around the locket and slides into her coat pocket. She answers to the glass, jaw
   tight.
5. [24-31s] Two-shot master, 35mm, eye level, in profile, Mara frame left and Jonas frame right, staggered in depth,
   the table between them. Handheld. Jonas takes one slow step inside, rain dripping from his sleeve onto the floor,
   and holds out an open palm across the table. He asks again.
6. [31-38s] Clean single on Mara, close-up, 85mm, shallow focus, her eyes on the upper third. Slow push-in. She turns
   to face him at last, looking frame right, and holds his eyes without blinking. The pendant's warm key catches the
   scar through her eyebrow; the window behind her goes soft and blue. She says the turn line.
7. [38-43s] Reaction close-up on Jonas frame right, 85mm, matching shot 6, eye level. Locked off. His open hand
   lowers slowly out of frame. His eyes drop to her coat pocket and stay there. He opens his mouth to answer and the
   take ends before he speaks.

DIALOGUE
JONAS (a man in his thirties, light and quick, a little hoarse; shot 3, too casual): "You kept it. I knew you would."
MARA (a woman in her thirties, low and unhurried, a slight rasp; shot 4, flat, not looking at him): "Eleven years. You knock now?"
JONAS (a man in his thirties, light and quick, a little hoarse; shot 5, softer, careful): "I just need it back, Mara. Then I'm gone."
MARA (a woman in her thirties, low and unhurried, a slight rasp; shot 6, quiet, steady): "Tell me what's inside it, and it's yours."

SOUND
NO MUSIC. Dialogue and natural sound only: steady rain on the window, the rain louder while the door is open, water
dripping from Jonas's sleeve onto the floor, the hum of the refrigerator, the creak of the floor under his step.
Music is added in the edit.

CONSTRAINTS
NO MUSIC. The same people, costumes, and kitchen as the references in every shot. Mara frame left and Jonas frame
right throughout; never cross the line. Hard cuts between shots, no dissolves. No text, subtitles, logos, or
watermarks. No one speaks but Mara and Jonas.
```

The pattern is the dialogue one: the hook as an insert, the establishing wide right after it,
the over-the-shoulder pair at matching sizes, the master as he presses, and the push-in on a
clean close-up for the turn (shot 6, at second 31), ending on a reaction that leaves a question
for the next take.

## Example: a horizontal sequence, 38 seconds, no dialogue

References: `@nora` (sent as her sheet), `@flare`, `@salt-flat-dawn`; `duration_seconds=38`,
`aspect_ratio="21:9"`. No voice: no one speaks. A run across a salt flat is hard to stage, so
its grid's panels are written out in full in SHOTS: the direction she runs, where the tracks
cross the frame, where the camera rises from.

```text
[SALT - P2 C04 - EXT. SALT FLAT, DAWN, LOW SUN BEHIND THE TRACKS - THE SIGNAL - 38s - 5 SHOTS, CRANE, TRACK,
REVEAL, 24mm ANAMORPHIC/50/85/100/135mm, 180 RULE]

REFERENCES
@nora - Nora, her character sheet. Face, hair, build, and costume only. Ignore the gray background and the pose.
@flare - The road flare. Shape and material only.
@salt-flat-dawn - The salt flat at dawn. Environment, layout, and light only; never copy its framing.

LOOK
Painterly 2D animation: thick gouache brushwork, bleached white salt and rust red, a hard low sun, wide anamorphic
framing. The same style in every shot, as the character sheet and the place picture show it.

STAGING
Nora runs from frame left to frame right in every shot. The railway runs across the far horizon; the train comes from
frame right. The low sun is behind the tracks, so she is backlit and her shadow falls toward camera. The camera stays
on the near side of the tracks.

ACTING
NORA
GOAL: stop the train before it reaches the broken rail.
OBSTACLE: it is too far away to hear her, and the flare will not light.
TACTIC: runs without looking back, strikes the flare against her palm again and again, then plants her feet on the
rail bed and holds the flare high over her head with both arms straight.

SHOTS
1. [0-9s] Establishing extreme wide, 24mm anamorphic, high angle from far above. Crane down slowly to eye level.
   Negative space: the white salt flat to the horizon in the first sun, the thin line of the tracks along the upper
   third; a tiny figure, Nora, in the lower left, runs toward them, a long shadow behind her.
2. [9-17s] Medium shot, 50mm, eye level. Lateral dolly track right, keeping pace beside her. Nora runs frame left to
   frame right with lead room ahead of her, breath hard, salt crust breaking under her boots, @flare in her right
   fist, the low sun flaring behind her shoulder.
3. [17-24s] Insert, 100mm macro, overhead. Locked off. Her hands strike the cap of the flare against her palm; it
   sparks and dies; she strikes it again; her knuckles are bleeding.
4. [24-31s] Reveal from behind foreground: close-up, 85mm, low angle. The camera rises from behind the dark rail bed
   in the foreground to reveal Nora standing on the tracks, chest heaving, looking frame right, rim light from the
   sun outlining her hair, salt dust in the air.
5. [31-38s] Wide shot, 135mm, eye level, from behind the rail, the tracks a leading line from the corner of frame to
   her. Rack focus from the far train, small at frame right, to Nora in the middle ground. The flare catches with a
   burst of red light; she raises it over her head with both arms straight, in silhouette against the sun, red
   smoke rolling off it; the train's horn sounds, far off.

SOUND
NO MUSIC. Natural sound only: wind across the flat, her boots breaking the salt crust, her breath, the scrape and
hiss of the flare, the distant rumble of the train and one long blast of its horn. Music is added in the edit.

CONSTRAINTS
NO MUSIC. The same woman, costume, and place as the references in every shot. Nora moves frame left to frame right
throughout; the train comes from frame right; never cross the line. Hard cuts between shots, no dissolves. No text,
subtitles, logos, or watermarks. No one speaks.
```

The pattern is open and move in, then a reveal: the establishing crane, the lateral track, an
insert, the reveal from behind the rail for the turn (shot 4, at second 24 of 38), and a held
wide to end.

## Example: a short piece, 22 seconds

A piece that needs 22 seconds is one take of 22, not padded to 43 and not split: the header
says `22s - 3 SHOTS`, `duration_seconds=22`, and SHOTS add up to 22.

```text
SHOTS
1. [0-7s] Point-of-view shot from Nora, 135mm, eye level. Locked off. The train fills the frame head-on, brakes
   screaming, sparks under its wheels, slowing.
2. [7-15s] Close-up on Nora, 85mm, low angle, shallow focus. Slow push-in. She does not move; the flare shakes in her
   raised hands; the train's light washes across her face.
3. [15-22s] Wide shot, 24mm anamorphic, high angle. Crane up and pull away. The train stands still a few meters from
   her, its light on her small figure in the middle of the white flat; she lowers the flare.
```

## Fixing a take

A take is shown the moment it lands, and one is made again when the person asks or when it is
unusable (movie.md, "The takes"). Change one thing per retake, and say which, so the person learns
with you what moves it.

| What went wrong | Change |
|---|---|
| A face drifts from the sheet | Make the sheet again from the locked face, with the face larger in its front view; repeat its line in REFERENCES; a closer size in the shot |
| Characters swap sides | Say the sides in STAGING and CONSTRAINTS, and in each shot who is frame left and who frame right |
| A shot skipped or out of order | Fewer shots in the take; the shot's panel written out more fully in its beat; its action shorter |
| The wrong person speaks a line | The speaker's name and voice words at the start of the line, and the other one silent in that shot |
| Lip sync is off | A shorter line, a closer shot, the speaker facing the camera |
| Music appears | It cannot be removed: a new take, with NO MUSIC first in SOUND |
| An acted close-up misses its feeling | The feeling as what the body does, in that shot's beat; where it still misses, the emotion sheet (casting.md) read into the words |
| The camera does another move | The move right after the size and lens, once, and "locked off" on the shots that have none |
| Too much happens at once | One action per shot with its start and its end |
| The light changes between shots | The light in words in STAGING, and the plate's line in REFERENCES |
| The style drifts from the film's | The look line in LOOK word for word, the medium first; the sheets and place pictures made with `@style` |
