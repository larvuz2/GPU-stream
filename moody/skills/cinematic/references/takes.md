<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Takes, budget, and continuity

How a piece is budgeted before anything is made, how a chunk's takes are made and picked, how
the pick is made again sharper, and how each chunk carries on from the one before, across
sessions. Everything is `generate_video`, the library, and your `workspace`.

## The budget, before anything is made

Budget at the published price: $0.05 a second at 480p, $0.10 at 720p, $0.20 at 1080p, with a
reference clip's seconds billed the same as the take's own. Say it in credits, as the tools do:
`fal_model` on the endpoint `generate_video`'s `cinematic` preset names gives the price of a
second, and the approval before a video names its price. Those follow fal's live price, which
can be a temporary discount; where it is below the published price, budget at the published one
and tell the person the plan may cost less. Call the published price of one second at 480p, in
credits, P. Then, relative to P:

| What | Costs, per second |
|---|---|
| A take at 480p | P |
| A take at 720p | 2 P |
| A take at 1080p | 4 P |
| A reference clip, at the take's resolution | the same as the take's own seconds |
| Reference pictures and voices | nothing more |

Sum the planned seconds of every chunk, S, from the chunk list, never chunks times 45:

```text
low  = 2 takes x S x P  +  S x 2P   (two takes a chunk at 480p, the finals at 720p)
high = 4 takes x S x P  +  S x 2P
```

A piece of three chunks of 45, 38, and 22 seconds has S = 105: low is 420 P, high is 630 P,
plus the casting and the grids, which cost a small part of that, plus any reference clip's
seconds. Say the range in credits with what it covers ("between 420 and 630 times the per-second
price, so about N to M credits, for every chunk's takes and its sharp final"), and that 1080p
finals would add another 2 S P. The person approves the budget with the story; write it in
`cast.md` and keep the spent total there, from the cost each result reports.

## A chunk's takes

1. **Pre-flight** (the skill's checklist), silently.
2. **Say it** in one line: how many takes, their seconds, the price, and how long each takes
   (about 3 to 4 minutes for 2 seconds, 7 to 8 for 18, around 15 for 45, at 480p). The person
   approves each video on the page, unless they chose to always allow it; with several takes,
   say that "always allow" on the first lets the others run.
3. **The first take with dialogue** in the piece is made alone and heard before any other:
   ask the person to listen for whether each voice matches its reference and whether any music
   came in. Where either is wrong, change one thing (prompt.md, "Fixing a take") before more.
4. **Generate** two takes, or three or four for a chunk that carries the story's turn, each a
   call of its own with the same prompt and references, saved as `@p1-c02-a`, `@p1-c02-b`, and
   on. Record what made each:

   ```text
   library_upsert(section="Takes", name="P1 C02 take A", tag="@p1-c02-a",
     metadata={"chunk": "P1 C02", "take": "A", "prompt": "...", "references": ["@mara", "..."],
               "seconds": 45, "resolution": "480p", "cost": "...", "status": "candidate"})
   ```

5. **Look** at each with `library_look`: four frames are enough to see a wrong face, a crossed
   line, text, or a missing character. Drop such a take before you show it, and say why.
6. **Show** the rest on one card, and tell the person what to watch for: pick on performance,
   not on picture quality, since the winner is made again sharper. Watch whether the people
   look like they mean it; whether the turn lands (where it falls, in seconds); whether the
   lines are said by the right person and sound like them; whether the hands and the eyes do
   what the story needs; whether the end pulls toward what comes next.

```json
{
  "title": "Chunk 2: which performance?",
  "components": {"type": "stack", "children": [
    {"type": "video", "src": "a", "caption": "A"},
    {"type": "video", "src": "b", "caption": "B"},
    {"type": "pick", "id": "take", "columns": 3, "options": [
      {"value": "@p1-c02-a", "label": "A", "note": "She turns late, harder"},
      {"value": "@p1-c02-b", "label": "B", "note": "Quieter, he hesitates"},
      {"value": "none", "label": "Neither", "note": "Try again"}]},
    {"type": "field", "id": "note", "label": "What should be different?", "lines": 2, "when": {"take": "none"}}]},
  "submit": "Use this performance",
  "waits": true,
  "media": [{"name": "a", "tag": "@p1-c02-a", "kind": "video"}, {"name": "b", "tag": "@p1-c02-b", "kind": "video"}]
}
```

Say in a sentence before the card which you recommend and the moment that decides it ("In B,
watch his hand drop at 0:40"). "Neither" leads to one change (prompt.md, "Fixing a take") and
one or two new takes, priced first.

## The final

The picked take is made again at 720p: the same prompt, the same references, the same
`duration_seconds`, saved as `@p1-c02-final`. Before the call, say its price and that it is a
new performance of the same plan, which may differ from the take they picked. Show it beside
the pick and ask whether it keeps what they liked. If not: another 720p final, or the 480p take
as the final, their choice. 1080p only when the person asks, after its price (twice the 720p).

Mark the picked take `status: "selected"`, the others `rejected`, and the final
`{"status": "final", "from": "@p1-c02-b"}`. Write the final into `cast.md`'s chunk row.

## From one chunk to the next

Chunks cut together as one film only if each starts where the last one ended. For every chunk
after the first:

- **The same tags**: the cast sheets for the costume they wear now, the face entries, the props,
  the location plate, and the voices, with the same "take this, ignore that" lines from
  `cast.md`.
- **The same sides of frame** for the same pair, chunk after chunk.
- **The previous final's last frame** as an image reference, which costs nothing:

  ```text
  engine_import(engine_id="workspace", tags=["@p1-c02-final"])
  workspace("mkdir -p frames && f=$(ls library/p1-c02-final/* | tail -1) && ffmpeg -loglevel error -y -sseof -0.2 -i \"$f\" -frames:v 1 -update 1 frames/p1-c02-end.png")
  library_keep(engine_id="workspace", path="frames/p1-c02-end.png",
    save_to={"section": "Frames", "name": "P1 C02 end", "tag": "@p1-c02-end"})
  ```

  It also goes into the next chunk's storyboard grid, so its first panel continues it.
- **A short reference clip of the end**, only where motion has to carry over (a walk, a fall, a
  car in motion): the last 2 to 4 seconds of the previous final, billed at the new take's
  resolution for every take that uses it. Say that before you use it.

  ```text
  workspace("mkdir -p clips && f=$(ls library/p1-c02-final/* | tail -1) && ffmpeg -loglevel error -y -sseof -3 -i \"$f\" -an -c:v libx264 -crf 18 clips/p1-c02-tail.mp4")
  library_keep(engine_id="workspace", path="clips/p1-c02-tail.mp4",
    save_to={"section": "Frames", "name": "P1 C02 tail", "tag": "@p1-c02-tail"})
  ```

  In REFERENCES: "@p1-c02-tail - The end of the chunk before. Continue its motion from its last
  frame; do not repeat it."
- **Sound across the join**: name the same room tone and weather in SOUND as the chunk before.

## Across sessions

A new session starts from `cast.md` and the library, never from memory: read `cast.md`, then
`library_list` to check every tag it names still has its media, before you write a prompt. A
character whose look changed mid-story is a new entry and a new row, never a changed one.

## To the edit

When every chunk of a piece has its final, the person says to cut it. Read the `cutroom`
skill and follow it: the finals in chunk order by their tags, the delivery size of the film's
frame, captions where they want them (burned in for vertical), and music laid there, since no
take carries any. Each final has no handles beyond its own seconds; the cut between chunks is
at their joins.
