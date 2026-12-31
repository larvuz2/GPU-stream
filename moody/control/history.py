# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Moody loop's conversation: kept in the database as it is written, read back, repaired, and compacted.

A project's conversation on Moody's own loop (`own_loop.py`) is kept in the
same rows as the Claude Agent SDK's (`agent_transcripts`, through
`transcript.Transcript`), under a project key of its own (`PROJECT_KEY`), so
the two loops' transcripts never meet: each entry is a `providers.Message`,
plain JSON, with `uuid` its id and `type` its role. A subagent's conversation
is kept under the session's, at `agents/<agent id>`.

The transcript is append-only. An entry once kept is never changed or taken
out, because a provider checks that the reasoning a request replays belongs
to the conversation it is replayed in, and reads a repeated beginning of the
conversation from its cache: both hold only while every request is what the
one before it was with something added at its end. So what would be an edit
is an entry added instead:

- A reply whose calls have no results kept after it (the worker died between
  the reply and its results) is answered when the conversation is next read
  (`History.load`), by a message of results that says each call did not
  finish. Without it the next request would be refused: a call is always
  answered in the message after it.
- A conversation grown too long for its model is summarized, and the summary
  kept as a compaction entry (`History.compact`); reading the conversation
  starts from the last such entry, as a message that tells the summary
  (`summarized`), followed by what came after it. The entries before stay in
  the database, never sent again and never read again either: the store
  reads a transcript from its last compaction on (`Transcript.load`). Where the model's provider compacts on its
  own side (`can` holds `compaction`), its compaction is a block of a reply
  like any other, and the loop's own is only the fallback for a conversation
  the provider still says is too long. The loop's own entry also names the
  tools loaded before it, which are loaded again from there on.

What an entry is read back as is another matter: a summary, and the words of
the agent's own replies, are read without the sentences that are false of
Moody (`proving.without_mistakes`: that a plug-in is missing, that music
cannot be made, a rule against making it). An agent that finds them in its
own words holds to them against every note a turn gives it, and a summary
would carry them through the whole of a project; a conversation kept with
them is healed as it is read, with nothing in the database rewritten. The
same entry is read back as the same message every time, so the conversation
is still a beginning every later request repeats; only a reply healed for the
first time, in the turn after the one that wrote it, is read from no cache.
Nothing else of a reply is touched, its calls, reasoning, and a provider's own
blocks, and no text is left empty (`HEALED`), since OpenAI takes a reasoning
item back only with the item it came before.

One family's replies are read back word for word (`bound`): Claude's, whose
reasoning is signed for exactly the conversation it was written after, the
words beside it included, on Anthropic's API and through OpenRouter alike. A
turn's own requests carry its replies as they were written, so healing one
afterwards would have the reasoning that followed it dropped or refused.

Which loop a project's session belongs to is decided by where its rows are:
a session is resumed where its transcript has rows under this loop's key, and
otherwise a new one begins, told what was said before (`agent.recap`). So a
person who switches loops between turns starts a new session on the other
loop with a recap, never resumes one the other loop wrote, and can switch
back the same way.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Sequence

from proving import HEALED, without_mistakes
from providers import Message, Part, TextPart, ToolCallPart, ToolResultPart
from transcript import Transcript

# The project key the Moody loop keeps its sessions under, beside the SDK's (a working directory in its spelling)
PROJECT_KEY = "moody"
# The kind of entry a compaction is kept as
COMPACTION = "compaction"
# What a call of a reply is answered with where the conversation was read back with no result after it
UNFINISHED = (
    "This call did not finish: its worker stopped before it had a result. If you still need it, call it again with the "
    "same arguments: a generation that was already sent is picked up where it is, not made again."
)
# How the summary of a compacted conversation is told, as the first message of what is read back
SUMMARIZED = (
    "This conversation grew too long for the model, so what came before this point was summarized. The summary:\n\n"
)
# The most of one part a summary's request carries, in characters: a tool's long answer is kept to its beginning
RENDERED_PART = 4000


class History:
    """One conversation of the Moody loop: a session's own, or one of its subagents'.

    `store` is the project's transcript, `session` the session's id, and
    `subpath` empty for the session's own conversation or `agents/<agent id>`
    for a subagent's. `loaded` is what the last compaction read or written
    says was loaded before it (`compact`).
    """

    def __init__(self, store: Transcript, session: str, subpath: str = "") -> None:
        self.store = store
        self.session = session
        self.subpath = subpath
        self.loaded: list[str] = []

    @property
    def key(self) -> dict[str, str]:
        """The transcript's key: the Moody loop's project key, the session, and the subpath."""
        return {
            "project_key": PROJECT_KEY,
            "session_id": self.session,
            "subpath": self.subpath,
        }

    async def append(self, messages: list[Message]) -> None:
        """Keep messages at the end of the conversation, in order; one kept already, by its id, is kept once."""
        await self.store.append(self.key, [entry(message) for message in messages])

    async def load(self) -> list[Message]:
        """The conversation as the next request sends it: from its last compaction on, with unanswered calls answered.

        The answer to a reply's calls that were left without results is kept
        before it is returned, so the next request finds it in the transcript
        as it found it here.
        """
        entries = await self.store.load(self.key) or []
        start = max(
            (index for index, kept in enumerate(entries) if kept.get("type") == COMPACTION),
            default=None,
        )
        messages: list[Message] = []
        if start is not None:
            self.loaded = [str(name) for name in entries[start].get("tools") or []]
            messages.append(summarized(entries[start]))
            entries = entries[start + 1 :]
        messages += [
            message(kept) for kept in entries if kept.get("type") in ("user", "assistant")
        ]
        unanswered = calls_of(messages[-1]) if messages else []
        if unanswered:
            answer = results(unanswered, {}, UNFINISHED)
            await self.append([answer])
            messages.append(answer)
        return messages

    async def compact(self, summary: str, model: str, tools: Sequence[str] = ()) -> list[Message]:
        """Keep a summary of the conversation so far, and return the conversation as it is read from now on.

        `tools` names the tools loaded so far, in the order they were, which
        the calls that loaded them no longer say once they are summarized.
        """
        kept = {
            "type": COMPACTION,
            "uuid": f"compaction_{uuid.uuid4().hex}",
            "summary": without_mistakes(summary),
            "model": model,
        }
        if tools:
            kept["tools"] = list(tools)
        await self.store.append(self.key, [kept])
        return [summarized(kept)]


def entry(message: Message) -> dict[str, Any]:
    """A message as the transcript keeps it: the message, with its id as the entry's `uuid` and its role as `type`."""
    return {**message, "uuid": message["id"], "type": message["role"]}


def bound(kept: dict[str, Any]) -> bool:
    """Whether a reply's own model checks its reasoning against the words around it: a Claude model, by whichever provider."""
    return "claude" in str(kept.get("model") or "")


def healed(part: Part) -> Part:
    """A part of a reply without what its words say that is false of Moody, and never empty; any other part as it is."""
    if part["type"] != "text":
        return part
    said = without_mistakes(part["text"])
    return part if said == part["text"] else text_part(said or HEALED)


def message(kept: dict[str, Any]) -> Message:
    """A message from its entry in the transcript, a reply's words healed (the module's docblock)."""
    parts = kept["parts"]
    if kept["type"] == "assistant" and not bound(kept):
        parts = [healed(part) for part in parts]
    found: Message = {"id": kept["uuid"], "role": kept["type"], "parts": parts}
    if kept.get("model"):
        found["model"] = kept["model"]
    return found


def summarized(kept: dict[str, Any]) -> Message:
    """The message a compaction is read back as: the summary, healed and said to be one, under the compaction's own id.

    The id is the entry's, so every request after the compaction begins with
    the same message, which a provider's cache can read.
    """
    return {
        "id": kept["uuid"],
        "role": "user",
        "parts": [{"type": "text", "text": SUMMARIZED + without_mistakes(kept.get("summary", ""))}],
    }


def user(parts: list[Part]) -> Message:
    """A new message of the person's side of the conversation: their words, results, or a note of the loop's."""
    return {"id": f"user_{uuid.uuid4().hex}", "role": "user", "parts": parts}


def calls_of(kept: Message) -> list[ToolCallPart]:
    """The calls a message makes, which the message after it answers: none for anything but a reply."""
    if kept["role"] != "assistant":
        return []
    return [part for part in kept["parts"] if part["type"] == "tool_call"]


def results(
    calls: list[ToolCallPart], given: dict[str, ToolResultPart], missing: str
) -> Message:
    """The message that answers a reply's calls, in the calls' order: each its result, or `missing` as an error."""
    parts: list[Part] = []
    for call in calls:
        found = given.get(call["id"])
        parts.append(
            found
            if found is not None
            else {
                "type": "tool_result",
                "id": call["id"],
                "content": [{"type": "text", "text": missing}],
                "is_error": True,
            }
        )
    return user(parts)


def words(parts: list[Any]) -> str:
    """The text of parts, run together: what a result or a reply says, without its pictures."""
    return "".join(part.get("text", "") for part in parts if part.get("type") == "text")


def rendered(messages: list[Message]) -> str:
    """A conversation as text, for the model that summarizes it.

    What the person and the agent said is kept whole; a call is its tool and
    input, and a result its beginning (`RENDERED_PART`), since a summary needs
    what a result showed, not every line of it. Reasoning and a provider's
    own blocks are left out: they are no part of what was said.
    """
    lines = []
    for kept in messages:
        speaker = "The person" if kept["role"] == "user" else "The agent"
        for part in kept["parts"]:
            if part["type"] == "text" and part["text"].strip():
                lines.append(f"{speaker}: {part['text']}")
            elif part["type"] == "image":
                lines.append(f"{speaker}: [a picture]")
            elif part["type"] == "tool_call":
                given = json.dumps(part["arguments"], ensure_ascii=False)
                lines.append(
                    f"The agent called {part['name']} (call {part['id']}) with {given[:RENDERED_PART]}"
                )
            elif part["type"] == "tool_result":
                said = words(part["content"])
                cut = " [cut short]" if len(said) > RENDERED_PART else ""
                failed = ", which failed" if part["is_error"] else ""
                lines.append(
                    f"The result of call {part['id']}{failed}: {said[:RENDERED_PART]}{cut}"
                )
    return "\n\n".join(lines)


def shaped(messages: list[Message]) -> list[dict[str, Any]]:
    """A conversation as the Messages API has it, each message a role and its content blocks.

    This is the shape the agent reads a session back in to learn what it was
    told (`agent.reported_unreal`), whichever loop wrote the session; a
    tool's name is Moody's own, without the SDK's prefix.
    """
    shown: list[dict[str, Any]] = []
    for kept in messages:
        content: list[dict[str, Any]] = []
        for part in kept["parts"]:
            if part["type"] == "text":
                content.append({"type": "text", "text": part["text"]})
            elif part["type"] == "tool_call":
                content.append(
                    {
                        "type": "tool_use",
                        "id": part["id"],
                        "name": part["name"],
                        "input": part["arguments"],
                    }
                )
            elif part["type"] == "tool_result":
                content.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": part["id"],
                        "content": [
                            {"type": "text", "text": piece["text"]}
                            for piece in part["content"]
                            if piece["type"] == "text"
                        ],
                        "is_error": part["is_error"],
                    }
                )
        shown.append({"role": kept["role"], "content": content})
    return shown


def text_part(text: str) -> TextPart:
    """Words as a part of a message."""
    return {"type": "text", "text": text}
