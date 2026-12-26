<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The video factory

Two new vertical videos an hour, from an idea to the public folder, with nobody in between. Everything is drawn,
played, and spoken by our own code on our own machine: no video model, no image model, no paid sound.

| Step | Who | Leaves behind |
| --- | --- | --- |
| 1. Premise and script | [Planner](roles/planner.md) | Three premises with a hook, what the viewer takes away, sources, beats, lines, and a call to action |
| 2. Is it worth making? | [Premise reviewer](roles/reviewer.md) | A score for each, exact changes, and the two that get made |
| 3. Picture | [Maker](roles/maker.md), one per film | `videos/<id>/`: the code, `film.json`, and a silent `picture.mp4` |
| 4. Sound | [Composer](roles/composer.md), one per film | `score.py`: real instruments, real places, and the finished `film.mp4` |
| 5. Is it good? | [Gate](roles/gate.md), one per film, who made none of it | `pass`, `fix` with the exact changes, or `drop` |
| 6. Out | `tools/publish.py` | The film, its cover, and its entry in the public feed, each downloaded again and compared |

A `fix` goes back to the maker or the composer, twice at most; then the film is dropped and its idea noted. Only a
`pass` is published. Nothing is posted to a social network from here.

## Calls to action

Every film ends on two things: a line of its own that tells the viewer they can make a video like this by chatting, and
then "moody.tools". The line is never copied and never comes from a list: the planner writes it out of that film's
own subject, and `tools/ledger.py` refuses one that shares four words in a row with an earlier one. Each belongs to one
**angle**, so that angles can be compared once the films are posted:

| Angle | What it does |
| --- | --- |
| `callback` | Turns the film's last joke or fact into the invitation |
| `reveal` | Says how this film came to be: code, no camera, made in a chat |
| `swap` | Names what the viewer would put in its place: their dog, their street, their grandmother's recipe |
| `dare` | Challenges the viewer to do it better, stranger, or shorter |
| `question` | Asks what they would make, and leaves them answering |
| `first-line` | Gives them the first sentence they could type |

`ledger.json` holds each film's premise, hook, angle, exact words, and the second at which they are said; the public feed
carries the same under `cta`, with a `link` whose `utm_campaign` is the film's id. Moody keeps that tag with a sign-up.

`reserve.json` keeps premises that the reviewer liked but did not choose, each with what to change; a planner may bring one back.

## Run it

    bash moody/sprint/factory/tools/setup.sh      # once per machine: renderers, voice, instruments, places

`round.js` is the workflow that runs one round, with these briefs as its prompts. The upload key is never in the repository.
Films and covers live in the public folder only; `videos/<id>/` here keeps the code that draws them again.
