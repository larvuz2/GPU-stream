# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A project's conversation, kept in the database: the loop's session store over the service's `Store`.

The Claude Agent SDK writes a session's transcript to the disk of the machine
a turn runs on, one JSON entry a line, and mirrors every batch of entries to a
`SessionStore`; resuming a session asks the store for the entries and rebuilds
the file from them. A turn's machine is gone when the turn ends, so the store
is the conversation: `Transcript` keeps the entries as rows of
`agent_transcripts` and gives them back in the order they were written, which
is what lets a project's next turn run anywhere.

An adapter is one project's. Every row carries the project's id beside the
key the SDK addresses a transcript by (its `project_key`, the turn's working
directory in the SDK's own spelling, the session's id, and a `subpath` for a
subagent's transcript, empty for the session's own), so a project's rows are
deleted with it and no key the SDK sends reaches another project's.

The database does the parts that have to be one transaction
(`moody/supabase/migrations`): `moody_append_transcript` writes a batch in
order and leaves out an entry whose `uuid` the transcript already has, since
the SDK sends a batch again when an append fails partway; an entry without one
(a title, a mode marker) is always kept. The SDK calls the store from its
event loop and the `Store` is a blocking client, so each method does its
request on a thread.

A transcript is read back a page at a time by `moody_transcript_page`, each
page bounded by bytes rather than rows and found by keyset on `id`. The Data
API answers a read as one statement under a statement timeout, and a long
project's transcript runs to tens of megabytes with single entries of
megabytes, so a page of a fixed number of rows can be heavy enough to be
canceled every time it is asked for, which would leave the session impossible
to resume. Both loops resume through `Transcript.load` (the SDK's, and Moody's
own through `history.History`), so both read this way.

A read starts at the transcript's last compaction: neither loop sends
anything before it to the model again, so the rows before it stay in the
table and are not read. `moody_transcript_start` finds where without reading
any entry but the compaction's. Moody's own is a `compaction` entry; Claude
Code's is a `compact_boundary` written after the newest messages it keeps
word for word, which it names and links back in after its summary, so that
read starts at the earliest of them. Where one of them is missing, the whole
transcript is read, as it always may be. A subagent's transcript (its
`subpath`) is read from its own last compaction. What the loops take from the
read is what they took from the whole transcript: `history.History` and the
SDK's reader of a session's messages (`agent.py`'s `history`) start at the
compaction, and Claude Code resumed from either sends the model the same
request.
"""

from __future__ import annotations

from typing import Any

import anyio
import httpx
from claude_agent_sdk import (
    SessionKey,
    SessionListSubkeysKey,
    SessionStore,
    SessionStoreEntry,
    SessionStoreListEntry,
)

TABLE = "agent_transcripts"
# The bytes of JSON a page of a transcript read holds at most, unless one entry alone weighs more: a page of 15 MB
# overran the Data API's 8 s statement timeout, and an eighth of that stays inside it even where the statement that
# overran would have taken several times its limit, and comes back well inside the `Store`'s 20 s request timeout
PAGE_BYTES = 2 * 1024 * 1024
# The rows a page holds at most, which bounds what the database weighs to decide where a page ends
PAGE_ROWS = 1000


class Transcript(SessionStore):
    """The session store of one project: `agent_transcripts` rows under that project's id."""

    def __init__(self, store: Any, project_id: str) -> None:
        self.store = store
        self.project_id = project_id

    def scope(self, key: SessionKey | SessionListSubkeysKey) -> dict[str, str]:
        """The filter that selects one transcript's rows: this project's, of a key's project key, session, and subpath."""
        return {
            "project_id": f"eq.{self.project_id}",
            "project_key": f"eq.{key['project_key']}",
            "session_id": f"eq.{key['session_id']}",
            "subpath": f"eq.{key.get('subpath') or ''}",
        }

    async def append(self, key: SessionKey, entries: list[SessionStoreEntry]) -> None:
        """Add a batch of entries to a transcript, in order, once each."""
        if not entries:
            return
        await anyio.to_thread.run_sync(
            lambda: self.store.rpc(
                "moody_append_transcript",
                p_project=self.project_id,
                p_project_key=key["project_key"],
                p_session=key["session_id"],
                p_subpath=key.get("subpath") or "",
                p_entries=entries,
            )
        )

    async def load(self, key: SessionKey) -> list[SessionStoreEntry] | None:
        """A transcript's entries as they were appended from its last compaction on, or nothing for one never written.

        Read in pages of at most `PAGE_BYTES` of JSON, each after the last row
        of the one before, until a page comes back empty.
        """
        return await anyio.to_thread.run_sync(self.read, key) or None

    def read(self, key: SessionKey) -> list[SessionStoreEntry]:
        """A transcript's entries from where `moody_transcript_start` says a resume starts, in order, a page at a time (`load`)."""
        entries: list[SessionStoreEntry] = []
        after = self.store.rpc(
            "moody_transcript_start",
            p_project=self.project_id,
            p_project_key=key["project_key"],
            p_session=key["session_id"],
            p_subpath=key.get("subpath") or "",
        )
        while page := self.store.rpc(
            "moody_transcript_page",
            p_project=self.project_id,
            p_project_key=key["project_key"],
            p_session=key["session_id"],
            p_subpath=key.get("subpath") or "",
            p_after=after,
            p_bytes=PAGE_BYTES,
            p_rows=PAGE_ROWS,
        ):
            entries.extend(row["entry"] for row in page)
            after = page[-1]["id"]
        return entries

    def compacted(self, key: SessionKey) -> int | None:
        """The id of a transcript's last compaction, either loop's, 0 where it has none, or none where it cannot be read.

        A compaction written later always has a larger id, so a turn holding
        the id from when it sent the session something knows whether a
        compaction may have summarized it away since (`agent.Agent.memory_said`).
        """
        try:
            return int(
                self.store.rpc(
                    "moody_transcript_compacted",
                    p_project=self.project_id,
                    p_project_key=key["project_key"],
                    p_session=key["session_id"],
                    p_subpath=key.get("subpath") or "",
                )
            )
        except (httpx.HTTPStatusError, httpx.TransportError, TypeError, ValueError):
            return None

    def has(self, key: SessionKey) -> bool:
        """Whether a transcript has any entry, which is whether its session can be resumed."""
        return bool(self.store.rows(TABLE, **self.scope(key), select="id", limit="1"))

    async def list_sessions(self, project_key: str) -> list[SessionStoreListEntry]:
        """The sessions written under a project key, each with when it was last written, in milliseconds."""
        rows = await anyio.to_thread.run_sync(
            lambda: self.store.rpc(
                "moody_transcript_sessions",
                p_project=self.project_id,
                p_project_key=project_key,
            )
        )
        return [
            {"session_id": row["session_id"], "mtime": int(row["mtime"])}
            for row in rows or []
        ]

    async def list_subkeys(self, key: SessionListSubkeysKey) -> list[str]:
        """The subpaths written under a session: its subagents' transcripts."""
        rows = await anyio.to_thread.run_sync(
            lambda: self.store.rpc(
                "moody_transcript_subkeys",
                p_project=self.project_id,
                p_project_key=key["project_key"],
                p_session=key["session_id"],
            )
        )
        return [row["subpath"] if isinstance(row, dict) else row for row in rows or []]

    async def delete(self, key: SessionKey) -> None:
        """Delete one transcript, and with a session's own transcript every subagent's under it."""
        scope = self.scope(key)
        if not key.get("subpath"):
            del scope["subpath"]
        await anyio.to_thread.run_sync(lambda: self.store.delete(TABLE, **scope))
