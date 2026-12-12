<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The story of a mini film

How a mini film's story is found and written down as shots and lines. Nothing is generated
until the person says "Make it", and the film as written is the one question you ask them. The
`storytelling` skill's rules hold here too (the question opened at once and answered at the
end, setups paid off), and when the person brings a story, it stays theirs.

## Finding the story

Write one film, not a menu: from their ask, find a few stories in your head that differ in place
and feeling, each with its object and its turn, and write the strongest one out as shots. The
person sees the film itself and changes it, or asks for another story, in their one answer.
Their own idea is written as they gave it, sharpened only where they left a gap. Stories of this
kind, as examples:

- A lighthouse keeper rows a stranded swimmer to shore and lends him his only coat; forty years
  on, a coast guard officer in that same coat brings the old keeper in from a storm.
- A night cook "makes too much" pie every evening for a girl who studies at the counter; years
  later the diner is for sale, and a woman buys it and slides the deed over: "Kitchen made too
  much again."
- A watchmaker refuses to fix a cheap wristwatch a nervous young man brings in; at the very end
  we learn it was the watchmaker's own, the one he sold when he was that young man.

These are this file's examples. Make every film new: take the shape below, never another
film's story beat for beat.

## The shape

Five parts, in this order, in the shots the length allows (SKILL.md's format): 12 to 16 for a
minute, as below; 9 to 11 for about 30 seconds, with one shot fewer in each of the open, the
meeting, and the answer; 5 or 6 for about 15 seconds, one shot a part and the last line on the
last shot.

1. **The cold open** (2 or 3 shots, no words). Someone small inside a big moment, shown before
   the viewer knows who they are: a hand counting change, a face in a rain-streaked window, one
   chair lit in an empty room. The viewer should want to know who this is within two seconds.
   No title, no intro.
2. **The meeting** (3 or 4 shots, a line or two). Two people and one plain act of kindness or
   one plain conflict.
3. **The object** (a close-up, early). One thing the film hangs on: a coat, a key, a slice of
   pie, a wristwatch, a folded drawing. It comes back at the end, so show it clearly the first
   time.
4. **The turn of time or place** (1 or 2 shots). An empty chair, a wall of photographs older
   each time, or a small italic time card ("thirty years later"). The same place, older faces:
   that is what the cast sheet's two ages are for.
5. **The answer** (4 or 5 shots, then the last line). The first moment again with the roles
   reversed: the same object, often the same words. The last line is a callback or a single
   word that changes everything, then a held picture while the score ends. No moral, no thanks,
   nothing explained.

A film without a jump in time keeps the same parts: the turn is a reveal instead (what was in
the box, who the stranger is), and the answer is what the first person does once they know.

## Rules

- **Lines are few and short**: 4 to 8 in the film, each under eight words, in plain speech.
  These people say little.
- **A line never sits on its speaker's mouth.** Write it on a shot of the listener's face, of
  hands, of the object, or of a wide view where the mouth is small. In the plan the line goes
  on that shot, `"line": {"who": "cook", "text": "..."}`, with the speaker's id.
- **Children act; adults speak.** Moody has no child's voice, so a child has no lines. A hand
  held out, or a look, says it.
- **One place, or two at most; two to four people.** Rain, night, low sun, and lamplight look
  rich on screen.
- **Every shot is one picture you can say in two sentences, and one thing that moves in it**:
  who, where, the light, the framing (close on a face, hands only, from behind, a wide view, in
  a mirror), and its one small motion ("she looks up from the book"). A shot with nobody in it
  moves through what is in it: rain on the glass, a page lifting, steam, a flame, a curtain,
  the light of a passing car. Only the last picture may be a still (`"still": true`, with a
  `move`), and only where it holds better that way.
- **Every jump in time has a card.** A flashback opens on a small italic card ("forty years
  earlier") and the return to the present on another ("now"), and a jump forward on one
  ("twenty years later"). Without one the viewer cannot tell a memory from the present. The
  film never opens on a card: a film that starts in the past marks only its return.
- **Two ages of one person share the same marks**, written the same way in both descriptions: a
  scar, freckles, a gap in the teeth, glasses on a chain. That is what makes the young one and
  the old one the same person.
- **Length**: the one they asked for (SKILL.md's format), 35 to 65 seconds where they named
  none. Shots of 2 to 4 seconds; a shot with a line runs as long as the line plus a breath. The
  last picture holds 3 to 6 seconds, the shorter in a shorter film.

## A worked film, as the person sees it

THE EXTRA SLICE. 14 shots, about 48 seconds.

```text
1  Rain on a diner window at night; behind it a girl, about 15, bent over a textbook at the counter. Rain runs down the glass.
2  Close on her hand counting coins next to an empty plate. Not enough; her fingers stop.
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

The film never says the diner was for sale, and the deed is never read on screen: the stacked
stools and the last line tell it. Every shot moves; the list says what moves in it. Show the film
like this, with its running time, and ask "Make this film?"

Asked for about 15 seconds, the same story is six shots, about 17 seconds with its card: 2 (her
hand and the coins), 3 (the pie, his line), 7 (the card, the wall twenty years on), 10 (his face
as he knows her), 12 (his hand unfolding the paper, her last line), and 14 (the two of them,
the title).

## A film for the person's app or product

The film is a story, not an ad. Find the human moment the app makes possible (a message that
finally gets through, a habit kept for a year, a place found again), and tell that moment with
people and an object, in the shape above. The app's screen never appears (writing in a picture
is unreliable, and a screen breaks the film). Its name goes in the post's words and, if the
person wants it, as the small `mark` at the bottom of every frame. Only their own name or
brand: never another company's.

## The title

Short and quiet, a phrase from inside the film: THE EXTRA SLICE, THE SPARE COAT, STILL OPEN.
It goes in the post's words, and `"title": true` on the last shot also sets it on screen, small
and spaced.
