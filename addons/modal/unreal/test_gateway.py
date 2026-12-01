# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Unreal view's gateway (`view/gateway.py`) over real sockets, with a stand-in for the signalling server behind it."""

from __future__ import annotations

import asyncio
import importlib.util
import socket
from pathlib import Path
from typing import Any

spec = importlib.util.spec_from_file_location("gateway", Path(__file__).with_name("view") / "gateway.py")
gateway = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)

PAGE = b"<!doctype html><title>Unreal is not open yet</title>"
SECRET = "Zx81secretPath"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


async def ask(port: int, request: bytes) -> bytes:
    """Send one request to the gateway and read everything it answers until it closes."""
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(request)
    await writer.drain()
    answer = await asyncio.wait_for(reader.read(), 5)
    writer.close()
    return answer


async def started(port: int, backend: int, prefix: str = SECRET) -> asyncio.base_events.Server:
    view = gateway.Gateway(PAGE, backend, prefix)
    return await asyncio.start_server(view.handle, "127.0.0.1", port)


def test_outside_the_secret_path_nothing_is_answered_and_the_bare_path_is_sent_on() -> None:
    async def scenario() -> None:
        port = free_port()
        async with await started(port, free_port()):
            assert (await ask(port, b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")).startswith(b"HTTP/1.1 404")
            assert (await ask(port, b"GET /wrong/ HTTP/1.1\r\nHost: x\r\n\r\n")).startswith(b"HTTP/1.1 404")
            moved = await ask(port, f"GET /{SECRET} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            assert moved.startswith(b"HTTP/1.1 308") and f"Location: /{SECRET}/".encode() in moved

    asyncio.run(scenario())


def test_until_the_signalling_server_answers_the_page_is_served_with_its_marker() -> None:
    async def scenario() -> None:
        port = free_port()
        async with await started(port, free_port()):
            page = await ask(port, f"GET /{SECRET}/ HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            assert page.startswith(b"HTTP/1.1 200") and b"X-Selkies-Modal-View: placeholder" in page and page.endswith(PAGE)
            head = await ask(port, f"HEAD /{SECRET}/ HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            assert b"X-Selkies-Modal-View: placeholder" in head and not head.endswith(PAGE)
            assert (await ask(port, f"GET /{SECRET}/player.js HTTP/1.1\r\nHost: x\r\n\r\n".encode())).startswith(b"HTTP/1.1 404")

    asyncio.run(scenario())


def test_under_the_path_a_request_reaches_the_server_without_the_path_and_closes_after_it() -> None:
    seen: list[bytes] = []

    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        seen.append(await reader.readuntil(b"\r\n\r\n"))
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\n\r\nplayer")
        await writer.drain()
        writer.close()

    async def scenario() -> None:
        port, behind = free_port(), free_port()
        async with await asyncio.start_server(backend, "127.0.0.1", behind), await started(port, behind):
            answer = await ask(port, f"GET /{SECRET}/player.js?v=1 HTTP/1.1\r\nHost: x\r\nConnection: keep-alive\r\n\r\n".encode())
        assert answer.endswith(b"player") and b"placeholder" not in answer
        line, *headers = seen[0].decode().strip().split("\r\n")
        assert line == "GET /player.js?v=1 HTTP/1.1"
        assert "Connection: close" in headers and "Connection: keep-alive" not in headers

    asyncio.run(scenario())


def test_a_websocket_is_passed_through_both_ways_once_its_request_is_sent_on() -> None:
    seen: dict[str, Any] = {}

    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        seen["head"] = await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
        await writer.drain()
        writer.write(b"from-server:" + await reader.readexactly(11))
        await writer.drain()
        writer.close()

    async def scenario() -> bytes:
        port, behind = free_port(), free_port()
        async with await asyncio.start_server(backend, "127.0.0.1", behind), await started(port, behind):
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(f"GET /{SECRET}/ HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n".encode())
            writer.write(b"from-client")
            await writer.drain()
            answer = await asyncio.wait_for(reader.read(), 5)
            writer.close()
            return answer

    answer = asyncio.run(scenario())
    assert answer.startswith(b"HTTP/1.1 101") and answer.endswith(b"from-server:from-client")
    assert seen["head"].startswith(b"GET / HTTP/1.1") and b"Connection: Upgrade" in seen["head"], "a WebSocket keeps its upgrade"


def test_without_a_secret_path_every_path_is_answered() -> None:
    async def scenario() -> None:
        port = free_port()
        async with await started(port, free_port(), prefix=""):
            assert b"placeholder" in await ask(port, b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")

    asyncio.run(scenario())


def test_an_open_stream_marks_the_session_in_use_and_a_closed_one_or_a_page_request_does_not(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(gateway, "ACTIVITY_SECONDS", 0.05)
    activity = tmp_path / "activity"
    release = asyncio.Event()

    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        head = await reader.readuntil(b"\r\n\r\n")
        if b"Upgrade:" in head:
            writer.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
            await writer.drain()
            await release.wait()
        else:
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\n\r\nplayer")
            await writer.drain()
        writer.close()

    def touched() -> bool:
        if not activity.exists():
            return False
        activity.unlink()
        return True

    async def scenario() -> list[bool]:
        port, behind = free_port(), free_port()
        view = gateway.Gateway(PAGE, behind, SECRET, activity)
        marking = asyncio.create_task(view.mark_use())
        seen = []
        async with await asyncio.start_server(backend, "127.0.0.1", behind), await asyncio.start_server(view.handle, "127.0.0.1", port):
            await ask(port, f"GET /{SECRET}/player.html HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            await asyncio.sleep(0.2)
            seen.append(touched())
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(f"GET /{SECRET}/ HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n".encode())
            await writer.drain()
            await reader.readuntil(b"\r\n\r\n")
            for _ in range(3):
                await asyncio.sleep(0.2)
                seen.append(touched())
            release.set()
            writer.close()
            await asyncio.sleep(0.2)
            touched()
            await asyncio.sleep(0.3)
            seen.append(touched())
            seen.append(view.viewers == 0)
        marking.cancel()
        return seen

    page, *streaming, after, counted_out = asyncio.run(scenario())
    assert not page, "loading the page is not use of the session"
    assert all(streaming), "an open stream marks it as in use, again and again"
    assert not after and counted_out, "a closed stream no longer does"
