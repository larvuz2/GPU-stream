# Your task

Make one vertical motion-graphics film, 1080x1920, 30 fps, from a finished script and voice. Work only in your folder and call every command from there.

- The skill to follow is in `skill/` (start with `skill/SKILL.md`, then `skill/references/pipeline.md` and `skill/references/theater.md`). Follow it as written, but for this:
  there is no person to ask and no engine to start; every `cutroom ...` command runs directly in this shell; make no cards and no previews.
  Steps 1 to 5 are done: `motion/soup/` has `script.txt`, `voice.wav`, and `timing.json`. Start at step 6.
- Style: Paper Theater (`theater`), or a project style of your own in `motion/styles/` with `theater` as its base, with kinds of your own where you need them.
- The film tells what the script says, all of it. No music, no words asking the viewer to do anything, no image or video models, nothing downloaded.
- Do not read anything under /home/user/GPU-stream/moody/sprint, nor any other folder beside yours. The renderer's source is in
  /home/user/GPU-stream/addons/modal/cutroom/scripts/motionkit if you need it; do not change it.
- About 12 minutes in all. Keep test commands under a minute each: draw stills at the frames you need instead of rendering the video again and again. Use at most two workers.
  Run the full render in the background and wait for it.
- `cutroom check` on the finished video fails here because a speech package is missing. Skip that one command; `cutroom motion check` works.
- Deliver `motion/soup/soup.mp4`, your scene, your style files, and `motion/soup/plan.md` (your plan). Look at stills of the finished film before you say it is done.

Report in under 120 words: minutes taken, what is weak, and anything in the skill that was wrong or missing.
