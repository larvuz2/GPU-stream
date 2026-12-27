<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Three demos and one fact (K41)

**My order:** 1, the groan (06, SoundCraft), which holds with its readers; 3, the two combs (03, a fact), whose fact all three understood and whose first second they did not. **4, the little man in the plan (06, CADCraft), only with its lines spoken**, and its first render to readers: the pictures alone did not tell it. **2, the waiter: leave it out.** One demo that holds is what I bring, not two. Every app's move was tried (`keys/stories-9/`, `stories-9.jpg`); the answers are in `trials/stories-9/` and `trials/stories-10/`.

## 1. The thing in the wall (06, SoundCraft, Varispeed)

**The monster in the wall has a deep, terrible voice. Played eight times as fast, it is a snail, singing.** And then she sings back, eight times as slowly.

**Holds with three readers:** two told it whole, nobody foresaw that she answers.

- **First second:** the groan shakes the picture frames on their nails, and a shadow with two horns fills the wall. A girl in bed, the blanket up to her eyes.
- **The lack, by second 4:** she takes her tablet and holds it to the wall. What *is* it? The groan becomes one long, fat strip of sound.
- **Three steps, each a turn:** twice as fast, and the shadow is a cow's size and the voice an old man's; twice again, a dog's size, and somebody hums; twice again, **a thumb's size, and it is a small, sweet song, a little off key.** She lifts the edge of the wallpaper. A snail, eyes shut, singing.
- **The turn, about second 16:** she sings the song back to it. The snail hears nothing: a gnat. She looks at the tablet. The same three steps the other way: half, half, half. She presses play, and **now the whole house groans.** Lights go on in the street, the neighbors stand in their nightshirts.
- **Last picture:** morning. A silver trail across the floor, one arm long: that was the whole night's journey. At its end the snail, cheek against the tablet.
- **The cause, in sight from the first picture:** a short silver trail on the skirting board, right where the sound comes from. It is a little longer each time.
- **What the readers stumbled over.** All three were unsure whether "2x" means **speed or size**, because the shadow shrinks with it. So the strip of sound has to be seen getting shorter, half each time, and the words say "twice as fast", never "2x" alone. Two asked what she sends back: she is seen singing into the tablet, the same six notes. Two horns are enough for the shadow; two stalks with eyes were seen as antennae at once.
- **What can go wrong:** the film stands on its sound. The same tune must be recognized in the groan afterward, so six plain notes with long gaps. A phone hardly plays 98 Hz: give the voice overtones. Not V103 (a mosquito) or V122 (knocks), though the app is the same: a week between them. Not the snail of V67.
- **True:** sound played twice as fast is an octave higher and takes half as long. **A fable:** that a snail sings. No line says that one does.
- **Takeaway:** After this, you can speed up any slow sound and hear what is inside it: twice as fast, an octave higher.
- **Invitation** (`callback`): "Type your eeriest noise into a chat, and watch a cartoon snail sing back." (`ledger.py check`: new. V110 asks for a noise at home, too: not in the same week.)

### Tried in the real app (SoundCraft 0.20.1, `groan.py`)

A stand-in tune of six notes, made eight times too slow: 24 s, its first note at 98.6 Hz.

| Step | Length | First note |
| --- | --- | --- |
| the groan | 24.0 s | 98.6 Hz |
| once | 12.0 s | 197.1 Hz |
| twice | 6.0 s | 394.2 Hz |
| three times | 3.0 s | 788.4 Hz |

- **The third bounce is the song:** its correlation with the tune I had slowed is 0.9995. The way back, three times at half speed, matches the groan at 1.0, measured over its first four seconds.
- The command is `audiosuite.process` with `process: "varispeed"`, `params: {"speed": 2}` (or `0.5`), and `clips: [id]`. **The trap: a wrong name is not refused.** With `rate` it answered `processed: 1` and changed nothing; `ratio`, `factor`, `percent`, and `semitones` changed nothing either. Measure the length after every step.
- The clip gets a new id each time, and its name grows: "groan-vari-vari-vari". That is funny, and may be seen.
- The strip in the window really is half as long each time, on the same ruler. Zoom once, before the first step, and never again.
- At the bottom of the window stands "nothing is selected" from another command: cut that line off. Needs `libxkbcommon-x11-0`. I sent the commands and did not use the menu by hand.
- SoundCraft's page on moody.tools was not opened; the cards before name `/ai-music-generator/`. Never say more than it does, or that Moody's agent did it.

## 2. The waiter who never dropped a plate (06, FilmCraft, Reverse Speed) · not ready

**He drops everything. So he sends in his film backward, and gets the job.** On the first day he has to walk in backward, and sees that everybody there does.

**Failed with three readers:** all of them understood the reversed film, none the end. Three people seen from behind, with arrows, say nothing.

- **What works, and can stay:** the tower of plates tips toward us in the first second; three doors shut behind him; he films himself, and it crashes again; **one step, Reverse, and the pieces leap off the floor into his hand**, and he bows.
- **A new end, shown to nobody:** no walking backward. The owner leads him in proudly past **the framed films of the others**: the cook's egg jumps from the floor back into its shell, the barman's drink flows up into the glass, and last the owner's own, a whole cake rising from her shoes. Each hangs there with the same small sign for backward. He looks at them, they look at him. Behind the kitchen door, the heap. Somebody hands him a broom: it has his name on it.
- Two of three expected a heap of plates at the end, so the heap is no surprise: the brooms with names are.
- Next to my own story of the garden thief (`stories-3.md`, 3), which rests, this is the second that lives from a reversed clip: only one of the two may ever be made.
- **Takeaway:** After this, you can film something falling and have it fly back into your hand. With a cushion, not a plate.
- **Invitation** (`question`): "Which crash would you take back? Type it into a chat; the cartoon runs in reverse." (new)

### Tried in the real app (FilmCraft 0.20.1, `plates.py`)

- `clip.speedDuration` with `clips: [id]`, `speed: 100`, `reverse: true`. The export is the first one backward, frame for frame: 90 frames each, a mean difference of 0.09 of 255, and 0.97 as soon as I compare one frame off.
- The clip in the timeline then reads "crash.mp4 [-100%]", and its small picture shows the shards. In the Program window, at the same place of the playhead: shards before, the whole stack after (`stories-9.jpg`, below). The two pictures side by side are the joke.
- My clip has no sound; what happens to sound was not tried.

## 3. A sea made of two combs (03, flat code drawing, a fact)

**The sea tears in half on opening night. Two combs are enough for a new one.** One comb before a lamp gives stripes. Two, a little crossed, give waves.

**With three readers:** all of them told how the sea is made, and nobody foresaw that the front row takes it for real. **But nobody saw that the old sea had torn**: they took it for a bad cardboard sea. By my own rule that is not a pass, and the first second has to be drawn accordingly.

- **First second:** a stagehand with a wild head of hair cranks the cloth sea as if his life hung on it, and **it rips, loud, from side to side, before our eyes**. Behind it a wooden ship on dry boards, and a captain who goes on steering. The house is full.
- **The lack, by second 4:** no sea. Somebody in the front row coughs.
- **One comb:** in despair he grabs his hair, and a comb is stuck in it. He holds it before the lamp. The wall behind the ship is full of bars: the captain is in prison. Somebody laughs.
- **The act, close, about second 11:** he needs a second one, and it comes out of the breast pocket of **the bald director**, who gives it away as if it were a child. Comb over comb, a little crossed: **the bars become swell, and it rolls.**
- **The build:** he hardly moves his hand, and the wave runs from top to bottom. **He crosses them less, and the waves grow.** The captain goes green. The front row pulls its feet up onto the seats.
- **Last picture:** applause, lights on. The floor is dry; the front row still has its feet on the seats, and one feels the boards with a toe. On the stage the director gets his comb back and combs his one hair.
- **What the readers stumbled over:** whether the front row is seasick or afraid. Feet up and shoes in the hand say "wet"; arms in the air do not.
- **Compute it, never draw it:** two equal rows of teeth, each a function of x, one turned by a small angle, multiplied. `crossed` in `trials/stories-9/make.py` does it in ten lines. The waves lie nearly level, **a tooth's spacing divided by the angle apart** (in radians). With teeth 2 mm apart: 17 mm at 7 degrees, 33 mm at 3.5. One comb moved sideways by one tooth moves the sea by one whole wave: at 7 degrees about eight times as far as the hand, at 3.5 about sixteen times.
- **The danger is flicker.** Hard, bright stripes that move fast can harm people with photosensitive epilepsy, and video compression makes mud of them. Soft, blue on blue, low contrast, slow; the teeth themselves nearly still, only the waves move. Look at it at 720 pixels wide before anything else is drawn.
- **Safe to say:** "Two combs, a little crossed, make waves." and "Cross them less, and the waves grow." **Not** that theaters did this, and never "new". The lamp has to be a single, small one; easier still is to look through both combs at a bright wall. **Nobody here has tried it by hand.** An L-check is wanted before the line is spoken.
- **Takeaway:** After this, you can make waves roll with two combs.
- **Invitation** (`callback`): "In a chat, describe the weather your stage needs; two animated combs make the waves." (new)

## 4. The little man in the plan (06, CADCraft, Array and Mirror) · half told

**He stands in every building plan, so that one sees how tall the door is. He is always alone.** Six copies of him are no company: six backs. One is mirrored, and somebody looks at him.

**Not told, by the rule** (three readers): all three read both tools without a word and were surprised that the two move into the house, but nobody saw that he is lonely, or what the six were for. V150 failed the same way without words and was understood with one line. Whether that helps here is a hope and not a result: **show the first render to readers before it is mixed.**

- **First second:** a pencil as thick as a tree draws a door beside him, up and up; he tips his hat back and nearly falls over. He is a line drawing, but he has eyes, a hat, and a sigh.
- **The lack, by second 4:** three plans, one after another, a hut, a school, a tower: each time only he, at the same spot, and each time he looks round for somebody. Spoken: "He is in every plan, to show the size. Always alone."
- **Step 1, Array:** plop, plop, plop: six of him! He beams. Spoken: "Six of him. Six backs." He taps the one in front on the shoulder. **All six tap at the same moment**, all wait, nobody turns round; the last one taps the air. He lifts his hat: six hats go up, in front of nobody.
- **Step 2, Mirror, about second 15:** one of them turns over like a page along a dashed line. **Nose to nose.** Both jump. Both say hello at once, both bow, and their hats collide.
- **Last picture:** in the morning the architect opens the plan. Beside the door only the line that says how tall it is, and two hats on a hook. In the little window there is light, and two shadows dance.
- **From the readers:** his arms were taken for sticks: give them hands and a sleeve. The architect belongs in the first picture, as a hand with a pencil at least, or nobody knows who the person at the end is. He has to look at us, sigh, and search **before** the first tool appears, or he is a thing and the person at the screen is the hero. The other four must be seen to leave, or one asks for them: they pair off, too, or walk off the sheet.
- **What can go wrong:** thin lines on a phone. CADCraft's own lines are hair-thin; give them a width there, or draw the film's own over them and say so. No other style than that of the plan, until the light in the window: the only yellow.
- **Safe to say:** "The little figure in a plan shows how big things are." [Apollo](https://apollo-magazine.com/architecture-drawings-staffage-soane-figures/) and others, by a search's summary only; they show more than that, too, so never "only".
- **Nearest films**, by one search: [*Paper*](https://en.unifrance.org/movie/36247/paper), where a figure drawn on paper comes to life. None with a plan's figure or a mirror. Not V95, though the app is the same, nor "The mirror does not swap left and right".
- **Takeaway:** After this, you know what the little figure in a building plan is for: it shows how big everything is.
- **Invitation** (`callback`): "Describe your dream house in a chat: a little man in a hat moves in, animated." (new)

### Tried in the real app (CADCraft 0.20.1, `littleman.py`)

- `-array` with `type: "rectangular"`, `rows: 1`, `cols: 6`, `colSpacing: 900` makes separate copies: none is off by as much as 0.1 mm. By its own description `arrayrect` ties them into one object by default; I did not try to turn a single man there.
- `mirror` with the six lines of the fourth man, `p1` and `p2` on his own middle, and `erase: true`: he stands on the same spot and looks at the third. Off from the exact mirror image: 0.0 mm.
- On the command line write `--cmd=-array {...}`, with the equals sign, or it takes the name for an option. I ran the program without its window; nobody clicked the menu. The dimension's figure and arrows are too small to read at this size: `DIMSCALE`, as in V95's `part.py`.
- The page on moody.tools was not opened; V95 names the one for CADCraft.

## One search for each (27 December 2026)

I read lists of results and their summaries, opened no page, and watched no film. Never "new" or "first".

| | Found | So |
| --- | --- | --- |
| 1 | No film with this turn. [*Snails' Breakfast*](https://j-mediaarts.jp/en/award/single/snails-breakfast/) and [*The Snail and the Whale*](https://www.awn.com/animationworld/charming-tiny-heros-journey-snail-and-whale) have a snail, and by their summaries no such sound | Ours is not a journey, and there is no whale |
| 2 | No film with this turn. [*The Absent-Minded Waiter*](https://tvtropes.org/pmwiki/pmwiki.php/Film/TheAbsentMindedWaiter) (1977) and [*Dumb Waiter*](https://www.imdb.com/title/tt29455420), clumsy waiters, by their summaries without a reversed film | Clumsy waiters are old; the staff's films are ours |
| 3 | [Technorama](https://explorer.technorama.ch/en/experiment/moire-patterns) holds two equal combs a finger's width apart, slides, and turns them. [Line moiré](https://en.wikipedia.org/wiki/Line_moir%C3%A9): the bands move several times faster than the layer. [EPFL's kit](https://lspwww.epfl.ch/publications/books/moire/kithl.html): at small angles a small turn changes the spacing a great deal | The fact stands, by summaries; the numbers are my own arithmetic |

`ledger.py titles` has no comb, no such pattern, no snail that sings, and no figure from a plan.
