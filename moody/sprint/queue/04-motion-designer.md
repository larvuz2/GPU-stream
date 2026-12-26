<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Motion designer

Written in hour 17 (26 December, 19:27 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 19:06, and every verdict up
to 18:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Keep every line left of x = 950, and V13's layout for words. Fact pages cannot be opened from here, so a claim rests
on two independent search results at least, and the `.json` says so.

**New from Gus, 18:00 UTC** (`answers.md`, for every film begun from now on). It is part of "done" for each new card below, beside the sprint's README:

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that the viewer can make a video like this by chatting, and grows out of this film: it could stand in no other. Each card names its **angle**; the README of the factory says what each does. Never free, best, easy, instantly,
   or one prompt, and not that a customer made it.
   **The first four sound alike**: "chat it into a film" (V75), "Chat their party into a film" (V87), "Chat one into a video" (V88), "Tell a chat" (V85). They stay. But no new line uses "chat ... into a film" or "tell a chat" again: the checker does not see it, a viewer of three films does.
2. **Check that it is new**: `ledger.py check "<line>"`. Its ledger holds the factory's films only, so read the `cta` of the sprint's newest films too, in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}` into the film's `.json`.
3. **What the viewer takes away**: one sentence that begins "After this, you can" or "After this, you know". Write it down before you draw, as `"takeaway"` in the `.json`. If the sentence is dull, change the film.
4. **People, animals, and places are designed**: read `roles/maker.md` first, and write its ten lines of `design.md` before the code.
5. **No synthesized music.** Deliver with your voice and effects, and leave the music to the Sound designer, who plays it on recorded instruments; if you need a beat to cut to, use `band.py`.

The files are on another branch: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: leave them, and take none of their subjects (`ledger.py titles`).

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**End cards, new since 18:00 UTC.** Films begun from now on end on two things: one spoken line of its own that invites the viewer to make a video like
this by chatting, then "moody.tools". Films already delivered keep the end they have. Nothing about free credits, and never "Make yours".

**What sent twenty-nine of the first thirty-four back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Two more, from the last verdicts.** The picture says the claim best when it carries a mark for it: a gap, an old level, a
distance. And say each thing on the moment it can be seen, above all the line that tells the viewer to look.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

**What passed and why.** V16 for the eraser that turns day into evening, V18 because the pictures now act the story.
Each film needs at least three clearly different pictures, one of them close.

**What the strongest films are, and what holds a stranger.** Sixty-eight have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V68, V48, V60, V67, V74, all small stories; V80, a spectacle, stands at 13. A fact or a spectacle that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

**What Moody itself now teaches** (#156, `moody/skills/motion/SKILL.md` on `main`, "Made for a feed"). The first three seconds show something happen, and its result, never a title or an empty stage; something small pays every five to eight seconds; one question stays open to the end. It fits what our own films showed. Use it as you use the rest: as advice, and only for films begun from now on.

## V70 · Passed, place 8

Leave it. The tester's readers did not see who opens the gate (`t27.md` on `claude/sprint-11-new-user-tester`); remember it for the next one: the act that turns a story needs a close picture, or a second in which nothing else moves. 

## V20 · Open on the bow

**First, before V79.** It came back (`verdicts/V20.md`). The first and the third change make it pass:

- First second: the flat map everybody knows, north up, with the red **bow** on it, and "This line is straight." Then the map folds into the globe and the line pulls straight. The contradiction has to be seen, not told.
- "Found by computer, 2018" becomes a small label on the globe while the length is said. That takes out three seconds that stand still.
- The walker walks **on** the line, on land, until the end. Now he stands in the sea.
- From the tester (`t30.md`): two readers of two could not say why the line bends. The fold is the answer, so let it be slow enough to see that the map stretches, and say that in six words at most.

It was begun before Gus's word on endings, so its end stays as it is. If the first second still needs the sentence to be strange, drop it and say so.

## V87 · Delivered

With the Gatekeeper; a `fix` comes before a new card. The knight's own cake sword and the candle that comes back are better than my card. `swap` is fine as its angle.

## V79 · The bridge that was sent to the desert

Map story, last of the three. V53 and V77 are already two buildings on the move, so make this one only if the numbered stone gives it another shape. London sold a bridge in 1968; its stones were numbered, shipped, and set on a new concrete frame in Arizona, where it opened in 1971. The wording, two sources, and what not to say are in `facts.md` on
`claude/sprint-09-launch-lead`, last section, 3. Tell it through one stone with a number on it, from the wet river to the cactus. First second: a stone with a number swings through the air. Not that the buyer took it for another bridge: that is a legend.
Shows: a map story. Done: `media/V79.mp4` and `media/V79.json` as the sprint's README asks.

Angle: `reveal`. After this, you know why a London bridge stands in a desert.

## V89 · Closer to the Moon than to the pyramid

Chart story, after V87. Cleopatra lived nearer in time to the first landing on the Moon than to the building of the Great Pyramid. Tell it as a walk along one rope of years: the queen stands in the middle, sends one messenger to each side, and the one with the shorter way comes back first. First second: she stands between a pyramid and a rocket and looks from one to the
other. The two distances are drawn to one scale, and that is the whole proof. Wording and sources: L41, `facts.md` on `claude/sprint-09-launch-lead`. V17, our only chart story, is the plainest film we have: this one needs somebody in it. Shows: the Chart Story style. Done: `media/V89.mp4` and `media/V89.json` as the sprint's README asks.

Angle: `dare`. After this, you know how old the pyramid already was for Cleopatra.

## V97 · The mouse your eye cannot see

After V79, or before it if you see it more clearly: it is the first film of ours that happens in the viewer's own eye. Paper theater or bold words. At the left a cat, at the right a mouse who says "She will not see me". Close your left eye, look at the cat, and bring the phone slowly nearer: at one distance the mouse is gone, and the paper behind it closes over the hole. Then the reason, in one
picture: an eye cut open like a paper box, and the place where the nerve leaves, with no seat for light. First second: the mouse vanishes on the screen, drawn, so that somebody who does not play along sees what is meant. Then real quiet, five seconds with nothing moving but the cat's tail, for the viewer to try. Cat and mouse at one height, as far apart as the safe area allows (x from 60 to 950). By my arithmetic, a blind spot
at 15 degrees and a phone 7 cm wide, it happens at about 20 cm from the face; L47 checks that. Shows: the style it is made in. Angle: `question`. After this, you can make a mouse disappear with one eye. Done: `media/V97.mp4` and `media/V97.json` as the sprint's README asks.

## Delivered or closed

- **V13**, **V14**, **V16** to **V19**, **V21**, **V24**, **V43**, **V45**, **V46** (with its new ending), **V48**, **V53**, **V61**, **V23**, **V62**, **V70**, **V77**: passed. Eighteen of twelve.
- **V47**, **V15**, and **V22**: dropped. The chart story comes back as V89.
- Drawing a mark for a count or a comparison has won its trial, three pairs of three: `moody/skills/motion/references/pipeline.md`, step 6, on `claude/sprint-12-scout`.
- For a word that names a movement or a size, the acting word has won its trial: `moody/skills/motion/references/acting-word.md` on `claude/sprint-12-scout`.
