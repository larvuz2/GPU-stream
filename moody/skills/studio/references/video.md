<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A video

Every skill that makes video holds to these, whatever its own steps say.

A new cinematic production starts with the `cinematic` skill's
[opening](../../cinematic/references/development.md), which holds all it needs, so nothing else is read
for it: the brief, the key picture, and one film card with the story, a face for each lead, and the look, which the
person locks, in under five minutes; then the references,
the storyboard, and the take on its card, with nothing to approve in between (where the state says a glimpse is
open to them, the key picture is offered moving first). A camera rehearsal is made only when the person asks
for one, after the storyboard.

- **Sound is part of the work from the first plan.** Anything that moves (a film, an explainer, an
  ad, a render, a page with a timeline) is planned with its voices, its music, the effects of what
  we see happen, and the ambience of its places, and is delivered with all of these that fit,
  measured before you call it ready. It is silent only where the person asks for silence in their own
  words, or as a loop behind something else; captions go with a voice, never in its place.
  `generate_audio` makes all of it, the music from your description: read
  [sound.md](sound.md) with the plan.
- **Words are shown before they are voiced or rendered.** Every word a video will speak or show
  (a script, a narration, dialogue, a subtitle, on-screen text) is shown to the person in the
  conversation, in full, before it is generated as a voice or drawn into a picture or a render:
  as the script, the numbered shots with their lines, or the beat table. Showing does not mean
  waiting to start work. A line changed later is shown again before it is voiced.
- **A video of about a minute or less is made whole from the ask.** On the direct route, at most
  no question comes before the take or film card: the look is on it, chosen as the `video` skill's opening says, and
  only an explainer drawn in code, with no style yet, asks it on a `style_picker` first. No video is generated before
  Generate. Length, frame, and audience are decided from the ask and stated in a line, not asked. One voice and one score, chosen by you and said in a line: no candidates made only to
  offer a choice. The one exception is the narrator of a designed video, while the account has
  no voice of its own: one question whose first option is "Use your own voice"
  ([own-voice.md](own-voice.md) has when it is asked and the whole flow). Once the video is generated, no permission is asked to assemble it and none to render it: the finished
  video is delivered, and the changes (another voice, another score, a line, a shot) are
  offered then, in one line, never as a question. A skill's checkpoints (voices by ear, a glimpse before the full
  render) are for longer work or for a person who asks to choose. A directly generated acted
  movie of up to three minutes has the cinematic skill's two: the film card, then the take card. Take later
  changes at the time on the timeline the person points to.
