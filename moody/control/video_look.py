# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How a generated video looks is chosen by the person before a take of it is shown: what settles a look, and the card that asks.

A take card asks a person to approve a video second by second. One whose look
nobody chose asks them to approve the agent's guess, and the one thing they
would have changed is the one thing the card does not offer. So a take is
held back while the look is open (`Agent.tool_show_take`), and a plan for a
new video leads with the question (`media_route.look_first`). Both hand the agent
the same card, written ready to send (`card`), so the way past the gate is
one call and no lookup. It is the look picker: the art style, the light, and
the colors as pictures, each with a pick already made, so the person can press
its button at once. A drawn explainer is not lit, so its card stays the style
picker alone.

What settles a look is read from what the project holds, never taken from the
agent's word (`Agent.look_unsettled`):

- the project's video style, picked on a card or on the landing page;
- a style card or a look card that asks a style, shown in the conversation
  (`settled_in`), answered or not: the person was asked, and what they write
  after it is their answer;
- a look fixed for a scene or the film (`looks.fixed`);
- a take they approved, whose look the next one goes on with;
- the style picture of a film (`media_route.STYLE_TAG`), or a reference the
  look comes from (`gives_look`): a picture or clip the person brought, one
  they approved, or a frame of an earlier take. One the agent made in this
  turn has been chosen by nobody, and a voice or a prop says nothing of how a
  video looks;
- the person's own words (`unheard`), which the agent copies from a message
  and which have to be found in one. They stay on the take's card
  (`WORDS_KEY`), so a revision of it does not need them again.

Whether words found there name a look is read by the agent, in any language,
and only two things are checked by code: that the person wrote them, and that
they are more than the name of the thing asked for ("a short video", "30
seconds"). A subject or a time of day passes that check, so the refusal and
the argument's description both say it is not a look.
"""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Collection, Iterable, Mapping
from typing import Any

import approval
import genui
import looks
import styles
import takes

# The roles whose file says what a thing is, how it moves, or what may change, and nothing of how the video looks
LOOKLESS_ROLES = frozenset({"voice", "prop", "product", "wardrobe", "mask", "sketch", "motion_video"})
# The key of a take card's event that keeps the person's words that settled its look
WORDS_KEY = "look_words"
# The mark a library file carries that the person put there themselves, from the library panel
UPLOADED_MARK = "uploaded"
# The shortest words that can name a look: "3D", or one written in two characters
WORDS_CHARACTERS = 2
EDGES = " \t\n\"'`“”‘’«»„.,;:!?¡¿…()[]"
# Words that name what is made, how long it is, or the asking alone, in the languages most requests come in
FORMAT_WORDS = frozenset(
    "a an the of i me my want need make create generate do please short long quick brief little video videos clip clips "
    "film films movie reel second seconds sec secs minute minutes min mins "
    "un una unos el la los de del quiero necesito haz hazme crea genera por favor corto corta breve vídeo vídeos "
    "película segundo segundos minuto minutos "
    "um uma o do da quero preciso faça faz crie gera curto curta filme "
    "une le les du je veux fais crée court courte vidéo vidéos seconde secondes "
    "ein eine einen kurzes kurze kurzen kurz mach erstelle bitte sekunde sekunden minuten".split()
)


def card(scene: str = "place", animated: bool = False, brief: str = "", drawn: bool = False) -> dict[str, Any]:
    """The arguments of `show_ui` for the card that asks how a video looks, ready to send.

    Its offers are a spread of the art styles (`styles.suggested`) and, of the
    look library, the lights and colors the person's words name (`brief`) ahead
    of a varied few (`looks.suggested`), the first of each picked as it opens;
    the agent fits them to the subject (`fitting`). `scene` is the example each
    picture shows, a place or a person, and `animated` offers an animation's
    styles. A `drawn` video takes the style picker, whose styles its planner
    fills (`media_route.look_first`).
    """
    offered = styles.suggested(animated)
    if drawn:
        components: dict[str, Any] = {"type": genui.STYLE_PICKER, "id": "look", "scene": scene, "styles": offered}
        return {"title": "How should it look?", "components": components, "instant": True, "waits": True}
    components = {
        "type": genui.LOOK_PICKER, "id": "look", "scene": scene, "styles": offered,
        "lights": looks.suggested(looks.LIGHT, brief, scene), "colors": looks.suggested(looks.COLOR, brief, scene),
    }
    return {"title": "How should it look?", "components": components, "submit": "Use this look", "waits": True}


def fitting(animated: bool = False) -> str:
    """How the agent fits the card to what was asked for, with every art style it may swap in, so it needs no lookup."""
    first = styles.leaders()[1:] if animated else styles.leaders()
    return (
        f"Write the title in their language, keep {' and '.join(first)} first among the styles, and swap the others for "
        f"ones that suit the subject, up to {styles.MOST} in all; scene is person for a video about a person or an "
        "animal. The first of lights and of colors is your recommendation: put the one that suits the subject there "
        "(scene_look find searches the frames by mood or color). The art styles: "
        f"{styles.looks_line(animated)}."
    )


def question(scene: str = "place", brief: str = "") -> str:
    """The look card of a filmed or animated video as a sentence that says the call, and how to fit it."""
    return f"show_ui with {json.dumps(card(scene, brief=brief))}. {fitting()}"


def refusal(scene: str, problem: str = "", brief: str = "") -> str:
    """What the agent is told of a take it may not show yet: the card to show now, and the person's words that stand in for it.

    `problem` is what is wrong with words it gave (`unheard`), if it gave any.
    """
    return (
        "This was not shown: the look of this video is still open, and the person chooses it before they see a take. "
        f"{problem}{' ' if problem else ''}Show the look card now, after a line of your own: {question(scene, brief)} Their pick "
        "comes back as their next message and is the look: show the take then, written in it. Only where their own words "
        "already settled the look (\"as an anime\", \"just make it\", \"tú elige\"), call show_take again with look set to "
        "those words, copied from their message; a subject, a mood, a time of day, or a length is not a look."
    )


def settled_in(events: Iterable[Mapping[str, Any]]) -> bool:
    """Whether a project's cards and messages, oldest first, show its look chosen or asked.

    A card with a style picker, or a look picker with styles, asked it, a take card carrying the person's
    words (`WORDS_KEY`) was let through by them, and an answer that generates
    a take approved its look.
    """
    shown = set()
    for event in events:
        data = event["data"]
        if event["kind"] == "ui":
            if data.get(WORDS_KEY) or any(map(_asks_style, genui.nodes_of(data.get("spec")))):
                return True
            if data.get("kind") == takes.CARD_KIND:
                shown.add(data.get("ui_id"))
            continue
        locked = data.get("ui")
        if isinstance(locked, dict) and locked.get("ui_id") in shown:
            value = locked.get("value")
            if isinstance(value, dict) and value.get("action") == "generate":
                return True
    return False


def _asks_style(node: Mapping[str, Any]) -> bool:
    """Whether a card's component asks the video's style: a card about its light or colors alone does not."""
    return node.get("type") == genui.STYLE_PICKER or (node.get("type") == genui.LOOK_PICKER and "styles" in node)


def gives_look(role: str, row: Mapping[str, Any], brought: Collection[str], before: bool) -> bool:
    """Whether a video's look comes from a library entry it is made with, in this role.

    `brought` are the entries the person attached to their messages, and
    `before` is whether the entry was there when the message this turn answers
    arrived: a status or a style picture this turn wrote was seen by nobody.
    A style picture taken from the option the person picked (`picked_from`,
    `Agent.tool_library_upsert`) is written in the turn that follows the pick.
    """
    item = next((item for item in row["media"] if item["kind"] in ("image", "video")), None)
    if item is None or role in LOOKLESS_ROLES:
        return False
    if row["id"] in brought or item.get(UPLOADED_MARK) or item.get(takes.CONTINUATION_MARK):
        return True
    metadata = approval.settled_metadata(row.get("metadata") or {})
    status = metadata.get(approval.STATUS)
    if role == "style":
        return status not in ("proposed", "rejected") and (before or "picked_from" in metadata)
    return before and status == "approved"


def plain(text: str) -> str:
    """A text to look for words in: its characters, case, and spaces written one way."""
    return " ".join(unicodedata.normalize("NFKC", text).replace("’", "'").casefold().split())


def unheard(words: str, said: Iterable[str]) -> str | None:
    """Why the words given for a look settle nothing, a sentence for the agent; none where they do, and empty where none were given.

    `said` are the person's own messages, one of which has to hold the words
    as they stand, spacing and case aside.
    """
    asked = plain(words).strip(EDGES)
    if not asked:
        return ""
    quoted = json.dumps(" ".join(words.split())[:200], ensure_ascii=False)
    if len(asked) < WORDS_CHARACTERS or not any(asked in plain(text) for text in said):
        return f"{quoted} is not in any message the person sent."
    if all(word.isdigit() or word in FORMAT_WORDS for word in (word.strip(EDGES) for word in asked.split())):
        return f"{quoted} says what to make, not how it looks."
    return None
