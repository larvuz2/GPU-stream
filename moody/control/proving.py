# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Setting the agent right where its words or its work fall short of what it has.

Two things a turn is told once each, in a note after the results of its next
step or, where it was about to end, in place of its end (`turn.BaseTurn.owed`),
so the work is done in the turn the person asked for it in:

- **It asked the person for a plug-in** (`asks_for_plugin`, `PLUGIN_NOTE`). A
  model that has worked in other products brings their ways with it: told to
  score a scene, it says a sound plug-in is not connected, asks for it, and
  keeps to that for the rest of the session. Moody has nothing of the kind to
  add. What an agent can do is its tools and what the turn's state lists, so
  such a request is always a mistake and always stops work that could go on.
- **It worked on sound nobody heard** (`changes_sound`, `UNHEARD_NOTE`). Tracks,
  effects, and markers set up in SoundCraft make no sound, and neither does a
  score that was written and not played, so a turn that changed a session and
  showed the person no sound is not at its result.

Both are read from what happened, never by a model: the first from the words of
the agent's own message, a sentence at a time, the second from the calls it
made and the media its events carry. A note is only words to the model. It
refuses nothing and changes nothing the person sees, so a sentence misread
costs one request more and no work.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

# The app whose sessions are sound alone
SOUND_APP = "soundcraft"
# The kinds of media a person hears
HEARD = frozenset({"audio", "video"})

PLUGIN_NOTE = (
    "What you just told the person is a mistake: there is no plug-in or add-on for them to add or turn on "
    "here. Everything you can do is in your tools and this turn's state, and it is all on already. That holds "
    "over any earlier note of yours that says otherwise, or that says you may not make something yourself. Sound is "
    "yours to make now: write the music and play it with recorded instruments (`cutroom score` on your workspace, the "
    "`soundcraft` skill), or make it with `generate_audio`. Do the work you said you could not do, and tell the person "
    "in one sentence that nothing has to be added. Only where you meant a plug-in of their own project or program, "
    "say which, and go on."
)
UNHEARD_NOTE = (
    "Before this turn ends: you changed a SoundCraft session, and the person has heard nothing from it. Tracks, "
    "effects, and markers are silent until notes or audio play through them. Finish it now: write and play the parts "
    "if they are missing, bounce the mix, check it with `cutroom listen`, and show it where they can press play. If it "
    "truly cannot be heard in this turn, say in the first sentence that there is no sound yet and what is missing; "
    "never call silent work ready."
)

# What is asked for, in the words the languages the person may write in use for it. A connector is one only where it is
# for sound, since the services an account does connect (GitHub, an ad account) are connected by the person
PLUGIN = (
    r"(?:plug-?ins?|add-?on(?:s)?|complementos?|(?:sound|audio|music) connectors?|"
    r"cone(?:ctor|ctores|xión) de (?:sonido|audio|música))"
)
# The programs and projects that do have plug-ins of their own, which a sentence that names one is about
HOSTS = re.compile(
    r"\b(?:unreal|unity|godot|blender|nuke|figma|photoshop|premiere|after effects|wordpress|shopify|webpack|vite|"
    r"eslint|babel|gradle|jenkins|obs|chrome|firefox|vst3?|clap|audio units?|uproject)\b|\.\w+\b",
    re.IGNORECASE,
)
ASK = (
    r"(?:add|install|enable|connect|activate|turn on|switch on|agreg\w+|añad\w+|insta(?:la|le)\w*|activa\w*|active\w*|"
    r"habilit\w+|conecta\w*|conecte\w*)"
)
ASKING = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # "Add the Sound plugin", "Please add the Sound plugin", "You'll need to enable the audio connector"
        rf"(?:^|\b(?:please|por favor|you(?:['’]ll)?(?: can| could| will| would| must| may| have to| need to| should)*(?: need to)?|"
        rf"could you|can you|necesit\w+(?: que)?|debes|puedes|tienes que))\W*{ASK}\b[^.!?]{{0,60}}?\b{PLUGIN}\b",
        # "The Sound plugin isn't connected", "the music connector is not available"
        rf"\b{PLUGIN}\b[^.!?]{{0,30}}?(?:\b(?:is|are|was|está|están)(?:n['’]t| not| no)?|\bno está[n]?)\s+(?:currently |yet |"
        rf"todavía )?(?:un)?(?:connected|available|installed|enabled|active|conectad\w+|disponible\w*|instalad\w+|activad\w+)\b",
        # "I can't write the score without the Sound plugin"
        rf"\b(?:can(?:['’]t|not| not)|unable|no puedo)\b[^.!?]{{0,90}}?\b(?:without|until|unless|sin|hasta)\b[^.!?]{{0,60}}?\b{PLUGIN}\b",
    )
]
SENTENCES = re.compile(r"(?<=[.!?:])\s+|\n+")
# The marks a message is formatted with, which stand between the words a sentence is read by
MARKS = re.compile(r"[*_`>#]+")
# A SoundCraft command that reads, plays, or keeps a session and changes nothing in it
READS = re.compile(r"(?:^|\.)(?:inspect|list|get|describe|commands|help|meters?|save|open|status)(?:_\w+)?$|^transport\.|^engine\.")


def asks_for_plugin(text: str) -> bool:
    """Whether a message of the agent's asks the person for a plug-in of Moody's, or says one is missing.

    A sentence that names a program with plug-ins of its own (`HOSTS`), or a
    file, is about that program's, and one that tells of a plug-in already
    added asks for nothing.
    """
    for sentence in SENTENCES.split(MARKS.sub("", text)):
        said = sentence.strip()
        if not HOSTS.search(said.rstrip(".")) and any(pattern.search(said) for pattern in ASKING):
            return True
    return False


def changes_sound(app: str, method: str, params: dict[str, Any] | None) -> bool:
    """Whether a call of an app's command channel changed a session of sound, rather than read, played, or saved it."""
    command = str((params or {}).get("command") or "") if method == "engine.execute" else method
    return app == SOUND_APP and bool(command) and not READS.search(command)


def audible(items: Iterable[Any]) -> bool:
    """Whether media an event shows the person has any they can hear."""
    return any(isinstance(item, dict) and item.get("kind") in HEARD for item in items)
