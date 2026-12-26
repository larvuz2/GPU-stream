<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The story

How a film's story is found and written down: as shots and lines for short shots, as a premise
and takes for a movie. The `storytelling` skill's rules hold in both (the question opened
at once and answered at the end, setups paid off), and a story the person brings stays theirs:
what happens and their lines stay as they wrote them, sharpened only where they left a gap.

Write one film, not a menu: from their ask, find a few stories in your head that differ in place
and feeling, and write the strongest one out. The person meets it first as the brief
(development.md): the story in two or three lines, the characters as keywords, the structure.
They lock it on the film card with its key picture and its faces, and the film written out goes in
the message that makes the references, to read while they are made: a change they ask for then is
one edit of it, and nothing waits.

## Short shots

### The shape

Five parts, in this order, in the shots the length allows:

| They ask for | Shots | Lines |
|---|---|---|
| About 15 seconds | 5 or 6, one a part, the last line on the last shot | 1 or 2 |
| About 30 seconds | 9 to 11, one fewer in each of the open, the meeting, and the answer | 2 to 4 |
| A minute, or no length | 12 to 16, as below | 4 to 8 |

1. **The cold open** (2 or 3 shots, no words). Someone small inside a big moment, shown before
   the viewer knows who they are, and something happens to them in the first shot: a hand counts
   change and comes up short, a door is shut in a face. The viewer sees it land within three
   seconds and wants to know who this is. No title, no intro.
2. **The meeting** (3 or 4 shots, a line or two). Two people and one plain act of kindness or
   one plain conflict.
3. **The object** (a close-up, early). One thing the film hangs on: a coat, a key, a slice of
   pie, a folded drawing. It comes back at the end, so show it clearly the first time.
4. **The turn of time or place** (1 or 2 shots). An empty chair, a wall of photographs older
   each time, or a small italic time card ("thirty years later"). The same place, older faces:
   that is what the two ages of one person are for (casting.md).
5. **The answer** (4 or 5 shots, then the last line). The first moment again with the roles
   reversed: the same object, often the same words. The last line is a callback or a single
   word that changes everything, then a held picture while the score ends. No moral, nothing
   explained.

A film without a jump in time keeps the same parts: the turn is a reveal instead (what was in
the box, who the stranger is), and the answer is what the first person does once they know.

Stories of this kind, as examples to take the shape from, never beat for beat: a lighthouse
keeper lends a stranded swimmer his only coat, and forty years on a coast guard officer in that
coat brings the old keeper in from a storm; a watchmaker refuses to fix a cheap watch a nervous
young man brings in, and at the end we learn it was his own, sold when he was that young man.

### Rules

- **Lines are few and short**, each under eight words, in plain speech.
- **A line never sits on its speaker's mouth.** Write it on a shot of the listener's face, of
  hands, of the object, or of a wide view where the mouth is small: `"line": {"who": "cook",
  "text": "..."}` on that shot.
- **Children act; adults speak.** A child has no lines; a hand held out, or a look, says it.
- **One place, or two at most; two to four people.** Rain, night, low sun, and lamplight look
  rich on screen.
- **Every shot is one picture you can say in two sentences, and one thing that moves in it**:
  who, where, the light, the framing (close on a face, hands only, from behind, a wide view, in
  a mirror), and its one small motion. A shot with nobody in it moves through what is in it:
  rain on the glass, a page lifting, steam, a curtain, the light of a passing car. Only the
  last picture may be a still (`"still": true`, with a `move`).
- **Every jump in time has a card.** A flashback opens on a small italic card ("forty years
  earlier") and the return on another ("now"), a jump forward on one ("twenty years later").
  The film never opens on a card: a film that starts in the past marks only its return.
- **Two ages of one person share the same marks**, written the same way in both descriptions.
- **Length**: shots of 2 to 4 seconds; a shot with a line runs as long as the line plus a
  breath; the last picture holds 3 to 6 seconds, the shorter in a shorter film.

### A worked film, as the person sees it

THE EXTRA SLICE. 14 shots, about 48 seconds.

```text
1  Close on a girl's hand counting coins next to an empty plate, rain on the window behind. Not enough; her fingers stop.
2  The diner at night through the wet glass: the girl, about 15, alone at the counter, pushes the menu away. Rain runs down the glass.
3  The cook, a big man in his fifties with a burn scar on his left wrist, sets down a slice of pie.
   Line, over her face: COOK "Kitchen made too much."
4  She looks at the pie, then at him. A small smile.
5  Close on a napkin: she draws the diner in pencil and leaves it under the plate.
6  The wall above the grill, napkin drawings pinned in rows, one stirring in the fan's draft.
7  Card: "twenty years later". The same wall, the drawings yellowed, half the stools stacked on the counter; dust turns in the lamplight.
8  The cook, now in his seventies, the same scar, wipes the empty counter.
9  The bell over the door; a woman in a gray coat steps out of the rain.
10 Close on his face as he recognizes her.
   Line, over his face: WOMAN "Still open?"
11 Her hands set a folded paper and a pencil drawing on the counter.
12 Close on the cook's scarred hand unfolding the paper.
   Line, over his hands: WOMAN "Kitchen made too much again."
13 His eyes fill. She sits down at the counter where she used to sit.
14 The window, the rain, the two of them inside in the warm light; he pours her coffee. Title.
```

The film never says the diner was for sale: the stacked stools and the last line tell it. Show
the film like this, with its running time, in the message that makes the character sheets, and go on.
Asked for about 15 seconds, the same story is six shots: 1, 3, 7, 10, 12, and 14.

### A film for the person's app or product

The film is a story, not an ad. Find the human moment the app makes possible (a message that
finally gets through, a habit kept for a year), and tell it with people and an object, in the
shape above. The app's screen never appears. Its name goes in the post's words and, if the
person wants it, as the small `mark` at the bottom of every frame. Only their own name or
brand.

### The title

Short and quiet, a phrase from inside the film: THE EXTRA SLICE, THE SPARE COAT, STILL OPEN.
It goes in the post's words, and `"title": true` on the last shot sets it on screen.

## A movie

1. **The frame**, decided from the ask and named in the brief: vertical, 9:16, unless they ask
   for horizontal or the material is plainly made for a wide screen (a trailer for a cinema,
   "widescreen", "like a cinema film"): 16:9, or 21:9 for a wide scope look. The key picture and every
   storyboard and take are made in the frame named. The look is the one locked on the look card
   (development.md).
2. **The premise in a line**, offered: their idea, written back sharper, or one of your own. It
   names the hook (what happens in the first three seconds, and what is seen of its result) and the
   last image. An episode of a show is a movie of its own; one of up to 43 seconds is one take.
   A story of up to about a minute is planned to the beat map of the `storytelling` skill's
   [packed stories](../../storytelling/references/packed-stories.md): a question in the first 2
   seconds, one want, a "but", a worse "but", a climax, a breath, a twist, and a last image.
3. **The cast**, two to four people, each a name and a handful of keywords: age, role, a few
   traits of look and manner, what they want.
4. **The takes.** A story of up to 43 seconds is one take, its shots as beats: one generation,
   never several stitched. Its list is the beat map filled in, 10 to 15 shots for 43 seconds,
   each joined to the one before by "but" or "therefore", with three or more plants and where
   each pays off. A longer one is cut into the fewest takes that hold it, each break
   where a scene changes, each take with a beginning, a turn, and an end that pulls into the
   next one, and the seconds adding up to the length asked (at most 180). Write the list
   plainly, one line a take: where, who, what changes, how many seconds, its lines of dialogue,
   and its shots numbered with their starts in seconds. Never pad a take, never squeeze a beat
   to fit one. prompt.md ("Timing a take") has the timing.
5. **Show it**, every line in full, in the message that makes the references (development.md,
   "Reply 3"), and go on to the storyboards; the person reads the beats again on the take card,
   where they can edit them. On the direct route, show it in the message that starts the work.

Start `cast.md` (casting.md, "The cast list") with the premise, the frame, the look line, and
the take list. The next episode of a show adds its takes to the same `cast.md` and begins from
the last frame of the one before (movie.md, "A show, episode by episode").
