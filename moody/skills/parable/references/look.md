<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The look, the voice, and the music

How a Parable looks and sounds: one picture system chosen from style frames, a picture a clause,
the product drawn into the same world at the turn, captions a few words at a time, one calm
voice, a quiet bed, and the first line on screen. The calls (`generate_image` with references
and `save_to`, library entries, a still's prompt) are the `movie` skill's: its library.md and
prompting.md, read before the first picture.

## One picture system

A Parable has one look from its first picture to its end card, kept as a style line in `@look`
and repeated word for word at the end of every prompt, as the `movie` skill's style line is.

1. **Three style frames of the hook's first picture**, each a different system (below, or a look
   of the person's own), at 9:16, each saved as its own entry under Look (`@look-crimson`,
   `@look-desert`, ...). `art-direction` can make them from the script's first line, the product,
   and the audience.
2. **One `pick` card**, each option its frame and a note of what the system is good for, with
   your recommendation in the line before it (the `cards` skill, "A pick among candidates").
3. **The chosen system's sentence becomes `@look`'s style line.** One round of changes is
   normal ("less red", "softer faces"): make the frame again and show it once more.

Choose the system by the idea's world: a thinker of antiquity suits ink and parchment; a modern
everyday effect suits a clean comic or a storybook; a strange paradox suits the dream painting.

### Systems to start from

Each is a description to write a prompt from, in the prompt's own words, never an artist's name.
A reference the person brings (their brand's illustrations, a frame they like) is a fourth
option, and the style follows it in palette and medium, never copying another maker's work.

| System | What it looks like | Good for |
|---|---|---|
| Crimson storybook | A flat ground of red painted paper over a strip of sand-colored floor; tall, thin figures in long black coats and wide hats, pale faces with dark round eyes; gouache and ink texture; one clear action a frame | Paradoxes about people, dark humor, social behavior |
| Dream desert | A muted oil painting: ochre, slate blue, and lavender under soft desert light; porous rock towers and soft melting forms; elongated quiet figures; one warm glowing object in each frame, which becomes the product at the turn | Big ideas about wanting and feeling, the most painterly look |
| Cardboard diorama | A stop-motion diorama of kraft paper and aged card; jointed figures of wood and card; bold red discs and geometric poster shapes; a film-grain border | Building, making, work, how things are put together |
| Tarot card | Every frame a card on parchment, a black silhouette figure with fine red line detail and amber glow, a patterned border, and an empty title strip (lettered in the edit, never by the model) | Fate, power, old wisdom, a thinker's line |
| Clean-line comic | Even ink outlines, flat color, light paper grain, round-nosed everyday people, one prop carried through every frame (a zipper, a jar) | Modern everyday effects, studies, a single object that carries the idea |
| Sepia ink | Aged parchment, brown ink hatching, muted tan and maroon fills, period dress | History, an episode told to its twist |
| Ink wash | Black ink and gray wash on cream paper, a loose sketch line, small figures under washes of cloud | Quiet, serious, or medical history |
| Pop psychedelic | Hot pink, magenta, gold, and teal; dripping marble and melting candles; bold underground-comic line | Provocative claims about people, a younger audience |
| Animal fable | A lamplit 1940s storybook painting of animals in clothes (a fox, a dog, a cat), warm sepia light | A fable in the old sense, manipulation, trust |
| A look of the person's own | Their brand's palette and illustration, from their files or their words | Any idea, where the brand has a look |

A photorealistic look is not a Parable: the format is illustration, and a realistic picture of a
historical scene or a person reads as a record of it, which the EU's rules on deep fakes and the
platforms' labels treat differently ([variants.md](variants.md)).

## A picture a clause

- **Literal to the noun.** Each clause gets the picture of the thing it names: "bread every day"
  is a heap of loaves, "for a month" a calendar crossed off, "a zipper" a zipper. The viewer
  hears a word and sees it.
- **An abstract line gets one plain emblem**, and each emblem is used once: a key, a cage, a
  ladder, a lamp, a missing piece, one figure turned the other way in a crowd.
- **A new picture every 2.5 to 4 seconds.** About twenty for 60 seconds, eight to ten for 25.
  The script's table already lists them ([script.md](script.md)).
- **A figure who returns is a library entry**, made as the `movie` skill's characters are
  (character-design for the candidates and the sheet), so the same girl is the same girl in
  every picture. A one-off figure needs none.
- **Composed for the frame it will be cut into**: the subject in the middle band, the top
  sixth clear for the first line on screen, and the band around 1380 px of 1920 calm enough for
  the captions.
- **No lettering from the model.** Leave signs and pages blank; the idea's name is said,
  captioned, and, where it should stand as a sign, a line of text on that clip in the edit.
- **No real person's face.** Ordinary people are invented; a historical figure from before
  photography is a figure of the period, never a portrait claimed to be them.

## The product at the turn

The product enters inside the picture world, as the answer the lesson set up, never as a cut to
a screen recording:

- **The lesson's object becomes the product.** A hand passes the thing the lesson was about (a
  piece of chalk, a lamp, a key) and it becomes the product, drawn in the same style; the
  figure from the everyday case uses it.
- **A physical product** is drawn from its uploaded photo as the reference
  (`production-design` builds its views from the photo, as the Commercials reference says), with
  the style line, so it is recognizably the real thing in the ad's medium. Show the person the
  product pictures beside the photo before they are cut in.
- **An app** is a device drawn in the style whose screen shows shapes and color, never readable
  words. The real screen, where it matters, is the person's own screenshot, either as a clip of
  its own or laid into the painted phone in FilmCraft.
- **The logo is its own file**, as the end card, a clip of the edit; never generated, never
  redrawn.

## Captions

The vertical cutter's word captions are the format's captions: at most three words on screen,
in capitals, white with a dark edge, the word being said in yellow, in the lower middle of the
frame (the `cutroom` skill's commands.md, `cut`). Leave their place and size as the cutter sets
them unless a picture's subject sits there.

## The first line on screen

The ads this format was studied in mostly ran under a card dressed as a social post: an avatar,
the name of a fan account of a famous footballer, a verification badge, and a line such as "they
lied to you". A Parable never does that:

- **No platform's interface**: no post, comment, notification, or player drawn to look like X,
  TikTok, Instagram, or any other, and no like, reply, follow, or play buttons. The platforms
  refuse fake interactive elements, and X's rules require a real, unmodified post and its
  author's permission before a post is used in an ad.
- **No borrowed account or badge**, and no invented person posting: the ad is the brand
  speaking, and the US Federal Trade Commission's rule is that an ad be recognizable as one.
- **No real person's name or face** in it, a famous one least of all, without their written
  permission.

What does the same job (the promise said in one line for a viewer with the sound off, on screen
for the whole video):

- **A first line in the brand's own voice**, in the vertical cutter's white box at the top for
  the whole video (`cut --hook 'TEXT' --hook-secs 0`): three to nine words that promise the
  lesson, not the product. "The reason you blank in exams has a name." "Why the room isn't
  watching you." Write three, recommend one, and keep the others for testing.
- **The person's own real post**, from their own account, unmodified, where they want it: as a
  picture they upload, held as the first clip for a second or two, with the hook still landing
  inside the first three seconds.
- **A title card** of the idea's name, made as a picture in the ad's style with the name set
  as a line of text in the edit, only where the person prefers it to a line at the top.

## The voice

One narrator for the whole ad, calm and even but not slow: the measured ads ran at a median of
170 words a minute (145 to 198), dry, with no room sound. Warm and assured, a teacher telling
one listener something worth knowing; never the voice of an announcer selling.

- **Choose it by ear**: `sound` reads the hook in three voices from `generate_audio`'s list, and
  the person picks on a card whose tiles play. The same `style` line every time ("calm, warm,
  assured, unhurried but brisk, as if telling one friend something true").
- **Make it in parts**, a beat a take, so a line said wrong is made again on its own, and the
  product half is made once for the product and reused in every Parable of it.
- **Never a real person's voice**, cloned or imitated, and never a narrator presented as a real
  expert.
- Laying the parts, hearing each against its text, mastering, and reading every word's time are
  the `cutroom` skill's `narrate`, `vo_master`, and `words` (commands.md), as the `motion`
  skill's pipeline lays a voice ("4. The voice").

## The music

A low ambient bed under the whole ad, instrumental: soft piano, slow strings, a held pad,
neoclassical rather than cinematic. It sits well under the voice (the edit lays music at the Cut
Room's level and ducks it under the voice) and grows fuller when the product arrives. Generate
two or three with `generate_audio(kind="music", instrumental=true)` once the length is known,
each prompt naming the second the turn comes, and let the person choose by ear. One bed a
product, reused, makes the ads recognizable as a series.
