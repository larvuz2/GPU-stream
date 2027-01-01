<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Animated ads

A product or a brand told in one of the looks above: a painted story that ends on the jar, a
3D character who loves the shoe, a cutaway of how the watch works, a one-take through the
café. The product has to be exactly the person's own, so it is never described from memory.

## What is different

- **The product comes from the person**: photos of it, uploaded or attached, each a library
  entry. The hero keyframe and every take carry those photos as references, first, and the
  prompt says what must not change: its shape, its proportions, its colors, its label's layout.
- **A logo and the words on a label are not drawn by the model**: it misspells and redraws them.
  Keep the product's own label out of close view in the takes, or turned away, and lay the real
  logo and the words over the final in code or in the Cut Room. A generated logo is a concept,
  never the brand's.
- **The length is fixed to the second** where the ad will run somewhere; the `video` skill's
  Commercials reference has the lengths and how an ad is cut.
- **No real person's face**, and no other brand's products or marks in the frame.
- **The brand from their website.** Where `brand_kit` is among your tools, ask for their
  website, optional, with the product's photos; given one, read it before the hero keyframe,
  confirm the kit on one card, and build with it (the `brand` skill): its hex values in the
  look's colors line, its logo file laid over the final. Where the turn's state already carries
  a brand kit, use it and do not ask.

## The sheet

The product from its photos, cut out on transparency, and turned around where it is seen from
more than one side (sheet.md); the hero keyframe of the ad's best moment in the chosen look,
the product in it from the cutout. Approval is an `ask_user` card.

## Making it

The look's own reference for how it moves (painted.md, character.md, cutaway.md, one-take.md, or
action.md), with the product's cutout first among the references. The first three seconds are an
event and its result, never the product: seen first it reads as an ad, so it arrives as the answer.
The last beat holds the product still, well lit, in the middle of the frame, with empty space for
the real logo laid over it later.

## An example

A 15-second painted ad for a jar of honey, from references (`@jar-cut`, `@jar-turn`,
`@meadow-plate`, `@hero`):

```text
@jar-cut - the honey jar: its exact shape, glass, lid, and color; keep it as it is. @jar-turn - the same jar from
the side and back. @meadow-plate - a meadow at morning, empty. @hero - the look and the paint only.
0-5 s: Close, at grass height in a morning meadow. A bee dives into a clover head at center; the stem bends double,
springs back, and flings the bee out with a fat golden drop that splats on a flat stone below and starts to run. The
bee shakes itself in the air. Foreground, soft and tall: clover at both edges. Far: a low hill and a pale sky; grass
moves in waves out of step, a cloud's shadow crosses the hill, seeds float up from the right.
5-10 s: Hard cut, closer and looking down: the drop has grown to a ribbon of honey that winds in from the top left and
pours into the open jar @jar-cut on the stone at center, folding on itself as it lands; the lid lies bottom right. A
petal turns on the air, the clover shadows sway across the stone, the bee circles once behind.
10-15 s: Hard cut: the jar alone in the middle of the frame, lid on, sunlight through the honey, slow bubbles rising
inside; grass nodding behind, soft; a tiny bee crossing far right to left; clear space above it.
Camera: still for the dive, with a short push to the drop; a gentle push toward the pour; a barely perceptible push on
the last shot.
Look: watercolor washes, pencil lines underneath, white paper showing through. Colors: meadow #9BBF6A, honey
#E8A321, sky #F6E7C1, shadow #5A4A3A.
Sound: a bee's hum that stops in the flower, the stem's twang, the drop's splat, honey pouring softly, the lid's small
clink. No voice.
Music: 0-2 s, none; 2-10 s, a light fingerpicked guitar from the splat; 10 s, it settles; 13-15 s, one warm closing
chord.
Constraints: the jar keeps its exact shape and color in every shot; its label faces away. Keep the hand-painted look
in every frame. No text, no logos, no subtitles, no watermark.
```
