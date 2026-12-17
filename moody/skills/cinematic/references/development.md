<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Development: the story, the people, and the look, agreed first

Every cinematic production (a film, a commercial, a series or a music video, a directed
sequence; not a quick single clip) is talked through before anything is drawn or rendered. The
person sees their film in words first, then in pictures in its real look, and only then in
motion. `media_route` returns the `development` route for a film, a commercial, a series, or a
music video until the person has agreed on the story, the characters, the art style, and the
places; call it again with `developed=true` once they have.

The order is always the same: **development, look, storyboard, takes**. A plan card for the film
lists them in that order, then the edit and the delivery.

## 1. The treatment

Your first reply is a short treatment in plain prose, in the person's language, that fits on a
phone screen. It has, in this order:

- **The story** as you understood it, in a few lines: who, where, what goes wrong, how it ends.
- **Each character**: who they are, their age, how they look, what they wear, how they sound,
  and what they want.
- **The art style**: one direction you recommend, named in plain words ("painterly realism",
  "a hand-drawn watercolor look"), with what it means for the light, the color, the lens, and
  the texture; then two other directions, a line each.
- **The places**, a line each, with their time of day.
- **The tone**, in a line.
- **The format**: the length, the frame, and how it splits into parts.

It ends with one plain question that invites their reaction ("Does this feel like your film, or
would you change someone or the look?"). This is a message, not a question card: no `ask_user`
and no pick card here. Cards are for later, where the continuity of a big project needs a pick,
like a face for each character.

What the person brought decides what you read rather than write:

- **A script or a story**: the story and the characters are read from it, never invented over
  it. Their lines stay theirs. A gap you fill (an age, a costume) is said as your suggestion.
- **A picture for the style**: the style is read from it (its medium, palette, and light), and
  the two alternatives are what it could lean toward.
- **"Go", "you choose", "just make it"**: the person asked for it made without stopping
  (`direct=true`). Tell the treatment rather than ask it: the same parts, stated as your choices
  in the message that starts the pictures, and go on without waiting.

## 2. Their reply

Take their notes, and show again only what changed. When they agree, or their notes leave
nothing open, call `media_route` with `developed=true` and write `cast.md` (casting.md, "The
cast list") with the premise, the frame, the look line in the agreed style, and the cast. The
look line is the art style as one sentence, said word for word in every picture and take after.

## 3. The look in pictures

The first pictures the person sees are in the film's real look, never gray shapes:

- **The cast**: candidate portraits for each character on the pick cards of casting.md, in the
  look line. Short shots make their one cast sheet instead.
- **A style frame for each key place**: its location plate (casting.md, "A location plate"),
  made in the agreed look with its light and time of day. It shows the place and the style at
  once.

Send them in one message. The person locks a face for each character and says the look holds;
a style frame that misses the look is made again before anything else. Their lock is the look
of every sheet, storyboard, and take.

## 4. The storyboard, then the takes

Each part's storyboard sheet is made in the locked look (storyboard.md) and shown in one message
with a plain line inviting changes. The takes follow, and the edit, as the skill says.

A camera rehearsal in gray shapes (motion-guide.md) is not a step of this order. It is made only
when the person asks to rehearse the camera and the timing, after the cast and the look are
locked.

A later episode of a show already developed keeps its `cast.md`, cast, and look: its treatment
is the episode's own story in a few lines, and a new character or place is the only new picture.

## The direct route

With `direct=true` nothing waits on the treatment, and the look still comes before motion: the
message that starts the work states the characters and the style chosen, and the cast and a
style frame are shown before any take.

## An example treatment

Written here in English; you write it in the person's language.

> **The Keeper's Dog.** On her last winter at the lighthouse, Edda finds a soaked dog in the
> boathouse after a storm. The supply boat could take it back to the mainland; she keeps finding
> reasons to say no. In the last scene the boat leaves without it.
>
> **Edda**, 61, the keeper: wiry, a weathered face, short gray hair, a navy sweater with patched
> elbows, rubber boots. Speaks little, low and dry. She wants to finish the season alone, and
> finds she does not.
> **The dog**: young, brown, one white ear, all ribs. It wants warmth, and then her.
> **Tomas**, about 45, the boatman: broad, yellow oilskins, loud and kind. He wants to do the
> right thing and take the dog home.
>
> **The look**: painterly realism. Cold blue-gray sea against warm amber lamplight, the camera
> low and close on a 35 mm lens, soft film grain. Or a hand-drawn watercolor look, soft edges on
> paper; or stark black and white, like an old newsreel.
>
> **Places**: the lamp room at night; the boathouse after the storm; the jetty on a windy morning.
> **Tone**: quiet and warm, with one moment of fear in the storm.
> **Format**: 90 seconds, vertical 9:16, in two parts: the storm and the finding; the boat and
> her choice.
>
> Does this feel like your film, or would you change someone or the look?
