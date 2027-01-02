/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The gallery's rich replies: an agent reply that uses every form the conversation draws, laid
 * out as the studio's conversation is, on its own stylesheet.
 *
 * `?replies` shows the sample ({@link SAMPLE}); `#reply=<text>` shows the reply that text makes,
 * for a check of one form. A word written `@tag` reads as a library tag the project has.
 * @module
 */
import { useMemo } from 'react';
import { MoodyFace } from '../../../components/Moody';
import { Prose } from '../../Prose';

/** The library tags the sample's project has. */
const TAGS: ReadonlySet<string> = new Set(['coach', 'pool']);

/** A backtick and a fence of three, which a raw template cannot write. */
const TICK = '`';
const FENCE = TICK.repeat(3);

/** A reply that uses every form. */
const SAMPLE = String.raw`## Pool Panic: where things stand

The **glimpse** is ready and @coach looks right. Here is everything Moody's Unreal tools can do, the plan, and the numbers so far.

| Tool | What it does | Time on a T4 |
|:--|:--|--:|
| ${TICK}catalog${TICK} | Takes a picture of every character and prop, makes two contact sheets, and lists the levels | 11.6 s |
| ${TICK}turntable ASSET${TICK} | A quick clip of one character or prop turning on a floor | 12.5 s |
| ${TICK}shot CHARACTER --animation --move${TICK} | Builds a sequence and a glimpse of one character.<br>Moves: push in, orbit, dolly, over-the-shoulder | 6.8 s |
| ${TICK}health${TICK} | A report of broken references, missing meshes or plugins, and log errors | 7.0 s |

### The plan

1. **Glimpse first:** a quick low-res video, in seconds
   - shown here with an estimate of how long the full render takes
   - nothing changes in the team's levels
2. **Full render** once you say so
   - [x] lighting pass
   - [ ] final 1080p render
3. ~~Re-record the voice~~ kept the original take

> [!TIP]
> Glimpses take seconds, so ask for as many as you like.

> A quote from the brief: *make the pool feel enormous*.

### How a shot is made

${FENCE}mermaid
flowchart LR
  brief[Brief] --> look{Look approved?}
  look -- yes --> shots[Generate shots]
  look -- no --> brief
  shots --> glimpse([Glimpse]) --> render[(Full render)]
  subgraph Unreal
    glimpse
    render
  end
${FENCE}

${FENCE}mermaid
sequenceDiagram
  participant P as Person
  participant M as Moody
  participant U as Unreal
  P->>M: Show me the coach
  M->>U: turntable SKM_Coach
  U-->>M: turntable.mp4
  Note over M,U: about 12 seconds
  M-->>P: The clip, in place
${FENCE}

### The math of a shot

A lens of focal length $f$ on a sensor of width $w$ sees a horizontal field of view of $\theta = 2\arctan\frac{w}{2f}$, and the camera runs at 24 frames a second.

$$
\text{frames} = \left\lceil \frac{t \cdot \text{fps}}{1} \right\rceil, \qquad \sum_{i=1}^{n} \frac{1}{i^2} = \frac{\pi^2}{6}
$$

### Code

${FENCE}python
import unreal

def place(actor: str, x: float, y: float) -> None:
    """Moves an actor, in centimeters."""
    found = unreal.EditorLevelLibrary.get_actor_reference(actor)
    found.set_actor_location(unreal.Vector(x, y, 0), False, True)  # no sweep
${FENCE}

### A page to try

${FENCE}html
<!doctype html>
<style>
  body { display: grid; place-items: center; height: 180px; margin: 0; }
  button { font-size: 18px; padding: 12px 22px; border-radius: 10px; }
</style>
<button id="b">Click me</button>
<p id="n">Clicked 0 times</p>
<script>
  let count = 0;
  document.getElementById('b').onclick = () => {
    count += 1;
    document.getElementById('n').textContent = 'Clicked ' + count + ' times';
  };
</script>
${FENCE}

### Data

${FENCE}csv
Shot,Character,Seconds,Frames
Opening,Coach Waters,8.5,204
Dive,Kid,4.0,96
Last Round,Coach Waters,52.25,"1,254"
Crowd,Extras,6,144
${FENCE}

${FENCE}chart
{"kind": "bar", "label": "Seconds per shot", "unit": "s", "data": [
  {"label": "Last Round", "value": 12.25}, {"label": "Opening", "value": 8.5},
  {"label": "Crowd", "value": 6}, {"label": "Dive", "value": 4}
]}
${FENCE}

${FENCE}slides
# Pool Panic
A comedy in four shots
---
## The coach
- Coach Waters, 52
- Afraid of water
---
## The ending
The whole team jumps in.
${FENCE}

### Media

![The pool](https://upload.wikimedia.org/wikipedia/commons/thumb/a/a0/Swimming_pool_in_Hotel.jpg/640px-Swimming_pool_in_Hotel.jpg)

[The treatment](https://example.com/files/pool-panic-treatment.pdf)

---

That's it for now. Shall I render the **Last Round** in full? It takes about 9 minutes.`;

/**
 * Reads the reply a `#reply=` address asks for.
 *
 * @returns The text, or `null` where the address names none.
 */
function replyFromAddress(): string | null {
  const hash = window.location.hash;
  if (!hash.startsWith('#reply=')) {
    return null;
  }
  try {
    return decodeURIComponent(hash.slice('#reply='.length));
  } catch {
    return null;
  }
}

/**
 * Renders the rich replies of the gallery.
 *
 * @returns The page.
 */
export function Replies() {
  const text = useMemo(() => replyFromAddress() ?? SAMPLE, []);
  return (
    <main className="mx-auto w-full max-w-[46rem] px-4 pt-6 pb-16 sm:px-6">
      <header className="mb-8">
        <p className="eyebrow">Development</p>
        <h1 className="display mt-2 text-2xl">Rich replies</h1>
        <p className="lede mt-2 text-sm">Every form an agent reply can take, as it sits in a conversation.</p>
      </header>
      <div className="flex gap-3">
        <span className="w-7 flex-none pt-0.5">
          <span className="agent-mark" title="Agent">
            <MoodyFace className="h-6" />
          </span>
        </span>
        <div className="min-w-0 flex-1">
          <Prose text={text} tags={TAGS} onTag={() => undefined} />
        </div>
      </div>
    </main>
  );
}
