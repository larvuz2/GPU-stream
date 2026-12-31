<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Vertical Shows

A serial drama made for a phone held upright: episodes of 45 seconds to two minutes, each opening
on a hook and ending on a cliffhanger, watched one after another. A season is made the way a film
is, by the `movie` skill, and this file says how it opens and where it differs; a show made
episode by episode in long takes is the `cinematic` skill's.

## The opening card

A show asked for as a cinematic story, one episode, or a short drama of up to three minutes is
the `cinematic` skill's movie in long takes, which opens as every production does: the brief card, the key picture, a face
for each lead, and one card with the episode's story and the look, which they lock (or the style read from the picture they posted). The character
sheets, the places, the voices, and the storyboard follow without a stop, each take is written from
its storyboard sheet, and each next episode begins from the last frame of the one before.

An episode of up to 45 seconds is one packed take: its story on the brief is a question in the
first 2 seconds, one want, a "but", a worse "but", a climax, and a cliffhanger. Its take is
written to the beat map in the `storytelling` skill's
[packed stories](../../storytelling/references/packed-stories.md).

Where a style is settled (the state's "Video style" line, a style they named, an ask whose road
is its look, material they brought, or "just make it"), there is no
picker: say in one line what
you are making and start, with the words shown. Otherwise the look is chosen on the film card and
nowhere else: one message with one line (a told story's brief card stands in for it), one picture
of their strongest moment in the style you recommend (`generate_image`, `resolution="1K"`), a
face for each lead, and the card with a `look_picker` on it (the `cards` skill has its fields).
No video is made before it is locked, and another pick redraws the picture and faces. It offers
art styles, hyper-realistic (`mf-hyperreal`) and 3D animated (`mf-3d`) first, then three to five
more, with lights and colors, that suit the show, with `"scene": "person"`. Length, frame,
platform, and audience are decided from the ask and said, never asked.

A season planned as a whole is longer work, made by the `movie` skill; after the style its first
question is where the show comes from, below.

## Longer work: where the show comes from

A season asks this first, where their words do not already say it, with one line ("A show it
is. Where does it come from?"):

```json
{
  "title": "Where does the show come from?",
  "components": {"type": "pick", "id": "story", "columns": 3, "options": [
    {"value": "script", "label": "I have episodes", "note": "Scripts, or a bible of the show", "icon": ["000000000000", "001111110000", "001000011000", "001000010100", "001000011110", "001011100010", "001000000010", "001011111010", "001000000010", "001011111010", "001000000010", "001111111110"]},
    {"value": "idea", "label": "I have a premise", "note": "Who it is about, in a line", "icon": ["000011110000", "000100001000", "001000000100", "001000000100", "001000000100", "000100001000", "000010010000", "000010010000", "000011110000", "000000000000", "000011110000", "000001100000"]},
    {"value": "scratch", "label": "Start from scratch", "note": "I pitch three shows, you pick", "icon": ["000001000000", "000001000000", "000011100000", "011111111100", "000011100000", "000001000000", "000001000100", "000000000100", "000000011111", "000000000100", "000000000100", "000000000000"]}]},
  "instant": true,
  "waits": true
}
```

| The answer | Your next turn |
|---|---|
| `script` | Ask for the text in one line. Read all of it, and answer with the premise you hear, the leads, how many episodes there are, and how each one ends. Their episodes are their story (the `storytelling` skill): their events and endings stay; hooks and cliffhangers are sharpened only in how they are told, and anything more is offered as a suggestion. |
| `idea` | Ask for it in one line. Write it back, sharper, as the show's brief; they change it there. |
| `scratch` | Pitch three shows at once: for each, the premise in a line and the last image of episode one. Ask which to make, with "Three more" as the way out. |

## What to learn, in order

1. **The premise**, from its first question: who it is about, what they want, and the reversal the
   season turns on.
2. **Episode one's hook and cliffhanger**, on the brief card, the pair you would choose: what the
   first three seconds show, and the face, threat, or question the episode ends on. The hook opens the episode's
   question and the episode answers it; the cliffhanger opens the next one's. This is the show's
   promise, so it is on the card the person locks with the cast.
3. **The leads**, two or three people: the one we follow, the one who stands in their way, and
   the one they want or fear. One sentence of look each, and one face each beside episode one's key
   picture, as for a film.
4. **The art style**, on the card episode one is locked on, unless the opening settled it.
5. **The size of the season**, on one card that opens on what you would choose. Start small: a
   pilot of three episodes proves the show before a season is made.

   ```json
   {
     "title": "The size of the season",
     "components": {"type": "stack", "children": [
       {"type": "segmented", "id": "episodes", "label": "Episodes to make first", "options": [
         {"value": 1, "label": "1"}, {"value": 3, "label": "3"}, {"value": 10, "label": "10"}, {"value": 20, "label": "20"}],
        "value": 3},
       {"type": "segmented", "id": "length", "label": "Each episode", "options": [
         {"value": 60, "label": "60 s"}, {"value": 90, "label": "90 s"}, {"value": 120, "label": "2 min"}], "value": 90}]},
     "submit": "Set the season",
     "waits": true
   }
   ```

## Where it differs from a film

| | A film | A vertical show |
|---|---|---|
| Frame | 16:9 or wider | 9:16. Compose center-weighted, faces in the upper middle, and keep the bottom fifth and the right edge clear: the platform's buttons and the captions sit there |
| Unit | The scene | The episode of a season: 60 to 120 seconds, 8 to 15 shots, each 1.5 to 3 seconds in the cut (one of up to 45 seconds is a packed take) |
| Shape | Beats over the whole running time | Every episode has all four: a hook in the first 3 seconds, an escalation with one new piece of information, a turn, and a cliffhanger in the last 5 seconds, cut on it |
| Written as | One script | A season outline (one line an episode: hook, turn, cliffhanger), then a script of one to two pages for each episode |
| Library | Everything the script names | Few places, and the leads' sheets and face entries first: close shots carry the show, so faces have to hold |
| Order of work | The whole film, stage by stage | Episode one end to end before any other: script, shots, and cut. What it teaches (the look in motion, the pace) sets the rest |
| Captions | Optional | Burned in from what is spoken, once the episode's cut is approved |

The beat table and the script form are in the `movie` skill's story.md ("Vertical show"); the
evidence for the first seconds is in [first-seconds.md](first-seconds.md).

## The default pipeline

| Stage | Who | First engine |
|---|---|---|
| Season outline, then episode scripts | You for the outline; `story`, one per episode, once the outline is approved | None |
| The leads' faces, locked with the story on the film card; then their sheets and the places | You, in one message each; `character-design` and `production-design` for more than about six entries at once | None |
| Tests: each lead in a close shot, speaking one line | `animation` | None |
| Episode one: shot list, shots | You, then `animation` | None |
| Episode one: the cut, then its captions | You with the `cutroom` skill, or the Cut Room agent | The Cut Room, when episode one's takes are selected |
| The other episodes | `story` and `animation`, an episode each, several at once | The Cut Room again, a batch at a time |

The captions come after the cut. An edit carries none, so the approved episode's render is
captioned as a copy of it, glimpse first: the `cutroom` skill's editing reference has the two
commands, under "What it does not do". The copy plays at 30 frames a second.

## The person's decisions

The look; the premise, episode one's hook and cliffhanger, and the leads' faces, on one card; the
season outline, the pilot's cut, and each batch of episodes before it is generated.

## Time

An episode is its generated seconds: its length plus the handles of its shots. A 90-second
episode is about 90 to 110 generated seconds. A season is made a batch of episodes at a time.

## What is not possible yet

- **A voice that is the same in every shot is not promised.** The video model makes each shot's
  speech with its picture. Whether a lead sounds the same from shot to shot has not been tested
  here: put a spoken line in the pilot's tests, ask the person to listen for it, and decide
  together what to do if it drifts.
- **Nothing is posted unless the person asks** (`social_post`, the video skill's rule). An
  episode's public views are a treg call (`radar.md`); its retention and other private numbers,
  they bring back.
- Everything the `movie` skill lists under the same heading.
