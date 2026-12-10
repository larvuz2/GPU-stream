<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Casting: every reference before anything moves

How each character, costume, prop, location, and voice becomes a library entry that every later
generation names, and how the cast list keeps what each is for. Nothing here needs an engine:
the library tools, `generate_image`, `generate_audio`, cards, and your `workspace` for the list.

## The rule

Nothing is animated until every reference of the chunk exists and the person approved it. A
take made from a guess about a face is a whole take lost, minutes of waiting; a face fixed
first is one picture.
Once an entry exists, every generation that shows it names its tag; you never describe from
memory what a reference can show. Entries that do not depend on each other (two characters, a
plate and a prop, the voices) are cast by subagents in parallel, one each, in one step; you
brief each with this file's recipe for its kind, and the person picks from their candidates.

## Sections and tags

Set the sections once the story is approved:

```text
set_library_sections(sections=["Cast", "Voices", "Props", "Locations", "Storyboards", "Takes", "Finals", "Frames", "Archive"])
```

A tag is `@` and lowercase letters, digits, and dashes; it is unique, never reused, and never
changes. The scheme below holds for a project of many pieces and many sessions: every tag says
what it is without opening it.

| Entry | Section | Tag | Example |
|---|---|---|---|
| A character's sheet, first costume | Cast | the name | `@mara` |
| A costume, age, or state of them | Cast | the name, then what differs | `@mara-wet`, `@mara-age8`, `@mara-gown` |
| Their face, for close shots | Cast | the name, `-face` | `@mara-face` |
| A candidate look | Archive | the name, `-look-`, a letter | `@mara-look-b` |
| A voice | Voices | the name, `-voice` | `@mara-voice` |
| A candidate voice | Archive | the name, `-voice-`, a letter | `@mara-voice-b` |
| A prop | Props | its name | `@locket` |
| A location plate | Locations | the place, then the light | `@kitchen-night` |
| A chunk's storyboard | Storyboards | piece, chunk, `-board` | `@p1-c03-board` |
| One panel of it | Storyboards | the board's tag, the panel | `@p1-c03-board-4` |
| A take at 480p | Takes | piece, chunk, take letter | `@p1-c03-b` |
| The chosen take made again | Finals | piece, chunk, `-final` | `@p1-c03-final` |
| The last frame of a final | Frames | piece, chunk, `-end` | `@p1-c03-end` |

`p1` is the piece: an episode of a drama, or a part of a long sequence. `c03` is the chunk, in
order, two digits. A chunk inserted later takes the next free number and its place in
`cast.md`'s order; tags are never renumbered.

Check `library_list` before you make an entry, so there is never a second `@mara`. A reference
to a tag sends the entry's newest media, so a variant is always an entry of its own.

## A character

The movie skill's library reference has the long form; here it is in short, each step one call
or one card.

1. **Describe** with the person, in one sentence of how they look, and make the entry:
   `library_upsert(section="Cast", name="Mara", tag="@mara", description="Mara, 34, close-cropped black hair, a small scar through the left eyebrow, a red knee-length raincoat", metadata={"approved": false})`.
2. **Candidates**: three photographic portraits that differ within the sentence, each its own
   call saved to Archive as `@mara-look-a`, `-b`, `-c`, at `aspect_ratio: "3:4"`. Realistic, a
   real person's skin and light, plain gray ground.
3. **The pick**, on a card (below). None of them: change the sentence with the person, make
   three more.
4. **The sheet**: with the pick as the only reference, a turnaround of front, three-quarter,
   profile, and back, full body, same clothes in every view, plain mid-gray, even light, 16:9,
   saved into `@mara` with `look: true` so you can check every view is there.
5. **The face**: a 1:1 close-up from `@mara`, saved as `@mara-face`.
6. **Approval**: ask "Is this Mara?" On yes, `metadata: {"approved": true, "picked_from":
   "@mara-look-b"}` on both, `status: "rejected"` on the other candidates.
7. **Each other age or costume** the story uses: from `@mara`, change one thing and say what
   stays ("the same woman, same face and hair, now in a black evening gown"), saved as its own
   entry, approved the same way.

The pick card:

```json
{
  "title": "Who is Mara?",
  "components": {"type": "pick", "id": "mara", "columns": 3, "options": [
    {"value": "@mara-look-a", "label": "A", "image": "a", "note": "Sharper, wary"},
    {"value": "@mara-look-b", "label": "B", "image": "b", "note": "Older, tired eyes"},
    {"value": "@mara-look-c", "label": "C", "image": "c", "note": "Softer, quick to smile"}]},
  "submit": "Cast her",
  "waits": true,
  "media": [{"name": "a", "tag": "@mara-look-a"}, {"name": "b", "tag": "@mara-look-b"}, {"name": "c", "tag": "@mara-look-c"}]
}
```

Before the card, say in a line which you recommend and why. The notes say what differs, in
plain words, never in camera terms.

## A prop

Only props the story turns on: what a hand holds, gives, hides, or breaks. Clean views on plain
light-gray ground, soft light, no hands, `aspect_ratio: "1:1"`, saved as `@locket`. One more
held in a hand for scale, as its own entry, when a chunk shows it in close-up. Show it; the
person approves it with a yes.

## A location plate

One per place and light. The plate is the place empty, at 21:9 whatever the film's frame,
because a wide plate shows the whole layout the camera will move through. State in the prompt
the time of day, the key light, where it comes from, and the practical lights in the room: the
light of the plate is the light the takes will copy. A 21:9 plate needs the `best` model (the
default) or `storyboard`; `cheap` returns 16:9 when asked for 21:9.

```text
generate_image(prompt="Empty small apartment kitchen at night, third floor, photographed as a film set. One amber
  pendant lamp over a worn wooden counter is the key light, from above; cold blue light from a rain-streaked window
  on the right; a back door on the left wall. Wide establishing view from the doorway at eye level, 24mm, deep
  focus. Realistic, cinematic, no people, no text.",
  aspect_ratio="21:9", save_to={"section": "Locations", "name": "Kitchen, night", "tag": "@kitchen-night"})
```

Show two plates for an important place as a `pick` card of pictures, or one for a minor place
with a yes. Write into its metadata which wall is frame left and which frame right in the
master: STAGING reads it.

## A voice

Every speaking character gets a voice the person picks by ear, before any take. A voice is a
short clip, 6 to 12 seconds, of that character speaking in their range: a line the character
might say that is not in the script, so the take does not repeat it. The video model takes at
most 45 seconds of reference sound in one call, so short clips leave room for every speaker.

**Generated.** Three candidates, each its own call and its own entry in Archive, one voice
each, the same words and the same direction:

```text
generate_audio(kind="speech", prompt="I told you I'd wait. I didn't say I'd wait forever. So, are you coming in, or not?",
  voice="Kore", style="a woman in her thirties, low and unhurried, a slight rasp, tired but steady",
  save_to={"section": "Archive", "name": "Mara, voice B", "tag": "@mara-voice-b"})
```

Choose three of `generate_audio`'s voices that could fit (age, weight, warmth), and keep the
style line identical so only the voice differs. Then the card, whose files say `"kind":
"audio"` (a tag's file is otherwise taken for a picture):

```json
{
  "title": "Mara's voice",
  "components": {"type": "pick", "id": "voice", "columns": 3, "options": [
    {"value": "Leda", "label": "A", "audio": "a", "note": "Lighter, quicker"},
    {"value": "Kore", "label": "B", "audio": "b", "note": "Low, steady"},
    {"value": "Despina", "label": "C", "audio": "c", "note": "Warm, a little rough"}]},
  "submit": "This is her voice",
  "waits": true,
  "media": [{"name": "a", "tag": "@mara-voice-a", "kind": "audio"}, {"name": "b", "tag": "@mara-voice-b", "kind": "audio"},
            {"name": "c", "tag": "@mara-voice-c", "kind": "audio"}]
}
```

On the pick, make the voice entry itself with the picked voice and the same style, so the tag
the takes use is the plain one: the same call with `save_to={"section": "Voices", "name": "Mara,
voice", "tag": "@mara-voice", "description": "Kore; a woman in her thirties, low and unhurried,
a slight rasp"}`. The entry holds only that sound, so its tag sends the sound to the video
model; never put a voice into the character's picture entry, whose tag sends the picture. The
person hears it in the conversation; mark the candidates `status: "rejected"`.

**Uploaded.** The person may record the voice, or have a performer record it. Ask with a card
that offers both ways: a `pick` of "I'll record it" and "Make one with me", with an `upload`
(`accept: "audio"`, `section: "Voices"`) shown when the first is chosen. The clip is a wav or an
mp3 of 2 to 45 seconds; 6 to 12 is best. Ask whose voice it is: only the person's own, or one
whose owner agreed. The upload answers with the entry the file became; that entry's tag is the
character's voice from then on (no tool renames a tag), so write it into `cast.md` as given.

A voice is part of the character: write its tag into the character's metadata
(`"voice": "@mara-voice"`) and into `cast.md`.

## The cast list

`cast.md` in the project's folder is the project's memory across sessions. Write it with
`workspace` after every approval, and read it before every storyboard and every prompt. With a
repository linked, `github_save` it too.

```markdown
# The Key - cast list

Premise: a woman waits all night for the brother who left; he comes back for the one thing she kept.
Shape: vertical, 9:16. Pieces: P1 (episode 1).

## Cast
| Tag | What it is | Take this, ignore that | Voice | Side |
|---|---|---|---|---|
| @mara | Mara, 34, red raincoat | Face, hair, build, and costume only. Ignore the gray background and the pose. | @mara-voice | frame left |
| @mara-face | Mara's face | Facial features only. Ignore the lighting and the background. | | |
| @jonas | Jonas, 41, soaked field jacket | Face, build, and costume only. Ignore the gray background and the pose. | @jonas-voice | frame right |

## Voices
| Tag | Whose | Take this, ignore that |
| @mara-voice | Mara | Voice, pitch, and manner only. Ignore the words. |

## Props
| @locket | Tarnished silver locket, 3 cm | Shape and material only. Ignore the background. |

## Locations
| @kitchen-night | Kitchen, night | Environment, layout, and light only. Never copy its framing. Window frame right, back door frame left. |

## Chunks
| Chunk | Seconds | What happens | Board | Final | End frame |
|---|---|---|---|---|---|
| P1 C01 | 45 | Mara waits; the knock; she does not open | @p1-c01-board | @p1-c01-final | @p1-c01-end |
| P1 C02 | 38 | Jonas in the doorway; he asks for the locket | @p1-c02-board | | |
| P1 C03 | 22 | She opens the locket; it is empty | | | |
```

The "take this, ignore that" line of each tag is written once here and copied word for word
into every prompt's REFERENCES. "Side" is the side of the frame the character keeps in every
chunk they share with another (prompt.md, STAGING).

## The person's own pictures

A photograph of a real person, place, or thing becomes a reference like a generated one,
through a card with an `upload`. Before a real person's likeness, ask whose it is and whether
they agreed; before a brand's mark, whether it is the person's. Without that, make a character
of your own instead.
