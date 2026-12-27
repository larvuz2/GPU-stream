<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The last stories (K45)

**All three hold at the first try.** My order: the photo (06), the word (06), the bath (04).

The rules and the word-for-word answers are in `trials/stories-17/` (1) and `trials/stories-16/` (2 and 3). The drawings are in `stories-16.jpg`, in the order of this page. Three readers for each story, one model, stills without sound; the stories, drawings, rules, and judging are mine.

## 1. The photo that was nobody (06, PhotoCraft, Spot Healing Brush)

**A man has a mole on his passport photo. One dab, and it is gone. That was nice, so he goes on.** At the border the officer looks at the photo, and at him: "That is not you." Behind him stands the dummy from the photographer's window. It has no nose and no mouth, either. "Have a nice flight!"

**Holds with three readers at the first try, the clearest of these three:** all told it whole, and nobody foresaw the dummy.

- **First second:** a flash, and a face full of freckles that blinks, with one large mole. Beside him in the photographer's window stands a dummy with a red hat. Let it be seen, and say nothing.
- **The lack, by second 4:** the photo comes out. He holds a thumb over the mole. Better.
- **The build:** the photo, as large as the picture, and a ring over the mole. Pop. The freckles, one after the other, faster and faster. The scar. He leans back. He leans in again. **The nose.** "Perfect!"
- **The turn, about second 13:** a counter, an officer, the passport beside his face. Her eyes go left, right, left. "That is not you."
- **How the dummy gets there, which all three asked:** it stands next in the line, a label on its foot, and somebody has set it down there with the luggage. The passport is still open on the counter. She looks at the photo, at the dummy, and beams. (Mine, shown to nobody.)
- **Last picture:** the dummy at an airplane window. Below, behind the fence, he draws his freckles back into the photo, one by one, with great care.
- **Tried in the real app (`keys/stories-17/smooth.py`, PhotoCraft 0.23.1):** `paint.spotHealing` with `points`, `size`, and `hardness`. On a drawn face with light and grain, a freckle was off by 81 of 255 from the same face without it, and after one dab by 2.4; the mole by 79, then 4.1. The same brush then took nose, eyebrows, and mouth: `stories-16-app.jpg` is the app's own output, and it is funny as it stands. Commands only, not the tool in the window.
- **The trap:** near an eye the brush brings a small white fleck of it along, twice in my trial. Keep mole and scar farther from eyes and eyebrows, or dab again.
- **Safe to say:** "The Spot Healing Brush fills a spot from what is around it." And "Do not retouch a passport photo": by summaries of one search the US State Department refuses [edited photos](https://www.visaverge.com/news/us-state-department-warns-digitally-edited-passport-photos-risk-application-rejection/), blemishes included. I did not see its own page, so **the Launch lead should**, and other countries have their own rules.
- **What can go wrong:** freckles and moles are nothing to be ashamed of, and the film says so by its end. No country, no flag, no real passport, and nobody is suspected of anything: she simply does not know him. A face without a mouth is eerie for a moment; the eyes stay glad.
- **Beside others:** PhotoCraft had V143 last, and V99 and V130 before it. No film of ours has a border officer who compares; V43 has a border.
- **Takeaway:** After this, you know what a healing brush does, and why not to use one on a passport photo.
- **Invitation** (`callback`): "Ever hated your passport face? Describe the photo in a chat; your cartoon keeps every freckle."

## 2. The word turned round (06, SoundCraft, Reverse)

**"Say, can he stay?" asks a girl, and behind her in the door stands a walrus. "No," says the newspaper. Then her father looks for his glasses: "Say..." She records it, and turns that one word round. It says "yes".** The walrus stays. The last "yes" is her own, and it is raining.

**Holds with three readers at the first try:** nobody foresaw the father's answer. They saw a hippo, but V146 has one, so make it a walrus (the change was shown to nobody).

- **First second:** a door filled to the frame by something wet that smiles, a very small girl before it, and a newspaper that does not look up. "Say, can he stay?" Her "say" has to be heard clearly: the end needs it.
- **The lack, by second 4:** "No." With flowers: "No." The walrus with a bow: "No." The newspaper never comes down, so he does not know what he is refusing.
- **The act, about second 9:** the glasses are on his forehead. "Say... where are my glasses?" A red light by her knee.
- **The turn:** SoundCraft, large: a thin hiss, then a thick sound that fades. One click, and it lies the other way round: it swells and ends in the hiss. We hear "say", and then his own voice: "yes". **This only works by ear, so leave a silence round each.**
- **The build:** "Can he stay?" "Yes," says his voice. He lowers the newspaper, looks at the machine, then at the walrus, who has his slippers on. He has to laugh.
- **Show this, or the end is a riddle:** he holds the machine to her, she says "Say, ..." and he presses the button. Two of three asked how her word got in there.
- **Last picture:** a warm window, and in it the father with the machine. "Who walks him when it rains?" "Yes!" says her voice. She stands in the rain, and the walrus is delighted.
- **Tried in the real app (`keys/stories-16/reverse.py`, SoundCraft 0.20.1):** `audiosuite.process` with `process: "reverse"` and `clips: [id]`; in the menu AudioSuite, Other, Reverse (read from the program, not clicked). The bounce is the clip backward, sample for sample. The clip is renamed with "-reve" at the end.
- **Does it sound like "yes"?** A speech recognizer that had to choose among eleven words chose "yes" for "say" reversed in **four of five** computer voices; the fifth (`af_heart`) became "hey". The other way, "yes" became "say" in only two of five: **so always start from "say"**. No person has listened. The two voices of the film must be chosen by ear: `am_michael`, `am_fenrir`, `bm_george`, and `bf_emma` passed.
- **Safe to say:** "Record 'say', play it backward, and it can sound like 'yes'." **Not** that it always does. By a summary of one search, [a project page of Make:](https://makezine.com/projects/audio-wordplay/) plays with the same pair.
- **What can go wrong:** a "yes" made from somebody's voice is a forgery. It stays a joke because he hears it himself, laughs, and pays her back: never let her play it to anyone else, and nothing about money or a signature. Not a word about copying voices.
- **Beside V153 and V103:** the third film in SoundCraft that lives from one sound. The garden thief and the waiter, also reversed, both rest.
- **Takeaway:** After this, you can make a recorded "say" answer "yes": play it backward.
- **Invitation** (`swap`): "Which pet did home forbid? In a chat, name the creature: your cartoon walrus arrives."

## 3. Too hot, too cold (04, paper theater; a fact to try the same day)

**He comes in from the snow, she comes from the oven, and both put a hand in the same tub. "Too hot!" "Too cold!"** A child cools one hand in the snow, warms the other on a cup, and puts both in: now her own two hands quarrel. At night the two old ones sit in the tub. "Just right."

**Holds with three readers at the first try, but narrowly:** two of three told it, and none was sure why the two are content at the end.

- **First second:** a door flies open, and a man of snow comes in, stiff as a board. On the other side a woman pulls her red face out of the oven. Between them a tub.
- **The lack, by second 4:** both put a hand in at the same moment. "Too HOT!" "Too COLD!" Each looks at the other as if at a liar.
- **The build:** he shovels snow in, she pours from the kettle, faster and faster. The water stays what it was.
- **The act, close, about second 12:** the child leaves one hand in the snow, and the other round the cup, and **waits**. The hand in the snow turns blue, the other red. Then both go in. The hands look at each other: "Hot!" "Cold!"
- **Last picture:** they climb in, in striped bathing suits, and it must be seen, since two readers thought they stood behind the tub. Then the candle burns down in three steps, the steam gets thinner each time, and each time they say "Just right." In the last there is no steam, and frost on the rim. The child puts one finger in: "Brrr!"
- **What the readers stumbled over:** why they like it now. The three steps of the candle are my answer, shown to nobody. Leave out the icicles of my drawing: old people in ice water are no joke.
- **True, by summaries of one search:** the trick with [three bowls](https://www.experimentarchive.com/experiments/water-bowls/) is John Locke's, 1690; in [one small study](https://link.springer.com/content/pdf/10.3758/BF03334826.pdf) (1982) all 21 adults and 14 children felt it.
- **Safe to say:** "The same water can feel warm to a cold hand and cool to a warm one." **Not** that you never notice water getting cold: the end is a joke, and no line may claim it.
- **To do the same day:** one hand in cold water, one in water as warm as a bath, a minute, then both in the lukewarm. Never say "hot water" or "ice".
- **What can go wrong:** nobody is right and nobody is stupid. Red and blue have to mean the hands, never the water.
- **Takeaway:** After this, you can make your own two hands disagree about the same water.
- **Invitation** (`callback`): "Who runs your bath too cold? Describe the row in a chat; both sides return, animated."

## One search for each (27 December 2026)

By summaries only; none of these films or books was seen.

- **Photo:** no film with this turn. Near: [*The Moustache*](https://en.wikipedia.org/wiki/The_Moustache_(film)) (2005), where a passport photo shows what everybody denies.
- **Word:** girls who want a hippo or an octopus are in several picture books ([*An Octopus Followed Me Home*](https://en.wikipedia.org/wiki/An_Octopus_Followed_Me_Home)); none with a word turned round.
- **Bath:** nothing near was found.

All three invitations are new by `ledger.py check`. Against the 77 `cta` lines I found in the four makers' files, the word and the bath share no four words in a row; the photo shares "in a chat your" and "a chat your cartoon" with an earlier one, so its middle needs another turn.
