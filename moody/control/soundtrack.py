# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A video is heard as well as seen: what lets one be made with no sound, the sound a plan carries, and a mute one caught.

A video model asked for `audio: false` returns a file nobody can hear, and the
person learns of it when they press play. An agent asks for it far more
readily than people want it, so the setting has to be earned at every place
that takes it (`show_take`, `generate_video`, `media_route`), by an argument
beside it, `silent_because` (`REASON`), that is one of two things:

- **the person's own words asking for no sound**, copied from a message they
  sent. Code checks that they are there and that they ask for it (`wishes`);
- **the library tag of the recording the video is cut to** in the edit, an
  entry that has sound and is not a voice to speak in. A clip whose song or
  score is laid under it later needs no sound of its own, and naming the
  recording is what shows that there is one (`Agent.silence_refused`).

A take the person approved is made as they approved it, with no reason asked
for again. A model that makes no sound is no reason and needs none: `audio` is
left out, and its sound is made with `generate_audio` and laid in the edit.

Whether words ask for silence is read a sentence at a time (`asks_silence`),
in English and Spanish and in the usual phrase of several other languages,
since the same words complain of it: "no sound please" is a wish, and "why is
there no sound?", "it has no sound!!", or "don't make it silent" is the
opposite. A sentence that could be either is not a wish: a video with sound
can be played muted, and a mute one cannot be heard. A wish stands until a
later message asks for sound or complains of its absence.

A finished video shown or kept with nothing to hear says so in that very
answer (`MUTE_SHOWN`), so its sound comes before the closing words. What still
ends up mute is caught at the end of the turn (`MUTE_NOTE`, held in
`turn.BaseTurn.owed`): where the newest finished video the turn made, showed,
or kept has no sound track, or one with nothing in it (`reading.MUTE`), and no
wish for that stands, the agent is told once to finish it or to say so first.
A clip made silent for a reason that held is not one of those (`Agent.keep`):
the cut made of it is, as it is shown or kept.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator, Sequence
from typing import Any

from generation import AUDIO_MODELS, MODEL_NAMES, SOUND_TRACK_FIELDS
from video_look import EDGES, plain

# The argument that says why a video has no sound of its own, wherever `audio` is one
REASON = "silent_because"
REASON_SCHEMA = {
    "type": "string",
    "description": "Only with audio false, why it has no sound of its own: the person's own words asking for no sound, copied "
    'from their message, like "no sound please"; or the library tag of the recording it is cut to in the edit, like @score. A '
    "question or a complaint about a silent video is a wish for sound.",
}
MUSIC_MODEL = MODEL_NAMES[AUDIO_MODELS["music"]]

MUTE_NOTE = (
    "Before this turn ends: the last video you made, showed, or kept has no sound, and the person never asked for silence. "
    f"Finish it now: make what it needs with `generate_audio` (kind `music` on {MUSIC_MODEL}, kind `sound` for effects and "
    "ambience, kind `speech` for every line), lay it under the picture in the edit, check it with `cutroom listen`, and show "
    "and keep that version. If that cannot be done in this turn, say in your first sentence that the video has no sound yet "
    "and why; captions never stand in for a voice. A background loop, a GIF, or a rehearsal may stay silent: then end as "
    "you were about to."
)
# The same, said with the answer that shows or keeps the video, while its sound can still come before the closing words
MUTE_SHOWN = (
    "It has no sound, and the person never asked for silence: before your closing words, make what it needs with "
    f"`generate_audio` (kind `music` on {MUSIC_MODEL}, kind `sound` for effects and ambience, kind `speech` for lines), lay it "
    "under the picture, and show and keep that version. A first look on its way to the finished video is shown with step true "
    "and needs none."
)
# What a plan for a video carries of its sound (`planned`): as a rule, where the person asked for none, and where it is cut
# to a recording
SOUND = (
    "Design the sound with the picture: the voices, the music, the effects, and the ambience of each scene. Make it in the take "
    "(each beat's `sound`: the place, the effects, each line word for word with its speaker and their voice in words; in the "
    "take's `music` paragraph, the score of a piece that is one take) or with "
    f"`generate_audio`, kind `music` on {MUSIC_MODEL} for the score of a film of several takes, kind `sound` for effects and ambience, kind `speech` for "
    "lines, laid under the picture in the edit. A model that makes no sound gets its sound that way. Listen to it before it is "
    "delivered, and never deliver it mute."
)
NO_SOUND = "The person asked for no sound: deliver it with none, and make no music, effects, or voices for it."
CUT_TO = (
    "The clips are made with no sound of their own, since they are cut to {tag}: lay it under the picture in the edit, with "
    "the lines and effects the story needs from `generate_audio` (kinds `speech` and `sound`), and listen to the cut before it "
    "is delivered."
)

# How words are read

SENTENCES = re.compile(r"(?<=[.!?…。！？])\s+|(?<=[。！？])|\n+")
# Where one clause of a sentence ends and another begins, so what the first says is not read into the second
CLAUSES = re.compile(r"[,;:()–—]| - |\b(?:but|because|since|although|pero|porque|aunque)\b")
# What "silent" and its like are said of where they mean no sound track. "A silent film" is a genre, and has music
PIECE = (
    r"(?:v[ií]deos?|clips?|loops?|versi[oó]n|versions?|cuts?|edits?|exports?|renders?|takes?|tomas?|reels?|shots?|shorts?|gifs?|"
    r"animations?|animaci[oó]n|backgrounds?|fondos?|bucles?|teasers?|spots?|ads?|anuncios?|b-?roll|footage)"
)
IT = (
    rf"(?:it|this|that|them|these|those|everything|all of it|"
    rf"(?:the|my|this|that|each|every) (?:\w+ )?(?:{PIECE}|films?|movies?))"
)
# "No music and no sound", "sin música ni sonido": another thing left out in the same breath
ALSO = r"(?:(?:no|without|zero|any|sin) (?:[\w-]+ ){1,3}(?:and|or|nor|y|ni|o) )?"
SILENCE = re.compile(
    "|".join((
        rf"\b{ALSO}(?:no|zero|without|w/o)(?: any| the| its| a)? (?:sound|audio)\b",
        r"\b(?:no|without)(?: any)? [\w-]+ (?:and|or|nor) (?:sound|audio)\b",
        rf"\b(?:don't|do not|doesn't|does not|shouldn't|should not|must not) (?:add|put|use|want|need|include|have|give)"
        rf"(?: {IT})?(?: to have)?(?: any| the)? (?:sound|audio)\b",
        r"\b(?:remove|strip|drop|kill|cut|delete|take out|leave out|turn off|switch off)(?: out)?(?: all)?(?: the| its| any)?"
        r"(?: \w+ and)? (?:sound|audio)\b",
        r"\b(?:sound|audio) (?:off|removed)\b",
        rf"\bmute {IT}\b|\b(?:make|keep|leave|want|need|have|export|render|deliver) {IT}(?: \w+)? (?:muted?|silent)\b",
        rf"\b(?:{IT}|{PIECE}) (?:should|must|has to|have to|needs to|can) (?:be|stay|remain|play)(?: \w+)? (?:muted|silent)\b",
        rf"\b(?:silent|muted) (?:[\w-]+ )?{PIECE}\b",
        r"^(?:(?:completely|totally|fully|entirely|just|please) )?(?:silent|muted?)(?: please)?$",
        rf"\b{ALSO}sin (?:ning[uú]n |nada de |el |su )?(?:sonido|audio)\b|\bsin [\w-]+ (?:ni|y|o) (?:sonido|audio)\b",
        r"\bno (?:le )?(?:quiero|necesito|necesita|pongas|agregues|añadas|incluyas|uses|metas|lleve|tenga|debe tener|debe llevar)"
        r"(?: que (?:tenga|lleve))?(?: ning[uú]n| nada de| el)? (?:sonido|audio)\b",
        r"\b(?:qu[ií]ta|elimina|saca|borra|apaga|desactiva)(?:le|r|rle)?(?: todo)?(?: el| su)? (?:sonido|audio)\b",
        r"\bsil[eé]ncia(?:lo|la|los|las)\b",
        rf"\b{PIECE}(?: \w+)? (?:mud[oa]s?|silencios[oa]s?|en silencio)\b",
        r"\b(?:h[aá]z|d[eé]ja|p[oó]n)(?:lo|la|los|las)(?: \w+)? (?:mud[oa]s?|silencios[oa]s?|en silencio)\b",
        r"\b(?:(?:lo|la) quiero|que (?:sea|quede|vaya|est[eé]))(?: \w+)? (?:mud[oa]|silencios[oa]|en silencio)\b",
        r"^(?:mud[oa]|en silencio)(?: por favor)?$",
        r"\bsem (?:nenhum )?(?:so[mn]|[aá]udio)\b|\bsans (?:aucun )?(?:son|audio)\b|\bohne (?:ton|sound|audio)\b",
        r"\bsenza (?:audio|suono)\b|\bбез (?:звука|аудио)\b|無音|音なし|音声なし|静音|无声|無聲|무음",
    ))
)
# What follows a phrase of `SILENCE` where it is of a part of the sound, or of a part of the video
PARTLY = re.compile(
    r"^[ -]?(?:effects?|fx|design(?:er)?|bites?|waves?|stage|studio)\b|"
    r"\b(?:except|besides|apart from|other than|until|till|only (?:for|in|at)|for the first|at the (?:start|beginning|end)|"
    r"excepto|salvo|menos|hasta|m[aá]s que|al (?:principio|inicio|final)|durante)\b"
)
# What asks: the last of these or of `STATES` before the phrase decides which of the two a clause does
ASKS = re.compile(
    r"\b(?:please|make|create|generate|give me|send me|render|export|deliver|do|keep|leave|let's|wants?|needs?|prefer|would like|"
    r"i'd like|should|must|has to|have to|be sure|ensure|por favor|haz\w*|hacer|crea|genera|exporta|dame|quiero|necesito|"
    r"necesita|prefiero|debe|aseg[uú]rate|que (?:sea|tenga|vaya|quede))\b"
)
# What tells how it is
STATES = re.compile(
    r"\b(?:is|was|are|were|has|had|got|gets|came|comes|plays|played|sounds|still|there's|it's|that's|hear|heard|"
    r"made|gave|sent|did|left|delivered|rendered|exported|"
    r"es|est[aá]|estaba|qued[oó]|sali[oó]|tiene|hay|sigue|hiciste|diste|mandaste|dejaste|entregaste|suena|oigo|escucho|"
    r"est|(?:is|ha)t|è|é|ficou|veio)\b|\w's\b(?<!let's)"
)
# "A video that has no sound", "make sure it has no audio": how it is to be, not how it is
TO_BE = re.compile(
    r"\b(?:that|which|que) (?:has|have|is|are|plays?)\b|"
    r"\b(?:sure|ensure)(?: that)? (?:it|this|there|they|the \w+) ?(?:'s|has|is|are|have)\b|"
    r"\b(?:it's|this is|es|is) (?:for|para)\b"
)
NEGATED = re.compile(
    r"\b(?:not|never|don't|didn't|doesn't|isn't|wasn't|won't|can't|cannot|nobody|no one|no|nunca|jam[aá]s|nadie|tampoco)\b"
)
# What a sentence says after the phrase that turns it into one about a video there is
REPROACHES = re.compile(
    r"\byou (?:sent|gave|made|delivered|showed)\b|\bque me (?:diste|mandaste|hiciste|entregaste)\b|"
    r"\b(?:isn't|doesn't|won't|makes no sense|is (?:useless|wrong|bad|not))\b|\bno (?:me )?(?:sirve|gusta|funciona)\b"
)
# Words of someone who listened for sound and found none, or who never wanted silence
COMPLAINS = re.compile(
    r"\bwhy\b|\bhow come\b|\bwhat happened\b|\bpor qu[eéê]\b|\bporqué\b|\bpourquoi\b|\bwarum\b|\bperch[eé]\b|почему|なぜ|为什么|"
    r"\b(?:can't|cannot|can not|couldn't|don't|didn't) hear\b|\bhear (?:nothing|no)\b|"
    r"\bno (?:se |lo |la )?(?:oye|escucha|oigo|escucho|suena)\b|"
    r"\b(?:is|was|came out|comes out|still|it's) (?:\w+ )?(?:silent|mute|muted)\b|"
    r"\b(?:has|had|got|there's|there is) (?:still )?no (?:sound|audio)\b|^(?:and |once |yet )*(?:again|still)\b|"
    r"\b(?:no tiene|no trae|no hay|falta|le falta)(?: el| ning[uú]n)? (?:sonido|audio)\b|"
    r"\b(?:opened|watched|tried|downloaded|missing|broken|bug|asked for (?:sound|audio)|never asked|didn't ask|"
    r"no (?:t[eu] )?ped[ií]|abr[ií]|descargu[eé])\b"
)
# What makes one of those a complaint about the sound, rather than about anything else
HEARING = re.compile(r"\b(?:sound|audio|silent|silence|muted?|hear|sonido|mud[oa]|silencio|oye|oigo|escuch\w+|suena)\b")
POLITE = re.compile(
    r"^\W*(?:(?:hey|hi|ok|okay|please|and|so|oye|hola|y|por favor)\W+)*(?:(?:can|could|would|will) you|can we|could we|may i|"
    r"puedes|podr[ií]as|podemos|me (?:haces|quitas|puedes)|pode|peux-tu|tu peux|kannst du|puoi)\b"
)
# A wish for sound, which lifts a wish for silence made before it. What the person says they will do themselves is none
WANTS_SOUND = re.compile(
    r"(?<!n't )(?<!not )(?<!never )(?<!no )(?<!'ll )(?<!will )"
    r"\b(?:add|adding|put|give|lay|use|include|with|needs?|want|make|generate|turn on|"
    r"agr[eé]ga\w*|a[ñn]ade\w*|pon|ponle|ponga|con|quiero|necesito|incluye|genera|haz)\b"
    r"(?: (?!no\b|without\b|sin\b)[\w'-]+){0,4} "
    r"(?:sound|audio|music|song|score|soundtrack|voices?|voice-?over|narration|"
    r"sonido|m[uú]sica|canci[oó]n|voz|voces|narraci[oó]n)\b"
)


def sentences_of(text: str) -> list[str]:
    """A message's sentences, each written one way (`video_look.plain`) with the mark it ends on."""
    return [said for said in map(plain, SENTENCES.split(text)) if said]


def phrases(sentence: str) -> Iterator[tuple[str, str]]:
    """What stands before and after each phrase of `SILENCE` in a sentence, within its clause."""
    for clause in CLAUSES.split(sentence):
        clause = clause.strip(EDGES)
        for phrase in SILENCE.finditer(clause):
            yield TO_BE.sub(" ", clause[: phrase.start()]), clause[phrase.end():]


def asks_silence(sentence: str) -> bool:
    """Whether a sentence, written `plain`, asks for a video with no sound, rather than for sound or about its absence.

    The phrase itself says neither. So a question is a wish only where it
    asks for a thing to be done (`POLITE`), an exclamation only with a word
    that asks, and what stands before the phrase in its clause decides the
    rest: a word that tells how the video is (`STATES`) makes it a complaint,
    one that asks (`ASKS`) or nothing at all a wish, and a wish denied
    (`NEGATED`) is the opposite one.
    """
    polite = bool(POLITE.search(sentence))
    if sentence.rstrip(" \"'”»)")[-1:] in "?？" and not polite:
        return False
    if WANTS_SOUND.search(sentence) or (COMPLAINS.search(TO_BE.sub(" ", sentence)) and not polite):
        return False
    loud = "!" in sentence and not polite
    for before, after in phrases(sentence):
        if PARTLY.search(after) or REPROACHES.search(after) or NEGATED.search(before):
            continue
        asked = max((found.end() for found in ASKS.finditer(before)), default=-1)
        told = max((found.end() for found in STATES.finditer(before)), default=-1)
        if told <= asked and (asked >= 0 or not loud or ASKS.search(sentence)):
            return True
    return False


def asks_sound(sentence: str) -> bool:
    """Whether a sentence, written `plain`, asks for sound: outright, by missing it, or by denying a wish for silence."""
    named = list(phrases(sentence))
    return bool(
        WANTS_SOUND.search(sentence)
        or COMPLAINS.search(sentence) and (named or HEARING.search(sentence))
        or any(NEGATED.search(before) for before, _ in named)
    )


def wishes(said: Sequence[str]) -> list[str]:
    """The sentences of the person's messages, oldest message first, that ask for no sound and that nothing later lifts."""
    found: list[str] = []
    for text in reversed(said):
        sentences = sentences_of(text)
        asked = [sentence for sentence in sentences if asks_silence(sentence)]
        found = asked + found
        if any(sentence not in asked and asks_sound(sentence) for sentence in sentences):
            break
    return found


def unasked(words: str, said: Sequence[str]) -> str | None:
    """Why words given as the person's wish for silence are not one, a sentence for the agent; none where they are."""
    asked = plain(words).strip(EDGES)
    quoted = json.dumps(" ".join(words.split())[:200], ensure_ascii=False)
    if not asked or not any(asked in plain(text) for text in said):
        return f"{quoted} is not in any message the person sent."
    if not any(asked in sentence or sentence.strip(EDGES) in asked for sentence in wishes(said)):
        return (
            f"{quoted} does not ask for a video with no sound, or a later message of theirs asks for sound. Asking why a video "
            "is silent, or saying that it is, is a wish for sound."
        )
    return None


def refusal(problem: str = "") -> str:
    """What the agent is told of a video asked for with no sound for no reason that holds; `problem` is what is wrong with it."""
    return (
        f"Nothing was made or shown: `audio` is false, and no reason for that holds. {problem}{' ' if problem else ''}Leave "
        "`audio` out and write what is heard in each beat's `sound`: the place, the effects, and every spoken line word for "
        "word, with its speaker and their voice in words (or the tag of a recording the person gave). A model that makes no sound "
        f"is fine: leave `audio` out all the same, make its sound with `generate_audio` (kind `music` on {MUSIC_MODEL}, kinds `sound` and `speech`), and lay it in the "
        f"edit. `audio` false needs `{REASON}`: the person's own words asking for no sound, copied from their message, or the "
        "library tag of the recording the video is cut to in the edit."
    )


def unwritten(take_ids: Iterable[str]) -> str:
    """What the agent is told of takes that have sound and do not say, in any beat, what is heard."""
    return (
        f"This was not shown: no beat of {', '.join(take_ids)} says what is heard, so the model would invent it and the person "
        "could not read it before they approve. Write the `sound` of the beats: the place, the effects, the music if there is "
        "any, and every spoken line word for word, with its speaker and their voice in words (or the tag of a recording the person gave). "
        "Then show the takes again with the same take_ids, giving only what changes."
    )


def planned(audio: bool | None, because: str | None) -> str:
    """What a plan for a video says of its sound, from the `audio` and the reason the plan was asked for with."""
    if audio is not False:
        return SOUND
    return CUT_TO.format(tag=because) if names_recording(because) else NO_SOUND


def names_recording(because: str | None) -> bool:
    """Whether a reason for a video with no sound of its own is a recording's tag, rather than words."""
    return (because or "").strip().startswith("@")


def switched_off(audio: bool | None, given: dict[str, Any] | None) -> bool:
    """Whether a generation is asked for with no sound: by `audio`, or by an endpoint's own field for it in its input."""
    return audio is False or any((given or {}).get(field) is False for field in SOUND_TRACK_FIELDS)
