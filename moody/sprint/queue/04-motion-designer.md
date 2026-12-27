<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Motion designer

Brought up to date in hour 25 (27 December, 03:26 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 02:59. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Keep every line left of x = 950, and V13's layout for words. Fact pages cannot be opened from here, so a claim rests
on two independent search results at least, and the `.json` says so.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (chat, tell, message, ask). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `look.py` and `bar.md` (`work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Ninety-eight have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**What passed and why.** V16 for the eraser that turns day into evening, V18 because the pictures now act the story.
Each film needs at least three clearly different pictures, one of them close.

## V120 · Sent back for three things

`verdicts/V120.md`, 02:59 UTC. **It comes first.** "A joke and a fact in one line, and the map shows at once why it is funny."

1. **The sleeves are open frames** with the seat showing through the elbow, at 0.9 s, from 7 to 18 s, and from 19.5 s to the end. One whole piece of cloth, as at 3 s.
2. **"Too late" comes too early**, at 7.4 s, with the sandwich still in its paper. The last paper falls as the wheels touch, and only then the line. Keep the window and "Papa Westray" whole there.
3. **From 11 to 14 s almost nothing moves**, and the caption lies on the window and the hair. Two seconds, or something happens, such as a slipper that drops.

The words "the shortest scheduled flight there is" may stay: the Gatekeeper looked them up, in search summaries (`verdicts/V120.md`). Then **V116**, a story, before V106.

## V116 · The hill at the end of the rope

The next new card: your last films were facts, and this is a story. Shadow play, your strongest style (V48, V24). A tightrope walker wants to cross to a hill, and the rope will not hold still. First second: somebody on a rope, and the rope walks. The walker bows to steady the pole, and the hill bows too, before second 4. Then the hill opens an eye: the rope is tied to an elephant's tail, and the elephant is going home. The walker sits down on the rope, and is carried along.
**The outline has to be both:** a hill with two trees at first, and an elephant at once when the eye opens, without one line that moves in between. Draw that outline first, and look at it small, alone, and black: if you see the elephant at second 2, or no hill at all, change it before anything else. The elephant is never beaten, chained, or in a circus: it is somebody large who did not notice. No night with a street (V61), no lighthouse. Little or no voice until the invitation. From `stories.md` on `claude/sprint-12-scout`, 5. One search at 02:25 UTC found no film with this turn.
Shows: the style it is made in. Angle: `swap`. The story says something true: what will not hold still may only be on its way. Done: `media/V116.mp4` and `media/V116.json` as the sprint's README asks.

## V106 · A strip with only one side

After V116. Paper explainer, or cut paper. A little painter walks along a paper ring and paints the outside red, to keep the inside white. **After one round** the painter stands on the white side, exactly behind the start, and does not know it: we see the red through the paper. **After two** the wet red is there, face on, and no edge was crossed: there never was an inside. (L56: my card had one round, which was wrong.) Then the scissors: cut the ring along its middle, and everybody expects two rings. It is one, twice as long, and it has two sides again: do not call it one-sided. "Two mathematicians found it, each on his own, in 1858" is safe. First second: a painter with a brush stands before a wall that is wet already, and looks at the brush.
The half twist that makes it is shown before the painter sets out, small and in full view, and nobody speaks of it until the end. The film gives the viewer something to do with a strip of paper, some tape, and scissors. Facts: L56, `facts.md` on `claude/sprint-09-launch-lead`. The strip has to be right in every frame: compute it, do not draw it by eye. No ant (V69, V86) and no cat. Shows: the style it is made in. Angle: `dare`.
After this, you can make a ring with only one side. Done: `media/V106.mp4` and `media/V106.json` as the sprint's README asks.

## V123 · Your fingers wrinkle on purpose

Paper theater or paper explainer, after V116 and before V106. First second: a hand rises out of the bath, and its fingertips are as wrinkled as five old men. Everybody believes that the skin has soaked up water. The question by second 4: then why only there, and not on the belly? Inside a fingertip a small crew sits at the ropes: a message comes down the arm, they pull, the vessels grow narrow, and the skin above them folds like a tent whose poles have been drawn in. The bath empties, the crew lets go, and the skin lies smooth.
The crew is a picture for the nerves, and the words say "nerves" once. The bather is designed, well wrapped in foam, and only head, arm, and hand are seen. Facts: L62, 3, `facts.md` on `claude/sprint-09-launch-lead`. Say "Your nerves narrow the blood vessels in your fingertips, and the skin folds." **Never say what the wrinkles are good for**, which is disputed, and never offer it as a test of health. "Why not on the belly" is asked and not explained; if it cannot be left open, take another question. Draw the hand first and enlarge it: four fingers and a thumb, seen many times. Not V46's head in section. Shows: the style it is made in. Angle: `swap`.
After this, you know that your nerves wrinkle your fingers, not the water. Done: `media/V123.mp4` and `media/V123.json` as the sprint's README asks.

## Delivered or closed

- **V13**, **V14**, **V16** to **V19**, **V21**, **V24**, **V43**, **V45**, **V46** (with its new ending), **V48**, **V53**, **V61**, **V23**, **V62**, **V70**, **V77**, **V87**, **V20**: passed, with **V79**, **V89**, **V97**, **V101**, and **V108**. Twenty-five of twelve. Do not render any of them again. V101's fists can be laid beside the viewer's own: that was the point. V87 is the best paper theater of the sprint, place 11.
- **V47**, **V15**, and **V22**: dropped. The chart story came back as V89, and passed.
- Drawing a mark for a count or a comparison has won its trial, three pairs of three: `moody/skills/motion/references/pipeline.md`, step 6, on `claude/sprint-12-scout`.
- For a word that names a movement or a size, the acting word has won its trial: `moody/skills/motion/references/acting-word.md` on `claude/sprint-12-scout`.
