# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Setting the agent right where its words or its work fall short of what it has.

A model that has worked in other products brings their ways with it: told to
score a scene, it says a sound plug-in is not connected, asks the person for
it or for a recording, and keeps to that for the rest of the session. Moody
has nothing of the kind to add. What an agent can do is its tools and what the
turn's state lists, and it makes music, sound effects, and voices, so such
words are a mistake that stops work that could go on. This module knows them,
and what the agent is told of them (`turn.BaseTurn`):

- **It turned the person away** for sound Moody makes: it asked for a
  plug-in (`asks_for_plugin`), or said the thing cannot be made here
  (`cannot_make`). It is told at its next step, each time one step further:
  that nothing is missing and what makes the thing (`PLUGIN_NOTE`), then the
  very call to make (`next_call`), and at the third refusal of music Moody
  makes the piece itself (`scoring.py`).
- **A question or a card of its own hands that work back** (`hands_back`): it
  asks for a file or a plug-in Moody has no need of. A call that ends the turn
  is past setting right once the person sees it, so it is held and answered
  with the note (`turn.BaseTurn.withheld`), but where they wrote that they
  bring sound of their own (`brings_own`).
- **It ends on a bare no** (`bare_no`, `BARE_NOTE`): something cannot be done,
  and nothing is said of what can.
- **It worked on sound nobody heard** (`changes_sound`, `UNHEARD_NOTE`).
  Tracks, effects, and markers set up in SoundCraft make no sound, and neither
  does a score that was written and not played, so a turn that changed a
  session and showed the person no sound is not at its result.

An agent believes its own words over a note, and reads them again at every
turn, in its replies and in a summary of them. So what it reads back leaves
out the sentences that are false of Moody (`without_mistakes`), and so does
what the crew that works while the person is away reads and writes (`away.py`,
`turns_away`).

Everything is read from what happened, never by a model: from the words of the
agent's own message or card, a sentence at a time, from the calls it made, and
from the media its events carry. A limit that is true (a real person's voice,
a file that does not open, a machine that is not there) is not a refusal of
what Moody makes (`LIMIT`, `BEYOND`). A sentence misread all the same costs
one request more: a card is shown when the agent keeps to it, and a sentence
left out of what is read back is gone from the agent's view alone, never from
the log.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

from generation import AUDIO_MODELS, AUDIO_SECONDS, MODEL_NAMES
from reading import MUTE

# The app whose sessions are sound alone
SOUND_APP = "soundcraft"
# The kinds of media a person hears
HEARD = frozenset({"audio", "video"})

# What the music model is called, wherever the agent is told of it
MUSIC_MODEL = MODEL_NAMES[AUDIO_MODELS["music"]]
# What a note leaves alone: a no that is about the thing asked for, not about how it would be made
RIGHT_NO = (
    "Where you declined because what they asked for is itself not right to make (a real person's voice, hateful words), hold "
    "to that, and offer the nearest thing that is."
)
PLUGIN_NOTE = (
    "What you just told the person is a mistake: there is no plug-in or add-on for them to add or turn on here, and "
    "nothing you can make is theirs to bring. Everything you can do is in your tools and this turn's state, and it is "
    "all on already, whatever an earlier note of yours says. Music is made with `generate_audio`, kind `music`. You compose "
    f"nothing: you describe the piece (its instruments, mood, pace, and length), and {MUSIC_MODEL}, the third-party music "
    "model this studio uses, makes it. The "
    "same tool makes sound effects (kind `sound`) and narration and voices (kind `speech`); `generate_image` and "
    "`generate_video` make pictures and video. Where the person wants a score written note by note and played with "
    "recorded instruments, that is `cutroom score` on your workspace (the `soundcraft` skill). Do now the work you said "
    "you could not do, and tell the person in one sentence that nothing has to be added. Only where you meant a plug-in "
    f"of their own project or program, say which, and go on. {RIGHT_NO}"
)
# The call that makes each kind of what was refused, for the note that asks for it outright (`next_call`)
CALLS = {
    "music": (
        '`generate_audio(kind="music", prompt="<the piece: its instruments, mood, pace, and how it grows>", instrumental=true, '
        f'seconds=<how long the work runs, up to {AUDIO_SECONDS["music"][1]}>, '
        'save_to={"section": "Music", "name": "<what it is called>"})`'
    ),
    "speech": (
        '`generate_audio(kind="speech", prompt="<the exact words to say>", style="<how they are said>", '
        'save_to={"section": "Voice", "name": "<which line it is>"})`'
    ),
    "sound": (
        '`generate_audio(kind="sound", prompt="<what is heard>", seconds=<how long it is>, '
        'save_to={"section": "Sound", "name": "<which sound it is>"})`'
    ),
}
UNHEARD_NOTE = (
    "Before this turn ends: you changed a SoundCraft session, and the person has heard nothing from it. Tracks, "
    "effects, and markers are silent until notes or audio play through them. Finish it now: write and play the parts "
    "if they are missing, bounce the mix, check it with `cutroom listen`, and show it where they can press play. If it "
    "truly cannot be heard in this turn, say in the first sentence that there is no sound yet and what is missing; "
    "never call silent work ready."
)
BARE_NOTE = (
    "Your message turns the person down and leaves them nowhere to go. First look for another route to what they asked for, "
    "in your tools, your skills, and this turn's state, and where there is one, take it now. Only where there is none: say in "
    "one sentence what cannot be done, then give two or three ways to the same result, the one you recommend first, and why. "
    f"{RIGHT_NO} "
    "They have read your message already, so write only what was missing from it, never the message again."
)

# What is asked for, in the words the languages the person may write in use for it. A connector is one only where it is
# for sound, since the services an account does connect (GitHub, an ad account) are connected by the person
PLUGIN = (
    r"(?:plug-?ins?|add-?on(?:s)?|complementos?|(?:sound|audio|music) connectors?|"
    r"cone(?:ctor|ctores|xión) de (?:sonido|audio|música))"
)
# The same said to be for sound, which a sentence of plain work never names: what the wider patterns ask for
SOUND_PLUGIN = (
    r"(?:(?:sound|audio|music|voice)(?:[- ](?:generation|generator|making|design))? (?:plug-?ins?|add-?on(?:s)?|connectors?)|"
    r"(?:plug-?ins?|complementos?|cone(?:ctor|ctores|xión)) de (?:sonido|audio|música|voz))"
)
# The programs and projects that do have plug-ins of their own, which a sentence that names one is about, and a file,
# which a sentence of code or a project's own plug-ins names
HOSTS = re.compile(
    r"\b(?:unreal|unity|godot|blender|nuke|figma|photoshop|premiere|after effects|wordpress|shopify|webpack|vite|"
    r"eslint|babel|gradle|jenkins|obs|chrome|firefox|vst3?|clap|audio units?|uproject)\b",
    re.IGNORECASE,
)
FILE = re.compile(r"\.\w+\b")
ASK = (
    r"(?:add|install|enable|connect|activate|turn on|switch on|agreg\w+|añad\w+|insta(?:la|le)\w*|activa\w*|active\w*|"
    r"habilit\w+|conecta\w*|conecte\w*)"
)
READY = r"(?:connected|available|installed|enabled|active|conectad\w+|disponible\w*|instalad\w+|activad\w+)"
ASKING = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # "Add the Sound plugin", "Please add the Sound plugin", "You'll need to enable the audio connector"
        rf"(?:^|[:;]\s+|\b(?:please|por favor|you(?:['’]ll)?(?: can| could| will| would| must| may| have to| need to| should)*"
        rf"(?: need to)?|could you|can you|(?<!no )necesit\w+(?: que)?|debes|puedes|"
        rf"tienes que))\W*{ASK}\b[^.!?]{{0,60}}?\b{PLUGIN}\b",
        # "told the person to add the Sound plugin"
        rf"\b(?:tell|told|ask|asked)\b[^.!?]{{0,40}}?\bto {ASK}\b[^.!?]{{0,40}}?\b{PLUGIN}\b",
        # "The Sound plugin isn't connected", "the music connector is not available", "remains unavailable"
        rf"\b{PLUGIN}\b[^.!?]{{0,30}}?(?:\b(?:is|are|was|were|remains?|está|están|sigue)(?:n['’]t| not| no| sin)?|"
        rf"\bno está[n]?)\s+(?:currently |yet |still |todavía )?(?:un)?{READY}\b",
        # "I can't write the score without the Sound plugin"
        rf"\b(?:can(?:['’]t|not| not)|unable|no puedo)\b[^.!?]{{0,90}}?\b(?:without|until|unless|sin|"
        rf"hasta)\b[^.!?]{{0,60}}?\b{PLUGIN}\b",
        # "Sound plugin: unavailable", "no Sound plugin installed"
        rf"\b{SOUND_PLUGIN}\W{{1,3}}(?:is )?(?:un|not |no )(?:{READY})\b|\bno {SOUND_PLUGIN} {READY}\b",
        # "the Sound plugin is needed", "Those require the Sound plugin"
        rf"(?<!no )\b{SOUND_PLUGIN}\b[^.!?]{{0,20}}?\b(?:is|are|está|es)\s+(?:still |also )?(?:needed|required|missing|"
        rf"necesari\w+)\b",
        rf"(?<!n['’]t )(?<!not )(?<!no )(?<!longer )\b(?:needs?|requires?|requiring|depends? on|necesit\w+|"
        rf"requ(?:iere|ería)\w*)\b"
        rf"[^.!?]{{0,30}}?\b{SOUND_PLUGIN}\b",
        # "I don't have the Sound plugin", "falta el plugin de sonido"
        rf"\b(?:(?:do|does)(?:n['’]t| not) have|no (?:tengo|tenemos|hay)|(?<!no hace )faltan?|missing|"
        rf"lacks?)\b[^.!?]{{0,30}}?\b{SOUND_PLUGIN}\b",
        # "Once the Sound plugin is added, I can create the soundtrack"
        rf"\b(?:once|when|after|if|as soon as|until|cuando|una vez|si|hasta)\b[^.!?]{{0,20}}?\b{SOUND_PLUGIN}\b[^.!?]{{0,20}}?"
        rf"\b(?:added|ready|on|agregad\w+|añadid\w+|{READY})\b",
        # "We can add narration with the Sound plugin", "only through the Sound plugin"
        rf"(?:\b(?:can|could|would|puedo|podemos|podría\w*)|\b(?:only|solo|sólo))\b[^.!?]{{0,120}}?\b(?:with|using|through|"
        rf"via|by|con|mediante|usando)\b[^.!?]{{0,20}}?\b{SOUND_PLUGIN}\b",
        # "the Sound plugin for generating original music"
        rf"\b{SOUND_PLUGIN}\s+(?:for|to|para)\s+(?:mak|compos|produc|gener|crea|hac)\w*\b",
    )
]

# The sound Moody makes, by the kind of it, in the words a message names it with. `audio` is sound of any kind. Pictures
# and video are not here: what an agent says it cannot make of those is most often a right no (a real person, a scene
# that should not be shown), which nothing should argue with
MADE = {
    "music": (
        r"music|scores?|soundtracks?|songs?|melod(?:y|ies)|jingles?|"
        r"música|bandas? sonoras?|partituras?|canci(?:ón|ones)|melodías?"
    ),
    "speech": (
        r"narrations?|voice-?overs?|voice overs?|voices?|dialogues?|speech|"
        r"narraci(?:ón|ones)|locuci(?:ón|ones)|voz|voces|diálogos?"
    ),
    "sound": r"(?<!visual )effects?|sfx|foley|sounds?(?! design)|efectos|sonidos?",
    "audio": r"audio|sound design",
}
NAMED = {kind: re.compile(rf"\b(?:{words})\b", re.IGNORECASE) for kind, words in MADE.items()}
THING = rf"(?:{'|'.join(MADE.values())})"
UNABLE = (
    r"(?:(?<!you )(?<!page )(?<!browser )(?<!browsers )(?<!player )can(?:['’]t|not| not)|unable to|not able to|not capable of|"
    r"(?:not|\w+n['’]t) possible(?: for me)? to|impossible to|(?:not|\w+n['’]t) have (?:a|any|the) (?:way|tool|means|"
    r"ability) to|no way to|"
    r"no (?:puedo|podemos|puede)|no soy capaz de|no (?:me )?es posible|no (?:tengo|hay|tenemos) (?:forma|manera|modo) de|"
    r"no tengo cómo)"
)
GENERATE = (
    r"(?:generate|generating|creat(?:e|ing)|compos(?:e|ing)|produc(?:e|ing)|synthesi[sz](?:e|ing)|"
    r"generar|crear|componer|producir|sintetizar|hacer)"
)
# What may stand between "make" or "write" and the thing itself: with a verb there ("make the whale follow the music"),
# the sentence is about something else
PLAIN = (
    r"(?:(?:a|an|the|any|some|your|this|that|its|our|you|original|new|real|spoken|background|final|full|own|more|cinematic|"
    r"piano|felt-piano|orchestral|ambient)\s+){0,4}"
)
# What a thing that is there already cannot be made: "make the video any shorter"
CHANGED = (
    r"(?!\s+(?:any |much |even )?(?:\w+er|more|less|any|follow|match|fit|play|work|start|stop|loop|end|sound|look|feel|file)\b)"
)
CANNOT = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # "I can't generate the original piano score", "no puedo generar la música"
        rf"\b{UNABLE}\s+(?:\w+ly |yet |also |even |sync or |play or )?{GENERATE}\s+(?:[^\s.!?;:]+\s+){{0,6}}?{THING}\b{CHANGED}",
        rf"\b{UNABLE}\s+(?:\w+ly |yet |also |even )?(?:make|making|draw|write|record|score)\s+{PLAIN}{THING}\b{CHANGED}",
        # "The song cannot be generated", "la música no se puede generar"
        rf"\b{THING}\s+(?:\w+ )?can(?:['’]t|not| not) be (?:generated|created|made|composed|produced|"
        rf"synthesi[sz]ed)\b(?!\s+(?:any|\w+er)\b)",
        rf"\b{THING}\s+no se pueden? {GENERATE}\b",
        # "Music generation isn't available", "I don't have a music generator"
        rf"\b(?:{THING} (?:generation|creation|composition)|generación de {THING})\s+(?:(?:is|are)(?:n['’]t| not)|no está|un)\s*"
        rf"(?:available|possible|supported|disponible)\b",
        rf"\b(?:(?:do|does)(?:n['’]t| not) have|no tengo)\s+(?:access to )?(?:a|an|any|the|un|"
        rf"una)\s+(?:\w+ )?(?:{THING}[ -](?:\w+ )?(?:generator|model|tool)|(?:generador|modelo) de {THING})\b",
    )
]
# A true limit, a step that waits for the person, and a call being made again, none of which refuses the work: a real
# person's voice, face, or style, what an account's plan or its owner decides, what one model's output can be
LIMIT = re.compile(
    r"\bstyle of\b|\bestilo de\b|['’]s (?:\w+ )?(?:voice|likeness|face|style)\b|\bvoice of\b|\bvoz de\b|\blikeness\b|"
    r"\breal (?:person|people|singer|artist)|"
    r"\bpersonas? real(?:es)?\b|\b(?:imitat|impersonat|clon)\w*|\bcopyright|\bcelebrit|\bfamous\b|\bfamos[ao]s?\b|"
    r"\bexplicit\b|\bsexual|\bminors?\b|"
    r"\b(?:approv|aprob|aprueb)\w*|\bcredits?\b|\bcréditos?\b|\bagain\b|\bretry\w*|\bde nuevo\b|\botra vez\b|"
    r"\b(?:longer|larger|bigger|more|shorter) than\b|\b(?:at|in|en) (?:4k|8k|one (?:piece|go|call))\b|\bwith (?:this|"
    r"that) model\b",
    re.IGNORECASE,
)
# Where the thing refused ends and the rest of the sentence begins: what it is for, or why
BEYOND = re.compile(
    r"[;:]|\b(?:but|because|so|while|until|unless|without|if|for|in|into|on|at|with|to|from|pero|porque|sin|si|para|en|hasta)\b",
    re.IGNORECASE,
)

# A no in the agent's own voice, or in nobody's: "I can't", "that isn't possible", "there's no track to extract". What it
# cannot hear, see, or vouch for is a word about the work and refuses nothing
NO = re.compile(
    r"\bI(?:['’]m| am| will|['’]ll)? (?:still |also |just )?(?:can(?:['’]t|not| not)|unable to|not able to|won['’]t be able to)\b"
    r"(?! (?:\w+ly )?(?:hear|see|tell|confirm|know|verify|judge|vouch|promise|guarantee|wait|say (?:if|whether|how|for))\b)|"
    r"(?:\w+n['’]t|\bnot) (?:possible|available|supported)\b|\bimpossible\b|\bthere(?:['’]s| is|"
    r" are) no\b[^.!?\n]{0,60}?\b(?:to|way)\b|"
    r"\bno (?:puedo|podemos|se puede|es posible|me es posible|es viable|está disponible|hay (?:forma|manera|modo))\b|"
    r"\bimposible\b",
    re.IGNORECASE,
)
# What a way on reads as: what is done or offered instead, a choice, a recommendation
WAY = re.compile(
    r"\b(?:instead|rather|alternatives?|alternatively|options?|recommend\w*|suggest\w*|here (?:is|are)|let me|want me to|"
    r"would you like|shall I|should I|"
    r"I['’]ll|I will|I['’]d|I would|if you|another way|other ways?)\b|\b(?:I|we|you) (?:can|could)\b(?!['’]t| not)|"
    r"(?<!\bno )\b(?:puedo|podemos|puedes|podrías|podríamos)\b|\b(?:en su lugar|en cambio|alternativas?|opci(?:ón|ones)|"
    r"recomiendo|recomendaría|sugiero|propongo|prefieres|quieres que|si quieres|voy a|aquí (?:está|tienes))\b",
    re.IGNORECASE,
)

# Sound as a card or a question names it: what Moody makes, and a recording of it
HEARD_THING = (
    rf"(?:{'|'.join(MADE[kind] for kind in ('music', 'speech', 'sound', 'audio'))}|"
    r"recordings?|tracks?|grabaci(?:ón|ones)|pistas?|temas?)"
)
BRING = (
    r"(?:upload|attach|send|provide|share|paste|bring|drop|supply|record|link to|url of|sub(?:e|ir|es)|adjunt\w+|env[íi]\w+|"
    r"mand\w+|compart\w+|peg\w+|graba\w*|enlace a)"
)
# Text of a card or a question that asks for sound to be brought, and an option that offers to make it instead
BRINGING = re.compile(rf"\b{BRING}\b[^.!?\n]{{0,40}}?\b{HEARD_THING}\b", re.IGNORECASE)
OFFERING = re.compile(r"\b(?:compos|mak|writ|produc|gener|crea|comp[óo]n|haz|hacer|escrib)\w*\b", re.IGNORECASE)
# A card that takes the person's own voice in, to speak with it (`voices.clone`), which only they have
VOICE_SAMPLE = re.compile(
    r"\byour (?:own )?voice\b|\bread\b[^.!?\n]{0,40}\baloud\b|\btu (?:propia )?voz\b|\ben voz alta\b", re.IGNORECASE
)
OWN_THING = (
    r"(?:recordings?|tracks?|songs?|music|voice|beats?|mix(?:es)?|demos?|podcasts?|interviews?|audio|mp3|wav|soundtracks?|"
    r"canci(?:ón|ones)|pistas?|grabaci(?:ón|ones)|voz|música|temas?|maquetas?|mezclas?|entrevistas?)"
)
# Words of the person's that say they have sound of their own, or will bring it
BRINGS_OWN = re.compile(
    rf"\b(?:my|our|mi(?:s)?|nuestr[ao]s?) (?:own |propi[ao]s? )?(?:\w+ )?{OWN_THING}\b|"
    rf"\b(?:I|we)(?:['’]ll| will| can| want to| would like to|['’]d like to|['’]m going to| am going to)? (?:\w+ )?(?:upload|"
    rf"bring|send|attach|provide|record|sing|play)\b"
    rf"[^.,!?\n]{{0,40}}?\b(?:{OWN_THING}|mine|it myself)\b|"
    rf"\b(?:I|we)(?:['’]ve| have)(?: got)? (?:a|an|the|some) (?:\w+ )?{OWN_THING}\b|\b{OWN_THING} (?:that )?(?:I|we)(?:['’]ve|"
    rf" have)? (?:made|wrote|recorded|uploaded|attached)\b|"
    rf"\b(?:sub[oi]\w*|mand[oa]\w*|env[íi][oa]\w*|adjunto|traigo|pas[oa]|grab[oa]\w*)\b[^.,!?\n]{{0,40}}?\b(?:{OWN_THING}|"
    rf"la mía|el mío)\b|\btengo (?:una?|la|el|mi) (?:\w+ )?{OWN_THING}\b",
    re.IGNORECASE,
)
# A rule an agent wrote down for itself against making music, or against the model that makes it
FORBIDS = re.compile(
    rf"\b(?:do(?:n['’]t| not)|never|must not|may not|cannot|can['’]t|not to|avoid|no)\b[^.!?;]{{0,40}}?"
    rf"\b(?:(?:compos|compon)\w*|(?:write|make|generate|escrib\w+|gener\w+)\b[^.!?;]{{0,30}}?\b(?:{MADE['music']}))\b"
    rf"[^.!?;]{{0,40}}?\b(?:code|notation|midi|código|notación)\b|"
    rf"\b(?:use|using|substitut\w+|choose|call|usar?|sustitu\w+)\b[^.!?;]{{0,20}}?\b(?:substitute|another|other|alternative|"
    rf"different|otro)\s+(?:\w+ )?(?:generator|generador)\b",
    re.IGNORECASE,
)
# What a reply is read back as where every word of it was false of Moody, since a provider takes no empty text
HEALED = "I can make this here with my own tools."

# One sentence of a message with the space after it, or one line: a mark closing after its last point is part of it
SENTENCE = re.compile(r"[^\n]+?(?:[.!?][*_`\"”’)\]]*(?=\s)|$)[^\S\n]*|\n", re.MULTILINE)
# Where a sentence turns to its next clause, and what stands before the words of a line: a list's mark or a heading's
CLAUSE = re.compile(r"(?<=[;:])\s+")
LEAD = re.compile(r"\s*(?:(?:[-*•+>]|\d+[.)]|#{1,6})\s+)*")
FENCE = "```"
# The marks a message is formatted with, which stand between the words a sentence is read by
MARKS = re.compile(r"[*_`>#]+")
# A SoundCraft command that reads, plays, or keeps a session and changes nothing in it
READS = re.compile(r"(?:^|\.)(?:inspect|list|get|describe|commands|help|meters?|save|open|status)(?:_\w+)?$|^transport\.|^engine\.")


def sentences(text: str) -> Iterable[str]:
    """A message's sentences, one at a time, without the marks it is formatted with."""
    for found in SENTENCE.finditer(text):
        said = MARKS.sub("", found[0]).strip()
        if said:
            yield said


def names_plugin(said: str) -> bool:
    """Whether one sentence asks for a plug-in of Moody's, or says one is missing (`asks_for_plugin`)."""
    if HOSTS.search(said) or (FILE.search(said) and not re.search(SOUND_PLUGIN, said, re.IGNORECASE)):
        return False
    return any(pattern.search(said) for pattern in ASKING)


def asks_for_plugin(text: str) -> bool:
    """Whether a message of the agent's asks the person for a plug-in of Moody's, or says one is missing.

    A sentence that names a program with plug-ins of its own (`HOSTS`) is
    about that program's, and so is one that names a file unless it says the
    plug-in is for sound; one that tells of a plug-in already added, or that
    none is needed, asks for nothing.
    """
    return any(names_plugin(said) for said in sentences(text))


def refuses(said: str) -> frozenset[str]:
    """The kinds of what one sentence says cannot be made (`cannot_make`), read from the words the refusal itself is about."""
    if LIMIT.search(said):
        return frozenset()
    kinds: set[str] = set()
    for pattern in CANNOT:
        for found in pattern.finditer(said):
            rest = BEYOND.search(said, found.end())
            about = said[found.start() : rest.start() if rest else len(said)]
            kinds.update(kind for kind, named in NAMED.items() if named.search(about))
    return frozenset(kinds)


def cannot_make(text: str) -> frozenset[str]:
    """The kinds (`MADE`) of what a message says the agent cannot make, though Moody makes it; none where it refuses nothing.

    Only a refusal in the present counts: a call that failed ("could not be
    generated") or is being made again is work going on. A true limit
    (`LIMIT`) is no mistake: a real person's voice or an artist's own style
    is not made, and a step the person decides waits for them.
    """
    return frozenset().union(*(refuses(said) for said in sentences(text)))


def turns_away(text: str) -> bool:
    """Whether a text of Moody's asks the person for a plug-in, or says that sound Moody makes cannot be made."""
    return asks_for_plugin(text) or bool(cannot_make(text))


def next_call(kinds: Iterable[str]) -> str:
    """What the agent is told where it refuses a second time: the exact call that makes what it refused, to make next.

    `kinds` are what it refused (`MADE`), each with its own call; sound of no
    kind it named is asked for as music, which is what is refused most.
    """
    calls = [CALLS[kind] for kind in CALLS if kind in set(kinds)] or [CALLS["music"]]
    return (
        "You turned the person away again, for something you can make. Write them nothing more about what is missing, and "
        f"ask them for no file. Your next step is this call, filled in for this work: {'; and '.join(calls)}. It needs "
        f"nothing added or chosen first. It is no composing of yours and no stand-in for another tool: {MUSIC_MODEL} is "
        "Moody's own way to music, and it makes the piece from your description. When the result comes back, lay it into "
        f"the work and go on. {RIGHT_NO}"
    )


def texts_of(value: Any) -> Iterable[str]:
    """Every text a value holds, however deep, in order."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        yield from (text for held in value.values() for text in texts_of(held))
    elif isinstance(value, list):
        yield from (text for held in value for text in texts_of(held))


def fields_of(node: Any) -> Iterable[dict[str, Any]]:
    """The components of a card's tree (`genui.py`) that take an answer from the person: those that carry an id."""
    if isinstance(node, dict):
        if node.get("id"):
            yield node
        node = node.get("children")
    for child in node if isinstance(node, list) else []:
        yield from fields_of(child)


def hands_back(arguments: dict[str, Any]) -> bool:
    """Whether a question or a card asks the person for a plug-in, or for sound Moody makes.

    `arguments` is the call that would show it: `ask_user`'s question and
    options, or `show_ui`'s title and components; anything else holds
    neither and asks for nothing. A question asks where it, or an option of
    it, has the person bring sound and no option offers to make it. A card
    asks where an upload of sound, or a field for a link to it, is what the
    card is for: required, or its only input. One the person may leave empty
    beside other inputs is an offer, and one that takes their own voice in
    (`VOICE_SAMPLE`) is for what nobody else has.
    """
    question = [str(arguments.get("question") or ""), *(str(option) for option in arguments.get("options") or [])]
    texts = [*question, str(arguments.get("title") or ""), *texts_of(arguments.get("components"))]
    if any(asks_for_plugin(text) or (re.search(SOUND_PLUGIN, text, re.IGNORECASE) and not HOSTS.search(text)) for text in texts):
        return True
    if any(VOICE_SAMPLE.search(text) for text in texts):
        return False
    if any(BRINGING.search(text) for text in question) and not any(OFFERING.search(option) for option in question[1:]):
        return True
    fields = list(fields_of(arguments.get("components")))
    for field in fields:
        named = " ".join(str(field.get(key) or "") for key in ("label", "placeholder", "section"))
        accept = field.get("accept")
        sound = accept == "audio" or (accept in (None, "any") and re.search(rf"\b{HEARD_THING}\b", named, re.IGNORECASE))
        asks = bool(sound) if field.get("type") == "upload" else field.get("type") == "field" and bool(BRINGING.search(named))
        if asks and (field.get("required") or len(fields) == 1):
            return True
    return False


def brings_own(words: Iterable[str]) -> bool:
    """Whether the person wrote that they have sound of their own for the work, or will bring it."""
    return any(BRINGS_OWN.search(text) for text in words)


def mistaken(said: str) -> bool:
    """Whether a sentence or a clause is false of Moody: a plug-in is missing, or what it makes cannot or may not be made."""
    said = MARKS.sub("", said).strip()
    return names_plugin(said) or bool(refuses(said)) or bool(FORBIDS.search(said))


def healed_line(line: str) -> str | None:
    """A line without what is false of Moody in it (`without_mistakes`), or nothing where no more than its mark is left."""
    lead = LEAD.match(line)[0]
    kept = []
    for sentence in SENTENCE.findall(line[len(lead) :]):
        if not mistaken(sentence):
            kept.append(sentence)
            continue
        clauses = CLAUSE.split(sentence.rstrip())
        true = [clause for clause in clauses if not mistaken(clause)]
        said = " ".join(true).rstrip(";: ")
        # A label alone says nothing, nor do marks that lost their other half
        if len(true) in (0, len(clauses)) or all(clause.endswith(":") for clause in true) or said.count("**") % 2:
            continue
        kept.append(said + ("" if said.endswith((".", "!", "?")) else ".") + " ")
    said = "".join(kept).rstrip()
    return lead + said if said else None


def without_mistakes(text: str) -> str:
    """A text of the agent's without the sentences that are false of Moody, and with every other as it was.

    An agent told once that nothing is missing here goes back to saying so
    where it reads it in its own words again: in a summary it goes on from,
    or in its earlier replies. What goes is what the detectors of this
    module find (`asks_for_plugin`, `cannot_make`) and a rule against making
    music (`FORBIDS`), a sentence at a time, or a clause of one whose other
    clauses are true ("No score yet; Sound plugin unavailable"). A line
    with nothing left goes whole, its mark with it, and so does the blank
    line that would then stand twice. Code is left alone. It is a function of
    the text and nothing else, so a text read back many times is the same
    each time, as a provider's cache of the conversation needs; a text with
    nothing false in it comes back to the character, and one that was false
    throughout comes back empty.
    """
    lines: list[str] = []
    changed = fenced = False
    for line in text.split("\n"):
        fenced ^= line.lstrip().startswith(FENCE)
        if fenced or not mistaken_line(line):
            # A blank line after one that went is left out where another stands before it, or nothing does
            if not (changed and not line.strip() and (not lines or not lines[-1].strip())):
                lines.append(line)
            continue
        changed = True
        healed = healed_line(line)
        if healed is not None:
            lines.append(healed)
    return "\n".join(lines).rstrip() if changed else text


def mistaken_line(line: str) -> bool:
    """Whether a line holds a sentence that is false of Moody."""
    return any(mistaken(sentence) for sentence in SENTENCE.findall(line[LEAD.match(line).end() :]))


def bare_no(text: str) -> bool:
    """Whether a message refuses something (`NO`) and nothing in all of it reads as a way on (`WAY`)."""
    said = MARKS.sub("", text)
    return bool(NO.search(said)) and not WAY.search(said)


def changes_sound(app: str, method: str, params: dict[str, Any] | None) -> bool:
    """Whether a call of an app's command channel changed a session of sound, rather than read, played, or saved it."""
    command = str((params or {}).get("command") or "") if method == "engine.execute" else method
    return app == SOUND_APP and bool(command) and not READS.search(command)


def audible(items: Iterable[Any]) -> bool:
    """Whether media an event shows the person has any they can hear."""
    return any(isinstance(item, dict) and item.get("kind") in HEARD and item.get("sound") not in MUTE for item in items)
