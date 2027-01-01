<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The narrator, and the person's own voice

Who narrates a designed video, and how the person's own voice becomes one of the voices: the
one question, the reading card, every way a recording comes in, making the voice, and using it
from then on. It serves every video with a narrator rather than acted dialogue: `motion`,
`code-film`, `hyperframes`, `shaders`, and the `video` and `studio` rules they share. A film
with actors (`cinematic`, `movie`, an animated short) casts its voices its own way and never
offers this.

## When the question is asked

The narrator is one question, asked at most once in a project, when all of these hold:

- the video has a narrator (a voice over pictures, not characters speaking);
- the account has no voice of its own yet: the turn's state has no line "Your own voices";
- the person did not say to just make it, did not name a voice, and did not bring a voice-over
  of their own (that recording is the narration, used as it is).

Otherwise nothing is asked. Where the account has a voice of its own, it narrates, and the line
that starts the work says so in a few words ("Narrated in your voice."). Where they said to just
make it or named a voice, use the voice you would choose or the one they named.

Ask it after the style is settled, at the end of the message that shows the script, once you
have started what does not wait on the voice (the style's directions, the stills). In longer or
directed work it comes before voices are compared by ear; a person who picks a stock voice there
hears the takes as the skill says. A person who picked a stock voice is not asked again in this
project.

## The question

One `ask_user`, in the person's language. The first option is always "Use your own voice"; then
two or three stock voices, each described in a few plain words, never by a model's name:

```text
ask_user(question="Who should narrate it?",
         options=["Use your own voice", "A calm, warm voice", "A bright, upbeat voice", "A deep, steady voice"],
         recommended="A calm, warm voice")
```

Pick each stock voice from `generate_audio`'s `voice` values for the script and the audience, and
keep which description is which. "Use your own voice" is never the recommended option: a question
left unanswered goes on with the recommendation, and nobody should be waited on for recordings
they did not choose to make. Recommend the stock voice you would choose.

## The reading card

On "Use your own voice", write three short paragraphs for them to read aloud (below) and show
them on one card: each paragraph under a heading of a word or two, a slot under it that records
or takes a file, and one Send. Every word on it is in their language:

```text
show_ui({
  "title": "Read these aloud",
  "components": {
    "type": "stack",
    "children": [
      {"type": "text", "tone": "muted", "text": "Press Record and read each one in your own way. Mistakes are fine."},
      {"type": "stack", "label": "Calm", "children": [
        {"type": "text", "text": "<paragraph 1: calm and explaining, about 20 to 30 seconds>"},
        {"type": "upload", "id": "para_1", "accept": "audio", "record": true, "section": "Voices", "required": true}
      ]},
      {"type": "stack", "label": "Excited", "children": [
        {"type": "text", "text": "<paragraph 2: bright and excited>"},
        {"type": "upload", "id": "para_2", "accept": "audio", "record": true, "section": "Voices"}
      ]},
      {"type": "stack", "label": "Warm", "children": [
        {"type": "text", "text": "<paragraph 3: warm and questioning>"},
        {"type": "upload", "id": "para_3", "accept": "audio", "record": true, "section": "Voices"}
      ]}
    ]
  },
  "submit": "Send",
  "waits": true
})
```

Only the first slot is `required`, so one recording of all three paragraphs can go in it; every
slot starts empty, so the card waits for them. A paragraph holds no `{` or `}`. Where the browser
cannot record, each slot takes a file instead, with no error.

Before the card, one line: "You can also attach recordings or paste a link here." Nothing else:
no instructions on microphones, rooms, or formats unless a first try comes back poor.

## Writing the three paragraphs

Write them fresh for this person: in their language, about their own topic (the video's
subject), so the words are ones they would really say. Each takes about 20 to 30 seconds to read
at an easy pace: about 55 to 75 words in English, some 200 in all; in another language, what
reads in that time. Three moods, so the voice learns how they open, how their energy rises, and
how they pronounce their subject:

1. **Calm and explaining.** It opens on a plain statement and keeps an even pace, with a number
   and the hard words of the topic: its names, its terms, a loanword.
2. **Bright and excited.** It opens on an exclamation, with short sentences and a list.
3. **Warm and questioning.** It opens on a question, has a pause (an ellipsis), something said
   in quotes, and ends on a question.

Natural sentences, the way one person tells another: a question, an exclamation, a list, a
number, a name or two. Nothing tongue-twisting, no rows of hard sounds, nothing personal, and
nothing they would be embarrassed to read aloud. Nothing that claims to be about them ("my
neighbor", "my company").

An invented example, for a video on how bees keep their hive cool:

> A honeybee colony, Apis mellifera, keeps its brood at about thirty-five degrees Celsius, summer
> or winter. On a hot afternoon that takes real work. Some workers fly to a nearby stream and
> carry water home. Others spread the droplets thin across the wax comb, where they evaporate and
> cool the air. And a row of fanners at the entrance beats its wings to pull the warm air out,
> about two hundred times a second.

> Now picture this! Forty thousand bees, one scorching afternoon, and not a single air
> conditioner. Nobody panics. They split the job three ways: water carriers, fanners, and the
> quiet ones who simply sit still and soak up the heat. And it works! Inside the comb the
> temperature barely moves, even when it is thirty-eight degrees outside. Honestly, it is some of
> the cleverest teamwork in the whole garden.

> So what does that mean for you, if you keep a hive, or just love watching one? Maybe... leave
> a shallow dish of water nearby, with a few pebbles so nobody drowns. A beekeeper in Vermont
> once put it simply: "Give them water, and they will handle the rest." Next time you hear that
> low hum at the entrance on a summer evening, will you stop and listen for a moment?

## Any way in

Take the recordings however they come:

- **Recorded in the card**: each slot comes back as `{tag, name, kind}`, a library entry, or
  `null` where it was left empty. Pass the tags that came back, in order.
- **Attached in the chat**: any sound file, or a video with them speaking, is a library entry
  under the tag the attachment gave.
- **A link** (a voice memo shared from their phone, a cloud drive share link): the link itself is
  a sample; it is fetched for you.
- **A file on your workspace** (one you downloaded or cut): its path in the project folder.

A recording of the card's paragraphs, however it comes (the card, a file, a link), needs no
question: it goes with `script`. A recording that is not them (an old voice memo, a talk) gets one
plain line first, and nothing is made until they say yes:

```text
ask_user(question="Is this your voice?", options=["Yes, it's me", "No"])
```

No `recommended` on it, so it waits for them.

## Making the voice

A voice is made only on the person's own word: they picked "Use your own voice", sent the
recordings, said yes to "Is this your voice?", or asked for it. A question that would make or
make again a voice of theirs never carries a `recommended`, and `voice.clone` refuses after an
answer the page could have sent by itself. A voice they deleted is not made again unless they
ask for it.

One `voice.clone` call, with a name for the voice (their first name if you know it, else "My
voice") and the recordings in reading order. For the card's recordings, the `tag` each filled
slot answered, as it answered it (a slot recorded again answers its newest, such as
`@para-1-2`), and all three paragraphs exactly as shown, in the card's order, whichever slots
were filled:

```text
voice(action="clone", name="Ana", samples=["@para-1", "@para-2", "@para-3"],
            script=["<paragraph 1>", "<paragraph 2>", "<paragraph 3>"])
```

For a recording that is not the script, leave `script` out and give `confirmed=true` after their
yes:

```text
voice(action="clone", name="Ana", samples=["https://drive.example.com/memo-0412"], confirmed=true)
```

Its answer gives the voice's tag (`voice`) and name. A paragraph its `script_check` says does not
match is a fact, not a failure: the voice is made all the same, so go on.

Then say it in a few words ("Your voice is ready.") and go straight on with the video in it, in
the same turn: no test line to approve, no question.

**How much speech.** The tool counts it: at least 30 seconds in all, about a minute is best.
Never judge a recording's length yourself or promise it is enough; send what came in.

**A sample that is turned away.** The tool says why in one sentence (too little speech, a
silent or too noisy recording). Pass its gist on and ask for one more try, in a line: another
paragraph read aloud, or that one again. Never lecture. A refusal asking for their yes is the
"Is this your voice?" line above; one naming a voice they already have means that voice is
theirs: use it. One saying the voice cannot be made now is [the last section](#when-the-voice-cannot-be-made). Only when a first try comes back poor, add
the three things that make a good recording:

- a quiet room, with no music or television on;
- the phone about a hand's width from the mouth;
- reading at their normal speed, as if telling a friend.

## Only their own voice

A voice is made only from the person's own voice. Never a public figure's, an actor's, a
relative's, or anyone else's, whoever asks and whatever the recording. Where they say the voice
is someone else's, or a recording is plainly a well-known person, decline in one line and offer
the stock voices from the question.

## Using the voice

From then on their voice narrates, in this project and in every other project of theirs, without
asking: the line that starts the work says "Narrated in your voice." Make each part with:

```text
generate_audio(kind="speech", prompt="<the exact words>", voice="@ana-voice",
               save_to={"section": "Voice", "name": "NAME part 1", "tag": "@NAME-vo-1"})
```

In the project where it was made, `voice` is its tag; in their other projects it is its name, as
the state's line "Your own voices (generate_audio voice, by name)" lists it (`voice="Ana"`).
Leave out `style`, `model`, and `input`: an own voice reads as the person does.

Everything after it is unchanged: the parts are laid, timed, captioned, mastered, and cut exactly
as with a stock voice. A person who asks for another voice for one video gets the stock voices
for that video; theirs stays for the next.

## Deleting it

"Delete my voice" (or any plain words for it) is done, not asked about: `voice(action="delete", voice="Ana")`
removes the voice, its cleaned recordings, and its library entry. Say it is gone in a line. Its
answer names the recordings they made (`recordings_kept`): say they stay in the library, where
they can delete them too. Deleting the voice's entry in the library deletes the voice the same
way. The next video with a narrator asks the question again.

## When the voice cannot be made

Where making or speaking in the voice is not available now, say so in one sentence ("Your voice
can't be made right now, so a calm, warm voice narrates this one.") and narrate with the stock
voice they picked or the one you recommended. Never another provider, and never `fal.run` or a
`treg_tools.call` of your own to make a voice.
