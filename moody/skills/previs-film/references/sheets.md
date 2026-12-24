<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The sheets

Every picture is made with `generate_image` and kept in the library with a tag that matches its
object in the plan.

1. **The face**, one a person: head and shoulders, plain ground, calm, even light, `aspect_ratio`
   "3:4". It is the only picture that shows the face, so the face never drifts.
2. **The body, without the head.** Make an ordinary turnaround of the same person (front,
   three-quarter, profile, back, full body, plain gray, 16:9) from the face picture, look at it
   (a maker's patch on a garment comes off now: the `cinematic` skill's casting.md, "Clothes no
   maker is known by"), then cut the heads off with the picture itself, never by asking the model
   to leave them out: asked for a headless figure, it leaves a chin and may change the body.

   ```bash
   ffmpeg -v error -y -i library/traveler-turn/turn.jpg -vf "crop=iw:ih*0.765:0:ih*0.235" -q:v 2 sheets/traveler-body.jpg
   ```

   Look at the result and move the 0.235 until no chin or hair is left and the collar stays.
   Keep it with `library_keep` as the tag with a `-body` ending.
3. **Props** that a hand holds or the story turns on: one picture each from two or three angles
   on a plain ground.
4. **Places**: one picture, empty of people, the light already right.

Show them once together and ask only whether the person looks right. A film with several shots of
one person needs no more than the face and the body.
