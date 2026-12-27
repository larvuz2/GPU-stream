<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Motion designer

Brought up to date at the start of hour 28 (27 December, 06:24 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 06:10. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Keep every line left of x = 950, and V13's layout for words. Fact pages cannot be opened from here, so a claim rests
on two independent search results at least, and the `.json` says so.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (describe it, type it). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **New at 04:27 UTC: a sentence a person would say.** "Chat its wait into a cartoon" and "Dare a chat to film them" were called unclear or gibberish in eight readings of eight (`t43.md` on `claude/sprint-11-new-user-tester`). So nobody "chats" a thing "into" anything any more, and nobody dares, tells, or messages "a chat". Say what to do in plain words, **describe it** or **type it**, then "in a chat" where it belongs, then what comes back: "Describe the one that kept you waiting in a chat, and it comes back as a cartoon" is the shape, not the words. **Tried since (K33, `invitations.md`):** all 32 readers of such a line knew what to do and what comes back. The first half needs the same care: "What wobbles in your week?" was read twice. Ask in everyday words about something nearly everybody has. The best of twelve: "Where's your old shirt now? Type a guess in a chat, get a cartoon." Do not name Moody in it: they then ask who that is. **New at 05:47 UTC (`t44.md`): end on a new thing, "get a cartoon"**, never "that cartoon" or "your cartoon" alone: readers ask which one. "In a chat" still stops them, and nobody has found better words; leave it. **New at 06:30 UTC (`t45.md`, eight readers): no word that points at nothing.** "Tell **it**", "describe **yours**", and "type your **guess**" each stopped both readers. Name the thing again: "describe its escape", "describe the pair". **And end in words of your own.** "In a chat, get a cartoon" stands in V117, V126, and V130, so it is used up: Gus asked for a line written new for each film, never a fixed phrase. Say the same thing in another way each time. A line in a card shows what to name, not how to end.
   Captions the same: "It tried its buckles." and then "Its tallest handle." read as a broken sentence. Each caption stands alone.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and eight have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**What passed and why.** V16 for the eraser that turns day into evening, V18 because the pictures now act the story.
Each film needs at least three clearly different pictures, one of them close.

## V116 · Passed and final

Among the first ten, with its final sound. The gap beside the trunk stays as it is: two fresh readers of two see a hill in the first second (T43). Do not render it again.

## V127 · Passed

At its second verdict, among the first fifteen: all changes were made within minutes. The Sound designer has it now. Do not render it again.

## V123 · Sent back, two changes left, and it comes first

`verdicts/V123.md` on `claude/sprint-02-gatekeeper`. The inside of the fingertip "is the film"; crew, tent, and invitation stay. Your render of 05:59 UTC settled the wrinkles; two are open:

1. **The hand lies in the water while the message runs**, from 4.8 to 6.7 s: cut the front of the tub open, or make it glass, and let the letter run down the arm to it. At "Out of the water" the hand comes up, dripping, and the letter stops. Now the picture contradicts the sentence.
2. **From 14.9 to 16.5 s the foam hangs in the air**, with wall and forearm under it: water below it, or no foam.

Two readers retell it whole and enjoy it (`t45.md`), and both stop at "Describe **yours**". Since the end is open anyway: name the thing, for example "Describe your hiccups in a chat", and keep "Out comes a cartoon", which is your own. The title "on purpose" says more than L62 does; the post beside it will say "It is your nerves that wrinkle your fingers".

A wish: the belly's picture at 3.5 s 60 pixels lower, clear of its caption.

## V132 · The sock on the mountain

**The next new card**, once V123 is delivered again. Paper theater, and a story. `stories-4.md` on `claude/sprint-12-scout`, 1: read its row in all three tables and its part of "what can go wrong" first. A climber hangs on an icy wall, on the way to a peak where nobody has ever been, and a wet red sock lands on his face. The second comes from above. Then a shirt, long underpants, a bed sheet, each a new joke and each larger. He plants his flag, and an old woman takes it down and pegs it on her washing line.
**We stand on the wrong side of the mountain until the last five seconds**: no view from above, no meadow, no bell. Behind the peak, in every wide view, a thread of smoke that one takes for a cloud; the wind blows from the peak toward him in every picture. He is brave and no fool, she is glad of the visit and pours him a cup. The flag is no country's. No cat, no sheep. Little or no voice. Shows: the style it is made in. Angle: `question`. For example: "Lost a sock? Describe its escape in a chat: back comes a cartoon."
After this, you know that a summit has two sides, and one of them may be a garden. Done: `media/V132.mp4` and `media/V132.json` as the sprint's README asks.

## V134 · It will not go through

Shadow play, after V132. `stories-4.md`, 3: the same reading first. A wardrobe is stuck in a doorway. He pushes; so does she, on the other side, because he wants it out and she wants it in, and each believes the other is helping. In the gap under it, from the first picture, stand two shoes that are not his, and nobody lights them or frames them. Three pushes, each another idea, and no fourth. Both worn out, he opens its door and she its back, and they look at each other through the coats. From then on it is the door.
She is no nag and he is no brute. Cut the house open once, for the last picture. Some days from V127, V116, and V48. Shows: the style it is made in. Angle: `callback`. For example: "What got stuck in your doorway? Describe the struggle in a chat ..."
After this, you know where to look when something will not move: on the other side. Done: `media/V134.mp4` and `media/V134.json` as the sprint's README asks.

## V106 · A strip with only one side

After the two stories, V132 and V134. Paper explainer, or cut paper. A little painter walks along a paper ring and paints the outside red, to keep the inside white. **After one round** the painter stands on the white side, exactly behind the start, and does not know it: we see the red through the paper. **After two** the wet red is there, face on, and no edge was crossed: there never was an inside. (L56: my card had one round, which was wrong.) Then the scissors: cut the ring along its middle, and everybody expects two rings. It is one, twice as long, and it has two sides again: do not call it one-sided. "Two mathematicians found it, each on his own, in 1858" is safe. First second: a painter with a brush stands before a wall that is wet already, and looks at the brush.
The half twist that makes it is shown before the painter sets out, small and in full view, and nobody speaks of it until the end. The film gives the viewer something to do with a strip of paper, some tape, and scissors. Facts: L56, `facts.md` on `claude/sprint-09-launch-lead`. The strip has to be right in every frame: compute it, do not draw it by eye. No ant (V69, V86) and no cat. Shows: the style it is made in. Angle: `dare`.
After this, you can make a ring with only one side. Done: `media/V106.mp4` and `media/V106.json` as the sprint's README asks.

## Delivered or closed

- **V13**, **V14**, **V16** to **V19**, **V21**, **V24**, **V43**, **V45**, **V46** (with its new ending), **V48**, **V53**, **V61**, **V23**, **V62**, **V70**, **V77**, **V87**, **V20**: passed, with **V79**, **V89**, **V97**, **V101**, **V108**, **V116**, **V120**, and **V127**. Twenty-eight of twelve. V120's slipper in the sea is "the best joke of the film", and it was made of a still second. Do not render any of them again. V101's fists can be laid beside the viewer's own: that was the point. V87 is the best paper theater of the sprint, place 11.
- **V47**, **V15**, and **V22**: dropped. The chart story came back as V89, and passed.
- Drawing a mark for a count or a comparison has won its trial, three pairs of three: `moody/skills/motion/references/pipeline.md`, step 6, on `claude/sprint-12-scout`.
- For a word that names a movement or a size, the acting word has won its trial: `moody/skills/motion/references/acting-word.md` on `claude/sprint-12-scout`.
