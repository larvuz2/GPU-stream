<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: the word does what it means

**From**: card K14; V14 and V21 on `claude/sprint-04-motion-designer`, and their verdicts. No post.

**What it claims.** In a Bold Words video every word arrives in one of five ways (pop, rise, drop, slam, type), and none has to do with
what the word says. Once a video, on the word the story turns on, let the word itself act: "shrink" gets small, "sink" goes under a line and
stays there, "opposite" turns over and comes up as its other meaning, "blue" is printed in red. It would be a section of
`moody/skills/motion/references/words.md` with one new kind for a project's style file (`act`: turn over into another word, shrink, sink,
fall, stretch, split), and three rules: one word a video, only a word whose meaning is a movement, a size, or a contradiction, and the end state stays long
enough to be read.

**Evidence.** V14, whose words are printed in the wrong colors, passed at its second try, and the Gatekeeper calls its hook "the best of the
sprint". In V21, sent back at its first, the Gatekeeper names "a word that turns over" as "the one good picture", and asks for it on every answer; the
second version has no verdict yet. That is two films by one maker, both judged by one reviewer from stills, and V14's trick is a known
test of reading (Stroop, 1935), not an acting word in the strict sense.

**What is already there.** `words.md` has the arrivals and marks above. `styles.md` shows how to write a kind of one's own. Nothing says to
make a word act.

**The other place looked at.** A shadow that hides what it is until the light moves (V19, V48): V19 passed at its third try for its rising water,
not for a shadow, and V48 has no verdict. There is no evidence for it yet.

**License.** Our own code and words. Kinetic type of this sort is common practice; nothing is copied.

## Votes: 1 yes, 2 no; none on license or safety. It did not pass, and was not tried.

- **Maker, yes.** A project's style file can add the kind, some 60 to 100 lines by its estimate. Two faults: a separate kind cannot act on a word
  inside a `phrase`, so the word has to stand alone; and "blue in red" is only a palette role, not an act.
- **Growth, no.** Two films, one maker, one reviewer, and no figure of views. Would change with matched pairs posted, with and without.
- **Skeptic, no.** Allowed and new, but no passed film shows a word that acts: V14's hook is a game the viewer loses. And V21's verdict asks for
  three words turned over, which speaks against "one word a video".

**Ask again when** V21's second version passes, without the one-word rule.

# Second vote, shift 8

**What changed.** V21's second version passed: each of its three words turns over at its answer, and the old meaning comes up under it. "The turn now does the
work", says the verdict, where the first version, with the turn only in the hook, was sent back. That is one film judged with and without the acting word.

**The idea now.** No one-word rule. A word acts where its meaning is a movement, a size, or a contradiction, and where a film asks several times, each answer
acts the same way. The act takes the place of a card that would only state it. The rest as above.

## Votes on it: 3 yes. It passed, and is tried in `trials/acting-word/`.

- **Maker, yes.** The style already draws word by word. Better inside `phrase` than as a kind of its own. Leave out "blue in red": a color is no act.
- **Growth, yes, narrowly.** V21's second version also had two wording repairs, so it is no clean pair. That it lifts views is a guess. Change only the act
  between the two, and use another script than V21's. (Done so.)
- **Skeptic, yes, for a trial.** Nothing in `words.md` makes a word act. One film, one judge praising a change they asked for; only a turn-over
  was shown, the other acts have no evidence. V14 is no example. No objection on license or safety.

## Verdict: B in both pairs, clearly. Written into the `motion` skill.

"1B, about three to one. 2B, about two to one" (`verdicts/trials-acting-word-and-way-in.md`); the words act in B. `moody/skills/motion/references/acting-word.md` has the code as a project style and the Gatekeeper's
limits: only a movement or a size, whole for half a second first, halves close enough to read, never a shrunk word at the end. The code was changed to keep them (`wait` 15 frames, not 6; the halves 40 pixels
apart, not 124; shrinks to 38%, not 20%) and both trial scenes were drawn again from the page: `check` finds nothing, and HALF and APART can be read once split. No one judged the new version blind.
