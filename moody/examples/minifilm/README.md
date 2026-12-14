# Mini film examples

A photoreal vertical short made with the `cinematic` skill's short shots (`moody/skills/cinematic`) and cut by the
Cut Room's `cutroom minifilm build`. The rendered video is in `moody/web/public/media/minifilm/`, at
720x1280 for the web, with a poster (`NAME-poster.webp`); this folder keeps what it was made from:

- `plan.json`: the film as `cutroom minifilm` reads it: its look sentence, the people with the marks
  that keep their faces, and each shot with its picture, its motion, its length, its spoken line, and its
  ambience.
- `run.json`: every call that made a piece of it, in the order made, with the model, the exact prompt and
  settings, how long it took, and the file it saved, redos included; then the two builds and where the
  title font came from.

The cast sheet, the stills, the clips, the voices, and the score are not kept here, so the film cannot be
rebuilt from this folder alone: the calls in `run.json` make them again, though not frame for frame,
since the image and video models draw anew on each call.

| Folder | Story | Length |
| --- | --- | --- |
| `the-brass-token` | A night clerk lets a young woman short of her fare onto the last train; forty years later she is behind the same window. | 42.5 s |

## What the pictures and the sounds are made of

Every picture is generated: no footage, photographs, or stock images, and none of the three people is a
likeness of anyone. A cast sheet of the three (`fal-ai/nano-banana-pro`) was cut into one picture a
person, and each of the 13 stills was made with the pictures of the people in it
(`fal-ai/nano-banana-pro/edit`, or `fal-ai/nano-banana-pro` for the shots with nobody from the cast). Ten
stills were given a few seconds of small motion (`bytedance/seedance-2.5/image-to-video`, made without
sound); the other three are held stills with a slow push or pull. The six spoken lines are synthetic
speech (`google/gemini-3.8-flash-tts`; the clerk is voice Algenib and the woman, young and old, voice
Sulafat, each chosen from three tried on a test line), shown as subtitles. The score is generated
(`minimax/music-3`, instrumental), the rain and the room under each shot are made by the build from
noise, with no recording, and the title and the card are set in IM Fell English (SIL Open Font License). The web copy measures -15.2 LUFS integrated.
