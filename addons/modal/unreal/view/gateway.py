# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Answer on the Unreal view's port: the editor's player once it serves, and a page saying Unreal is not open until then.

    python3 gateway.py PORT PAGE BACKEND_PORT

The view is reached the way the desktop is, through Modal's tunnel to the
port, so it works inside a page's frame, where Modal's connect-token cookie is
never sent. Its credential is the session's secret path (`SELKIES_SUBFOLDER`),
which the view's link carries (`unreal_view_link`): a request outside
`/<path>/` is not found, and one for `/<path>` is sent on to `/<path>/`. With no
path set, as for a session reached through a connect token, every path is
answered.

A request under the path is handed to the signalling server on loopback
(BACKEND_PORT, player/player.sh) with the path taken off its request line,
whatever it is: the player page, its scripts, its WebSocket. Each connection
carries one request (`Connection: close` is set on all but a WebSocket's), so
the request line of every request is the one rewritten, and a WebSocket's
bytes are passed through as they come once its request is sent on. Where the
server does not answer yet, the request is answered with PAGE, which carries
`X-Selkies-Modal-View: placeholder`: the page asks for itself every few
seconds and reloads once an answer comes without that header, so an open page
turns into the player by itself.

A person watching the editor is using the session even when no key or click
reaches the desktop, since their input goes to the editor over WebRTC, which
the desktop's idle counter never sees. So while a WebSocket the gateway passes
through is open (the player's signalling connection, held for as long as the
stream plays), the gateway marks the session as in use every
`ACTIVITY_SECONDS` (`SELKIES_MODAL_ACTIVITY_FILE`, session.sh's idle timeout).
A viewer who stops using the stream is disconnected by the player after a
while (`TimeoutIfIdle` on the view's link, sandbox.py's `unreal_view_link`),
which closes that connection, so a tab left open does not keep a session for
its whole lifetime.

This is Python because the base image has it, and its standard library is
enough for a proxy that only rewrites a request line and passes bytes through.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

VIEW_HEADER = b"X-Selkies-Modal-View: placeholder"
# The most a request's head may hold before the connection is closed
HEAD_LIMIT = 64 * 1024
# How long a request's head may take to arrive
HEAD_SECONDS = 30.0
# How often an open stream marks the session as in use, well inside its idle timeout
ACTIVITY_SECONDS = 10.0
NOT_FOUND = b"HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\nContent-Length: 10\r\nConnection: close\r\n\r\nNot found\n"


def rewritten(head: bytes, prefix: str) -> tuple[bytes, str] | None:
    """The request's head with `prefix` taken off its target and its connection closed after it, or `None` where its
    target is not under `prefix`; with the target as the backend sees it.

    A target of exactly `/<prefix>` comes back as the redirect marker `"redirect"`.
    """
    line, _, rest = head.partition(b"\r\n")
    parts = line.split(b" ")
    if len(parts) != 3:
        return None
    method, target, version = parts
    path = target.decode("latin-1")
    if prefix:
        if path.split("?", 1)[0] == f"/{prefix}":
            return head, "redirect"
        if not path.startswith(f"/{prefix}/"):
            return None
        path = path[len(prefix) + 1 :]
    headers = [header for header in rest.split(b"\r\n") if header]
    upgrade = any(header.lower().startswith(b"upgrade:") for header in headers)
    if not upgrade:
        headers = [header for header in headers if not header.lower().startswith(b"connection:")] + [b"Connection: close"]
    head = b" ".join((method, path.encode("latin-1"), version)) + b"\r\n" + b"\r\n".join(headers) + b"\r\n\r\n"
    return head, path


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """Pass bytes from one side to the other until the reading side ends, then end the writing side."""
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        try:
            writer.close()
        except (ConnectionError, OSError):
            pass


class Gateway:
    """The view's port: the secret path, the signalling server behind it, and the page while it is not there."""

    def __init__(self, page: bytes, backend_port: int, prefix: str, activity: Path | None = None) -> None:
        self.page = page
        self.backend_port = backend_port
        self.prefix = prefix
        self.activity = activity
        # The WebSockets passed through now: each a viewer's stream
        self.viewers = 0

    async def mark_use(self) -> None:
        """Mark the session as in use every `ACTIVITY_SECONDS` while a viewer's stream is open."""
        while True:
            if self.viewers > 0 and self.activity is not None:
                try:
                    self.activity.touch()
                except OSError:
                    pass
            await asyncio.sleep(ACTIVITY_SECONDS)

    def placeholder(self, head_only: bool) -> bytes:
        """The page, never cached, with the header the page's own check looks for."""
        body = b"" if head_only else self.page
        return (
            b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
            + f"Content-Length: {len(self.page)}\r\n".encode()
            + b"Cache-Control: no-store\r\n" + VIEW_HEADER + b"\r\nConnection: close\r\n\r\n" + body
        )

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Answer one connection: its one request, or a WebSocket passed through."""
        try:
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_SECONDS)
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError, ConnectionError):
            writer.close()
            return
        found = rewritten(head, self.prefix)
        if found is None:
            writer.write(NOT_FOUND)
            await writer.drain()
            writer.close()
            return
        head, path = found
        if path == "redirect":
            writer.write(f"HTTP/1.1 308 Permanent Redirect\r\nLocation: /{self.prefix}/\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode())
            await writer.drain()
            writer.close()
            return
        try:
            backend_reader, backend_writer = await asyncio.open_connection("127.0.0.1", self.backend_port)
        except OSError:
            writer.write(self.placeholder(head.startswith(b"HEAD ")) if path.split("?", 1)[0] in ("/", "/index.html") else NOT_FOUND)
            await writer.drain()
            writer.close()
            return
        backend_writer.write(head)
        await backend_writer.drain()
        viewer = any(line.lower().startswith(b"upgrade:") for line in head.split(b"\r\n"))
        self.viewers += viewer
        try:
            if viewer and self.activity is not None:
                self.activity.touch()
            await asyncio.gather(pipe(reader, backend_writer), pipe(backend_reader, writer))
        except OSError:
            pass
        finally:
            self.viewers -= viewer


async def serve(port: int, gateway: Gateway) -> None:
    """Listen on every address, since Modal's tunnel reaches the Sandbox on its own interface."""
    server = await asyncio.start_server(gateway.handle, "0.0.0.0", port, limit=HEAD_LIMIT)
    print(f"[unreal-view] the view is served on port {port}", file=sys.stderr, flush=True)
    marking = asyncio.create_task(gateway.mark_use())
    try:
        async with server:
            await server.serve_forever()
    finally:
        marking.cancel()


def main() -> int:
    """Serve the view on the port until stopped."""
    if len(sys.argv) != 4:
        print("usage: gateway.py PORT PAGE BACKEND_PORT", file=sys.stderr)
        return 2
    activity = os.environ.get("SELKIES_MODAL_ACTIVITY_FILE")
    gateway = Gateway(
        Path(sys.argv[2]).read_bytes(), int(sys.argv[3]), os.environ.get("SELKIES_SUBFOLDER", "").strip("/"), Path(activity) if activity else None
    )
    asyncio.run(serve(int(sys.argv[1]), gateway))
    return 0


if __name__ == "__main__":
    sys.exit(main())
