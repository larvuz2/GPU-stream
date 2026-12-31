# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Which library entries a project is built from: the status an entry carries, and the cards that set it.

A library holds both what the project is made of (the art style chosen, the
faces locked, the places picked, the take kept) and what was proposed on the
way there (the other style options, the other faces, the other takes). The
difference is one field of an entry's metadata, `status`, with one of three
values (`STATUSES`):

- `approved`: the project is built from it.
- `proposed`: an option still on the table, or one set aside to look at again.
- `rejected`: an option the person did not choose.

An entry without a status says nothing either way; the studio's library
reads one in use by later work as part of the project, and leaves the rest
among the proposals (`moody/web/src/studio/libraryView.ts`).

Three writers set it, and all of them go through `settled_metadata`, so a
status is stored in one vocabulary whoever wrote it:

- The agent, with `library_upsert`'s `status` or the one in a generation's
  `save_to`, or a `status` in the metadata of either. The words skills used
  before this vocabulary (`selected`, `candidate`, an `approved: true` with
  no status) are read as the statuses they meant (`SYNONYMS`), and the older
  `approved` flag is kept in step with the status wherever an entry has one,
  so the two never disagree.
- The person, from the library panel (`PATCH .../library/{aid}` with
  `status`).
- The person's lock on a card (`locked_statuses`), before the turn it starts
  reads the library. A `pick` whose options are every one of them a tag of
  the project's library is a choice between library entries, as the style,
  the cast, and the places cards are, so the option locked in is approved
  and the others rejected (`pick_statuses`). A card that shows entries with
  no choice between them, one face each beside the story, names them in its
  `approves` list, and its one button approves them all
  (`approved_whole`), unless the person wrote in one of its text fields: a
  card locked in with "make the dog older" has agreed to nothing yet. The
  agent can always set a status again. A film's card asks its look beside its
  pictures, which were drawn in the style its picker opened on: locked in with
  another, it locks the story and the look and approves none of them
  (`restyled`), since they are drawn again.

A value that is none of these is left as it was written: metadata is the
agent's own to fill, and a `status` meaning something else to another skill
is no library status to read.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from typing import Any

# The statuses an entry's metadata carries under `STATUS`, in the order a person meets them
STATUSES = ("approved", "proposed", "rejected")
STATUS = "status"

# The older flag some entries carry beside the status, kept in step with it
APPROVED_FLAG = "approved"

# Words skills wrote before the vocabulary was one, read as the status each meant
SYNONYMS = {
    "selected": "approved",
    "chosen": "approved",
    "picked": "approved",
    "locked": "approved",
    "kept": "approved",
    "candidate": "proposed",
    "option": "proposed",
}


def normal_status(value: Any) -> str | None:
    """The status a value names, in `STATUSES`' words, or none where it names none.

    Case and surrounding spaces do not matter, and a synonym (`SYNONYMS`) is
    read as the status it stands for.
    """
    if not isinstance(value, str):
        return None
    word = value.strip().lower()
    word = SYNONYMS.get(word, word)
    return word if word in STATUSES else None


def settled_metadata(metadata: Mapping[str, Any]) -> dict[str, Any]:
    """An entry's metadata as it is stored: its status in `STATUSES`' words, and the older flag in step with it.

    A status that names one is written in its canonical word. An entry with
    no status and `approved: true` is approved; `approved: false` alone says
    nothing, since skills wrote it on an entry before anyone had decided.
    Where the entry has both, the flag follows the status. Anything else is
    returned as given.
    """
    settled = dict(metadata)
    status = normal_status(settled.get(STATUS))
    if status is None and settled.get(APPROVED_FLAG) is True and STATUS not in settled:
        status = STATUSES[0]
    if status is None:
        return settled
    settled[STATUS] = status
    if APPROVED_FLAG in settled:
        settled[APPROVED_FLAG] = status == STATUSES[0]
    return settled


def with_status(metadata: Mapping[str, Any], status: str) -> dict[str, Any]:
    """An entry's metadata with its status set, the older flag following it (`settled_metadata`).

    Raises:
        ValueError: for a status that is none of `STATUSES` or their synonyms.
    """
    normal = normal_status(status)
    if normal is None:
        raise ValueError(f"A library status is one of {', '.join(STATUSES)}; {status!r} is not one.")
    return settled_metadata({**metadata, STATUS: normal})


def nodes(spec: Any, component: str) -> Iterator[dict[str, Any]]:
    """Every node of a card's component tree that is this component, the root first, as the card wrote it."""
    if isinstance(spec, dict):
        if spec.get("type") == component:
            yield spec
        children = spec.get("children")
        for child in children if isinstance(children, list) else []:
            yield from nodes(child, component)


def pick_statuses(card: Mapping[str, Any], value: Any, tags: Collection[str]) -> dict[str, str]:
    """The status each library entry a locked card's picks offered takes: the option locked in approved, the rest rejected.

    Only a `components` card's picks count, each one whose options are all
    tags of the library (`tags`, as stored, `@` and lowercase): a pick that
    offers anything else (a "make new ones", a plain word) is no choice
    between entries. A pick the answer left empty marks nothing. A tag two
    picks offer is approved where either chose it.
    """
    if card.get("kind") != "components" or not isinstance(value, Mapping):
        return {}
    marks: dict[str, str] = {}
    chosen_anywhere: set[str] = set()
    for node in nodes(card.get("spec"), "pick"):
        options = [option.get("value") for option in node.get("options") or [] if isinstance(option, Mapping)]
        offered = [option.strip().lower() for option in options if isinstance(option, str)]
        if not offered or len(offered) != len(options) or any(option not in tags for option in offered):
            continue
        answer = value.get(node.get("id"))
        answers = answer if isinstance(answer, list) else [answer]
        chosen = {item.strip().lower() for item in answers if isinstance(item, str)} & set(offered)
        if not chosen:
            continue
        chosen_anywhere |= chosen
        for option in offered:
            marks[option] = STATUSES[0] if option in chosen else STATUSES[2]
    return {tag: STATUSES[0] if tag in chosen_anywhere else status for tag, status in marks.items()}


def restyled(card: Mapping[str, Any], value: Any) -> bool:
    """Whether a card locked in picks another look than its look picker opened on, the one its pictures are drawn in.

    The picker opens on the first style it offers. Another style, or one of the
    person's own, is another look; a pick for one scene alone (`for`) changes
    none of the card's pictures.
    """
    if not isinstance(value, Mapping):
        return False
    for node in nodes(card.get("spec"), "look_picker"):
        given, offered = value.get(node.get("id")), node.get("styles")
        if "for" in node or not offered or not isinstance(given, Mapping):
            continue
        if isinstance(given.get("own"), Mapping):
            return True
        picked = given.get("style")
        if isinstance(picked, Mapping) and picked.get("id") != offered[0]:
            return True
    return False


def approved_whole(card: Mapping[str, Any], value: Any) -> list[str]:
    """The tags of a card's `approves` list, as the card locked in with `value` approves them: all, or none.

    None where the answer asks for a change in words: a text field (`field`)
    that holds any, other than those the card opened it with, or picks another
    look than the card's pictures are drawn in (`restyled`).
    """
    if not isinstance(value, Mapping) or restyled(card, value):
        return []
    for node in nodes(card.get("spec"), "field"):
        words = value.get(node.get("id"))
        if isinstance(words, str) and words.strip() not in ("", str(node.get("value") or "").strip()):
            return []
    return list(card.get("approves") or [])


def locked_statuses(card: Mapping[str, Any], value: Any, tags: Collection[str]) -> dict[str, str]:
    """The status each library entry (`tags`, as stored) takes from a card locked in: what it approves, and what its picks say over that."""
    approved = {tag: STATUSES[0] for tag in approved_whole(card, value) if tag in tags}
    return {**approved, **pick_statuses(card, value, tags)}
