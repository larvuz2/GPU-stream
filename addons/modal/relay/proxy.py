#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-proxy`: a machine's own proxy, which sends each connected service's requests to Moody's relay.

    selkies-modal-proxy ca [DIR] [--owner UID] [--system]
    selkies-modal-proxy serve [--listen HOST:PORT] [--ca DIR]

A person's commands and the agent's reach a connected service directly: `curl
https://api.elevenlabs.io/...`, fal's own Python client, a script a person
pasted. In a Claude Code cloud session a network proxy adds the service's
credential to such a request. On a Moody machine the credentials must never be
present, since a person has a shell there and the keys are the deployment's.
The control plane's connector relay holds them (moody/control/relay.py), and
this proxy is the machine's half of it. A machine Moody starts has every
program's HTTPS pointed here (`HTTPS_PROXY`, set by the launcher together with
the certificate variables), and session.sh runs this as `serve`:

- **`CONNECT` to a connected host on port 443.** `MOODY_CONNECTOR_HOSTS` maps
  each host to its connector, as `{host: connector}` in JSON. The TLS is
  terminated here with the machine's own certificate for the host, offering
  ALPN `http/1.1` only. Each HTTP/1.1 request is read with h11, so keep-alive,
  chunked and Content-Length bodies, and `Expect: 100-continue` all work. It is
  sent to `{MOODY_RELAY_URL}/{connector}{path}` with the program's own headers
  plus `X-Moody-Relay-Token` (`MOODY_RELAY_TOKEN`) and `X-Moody-Host`, and the
  answer is streamed back as it arrives. The relay checks the token and the
  rules, drops any credential the program sent, and adds Moody's.
- **`CONNECT` to any other host.** A blind tunnel: its bytes are copied, never
  decrypted.
- **A plain `http://` request.** Forwarded as it is.

It fails closed. When the relay cannot be reached, or the machine has no relay
token, a connected host's request is answered 502 with why, and is never sent
anywhere else. A connected host the certificate does not cover is tunneled
blind, where the service refuses it for want of a credential. That happens when
`ca` was not run or `openssl` is missing. The rest of the machine's HTTPS is
untouched either way.

Its own connections, to the relay and through each tunnel, are plain sockets
opened here. They never read `HTTPS_PROXY` or `HTTP_PROXY`, which point at this
proxy and would loop a request back into it.

`ca` makes the certificates, in session.sh's root phase, before anything on the
machine makes an HTTPS request:

- a CA of the machine's own, name-constrained to the connected hosts;
- one leaf for all of those hosts (`leaf.pem`, `leaf.key`);
- `bundle.pem`, the system's CAs and that CA;
- with `--system`, the CA installed into the system's store, for programs that
  read only that store.

The CA's key is then thrown away. The hosts are fixed for a machine's life, as
they arrive in its environment, so a key kept to sign on demand would add
nothing but a key that can sign, on a machine a person has a shell on. Without
the key, and with the name constraints, the CA vouches for the connected hosts
alone, even to a program that trusts it. `bundle.pem` is written whatever else
fails: `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, and `CURL_CA_BUNDLE` name it, and
a missing file would leave every program on the machine with no CA at all. So
`ca` needs only the standard library.

Each relayed request opens a new connection to the relay. Relayed calls are few
and long (a generation, an upload of reference audio), and a fresh connection
never risks a body sent into one the relay already closed, which a pooled one
would have to replay. At most `CONNECTIONS_MOST` connections are served at
once. At most `RELAYED_MOST` requests are forwarded at once; a request waits
`QUEUE_SECONDS` for a slot, and is answered 503 after that.

The log has one line per tunnel and per forwarded request: its method, host,
path, status, sizes, and time. A query string, a header value, and a body never
appear in it, since any of them can carry a credential.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import os
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlsplit

try:
    import h11
except ImportError:
    # `ca` needs only the standard library, and runs before anything else of the session; `serve` says h11 is missing
    h11 = None

LISTEN = "127.0.0.1:3129"
CA_DIR = "/tmp/selkies-modal/ca"
# Open connections served at once, tunnels among them
CONNECTIONS_MOST = 512
# Requests forwarded at once, to the relay or as plain HTTP
RELAYED_MOST = 64
# How long a request waits for one of those slots
QUEUE_SECONDS = 30.0
# How long a kept-alive connection waits for its next request, or a request for the rest of its body
IDLE_SECONDS = 120.0
CONNECT_SECONDS = 15.0
# How long the relay may stay silent while answering: its own limit on a call (600 s) and a margin
ANSWER_SECONDS = 630.0
# A tunnel with no bytes either way for this long is closed
TUNNEL_IDLE_SECONDS = 3600.0
TUNNEL_CHECK_SECONDS = 60.0
HEAD_MOST_BYTES = 64 * 1024
CHUNK_BYTES = 64 * 1024
CERT_DAYS = 7
SYSTEM_BUNDLES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt")
SYSTEM_STORE = Path("/usr/local/share/ca-certificates/moody-machine.crt")
HOST = re.compile(r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
CONNECTOR = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
# Headers that describe one hop and are never passed on: the framing ones (Content-Length,
# Transfer-Encoding) are, since h11 frames each side by them. The rest of a hop's own, the
# transfer-coding one among them, a sender lists in its Connection header (`connection_tokens`)
HOP_BY_HOP = frozenset({
    b"connection", b"keep-alive", b"proxy-connection", b"proxy-authorization", b"proxy-authenticate", b"trailer",
    b"upgrade",
})
# A request's headers this proxy sets itself, never the program's: where it goes, the 100-continue
# it answers itself, and the relay's own
REQUEST_SET_HERE = frozenset({b"host", b"expect", b"x-moody-relay-token", b"x-moody-host"})
# The answer that opens a tunnel
GRANTED = b"HTTP/1.1 200 Connection established\r\n\r\n"
# An unstreamed refusal's own headers
REFUSAL_HEADERS = ((b"content-type", b"application/json"), (b"connection", b"close"), (b"x-moody-proxy", b"refused"))

log = logging.getLogger("selkies-modal-proxy")


def connected_hosts(text: str) -> dict[str, str]:
    """`MOODY_CONNECTOR_HOSTS` as `{host: connector}`, with any entry that is not a hostname and a connector name dropped."""
    try:
        given = json.loads(text or "{}")
    except ValueError:
        log.warning("MOODY_CONNECTOR_HOSTS is not JSON; no host is relayed")
        return {}
    if not isinstance(given, dict):
        return {}
    hosts = {}
    for host, connector in given.items():
        if isinstance(host, str) and isinstance(connector, str):
            name = host.lower().rstrip(".")
            if HOST.match(name) and CONNECTOR.match(connector):
                hosts[name] = connector
    return hosts


# The certificates (`ca`)


def openssl(*arguments: str) -> None:
    """Run one `openssl` command.

    Raises:
        OSError: there is no `openssl`.
        subprocess.CalledProcessError: it refused, with why on its standard error.
    """
    subprocess.run(["openssl", *arguments], check=True, capture_output=True, timeout=60)


def certificate_config(hosts: list[str]) -> str:
    """The OpenSSL configuration of the machine's CA and its leaf: the CA limited to `hosts`, the leaf naming them all."""
    permitted = ",".join(f"permitted;DNS:{host}" for host in hosts)
    names = ",".join(f"DNS:{host}" for host in hosts)
    return (
        "[req]\ndistinguished_name = dn\nprompt = no\n"
        f"[dn]\nCN = Moody machine CA {secrets.token_hex(4)}\n"
        "[ca]\nbasicConstraints = critical,CA:TRUE,pathlen:0\nkeyUsage = critical,keyCertSign,cRLSign\n"
        f"subjectKeyIdentifier = hash\nnameConstraints = critical,{permitted}\n"
        "[leaf]\nbasicConstraints = critical,CA:FALSE\nkeyUsage = critical,digitalSignature\n"
        "extendedKeyUsage = serverAuth\nsubjectKeyIdentifier = hash\nauthorityKeyIdentifier = keyid:always\n"
        f"subjectAltName = {names}\n"
    )


def sign(hosts: list[str], into: Path) -> None:
    """Make the machine's CA and one leaf for `hosts` in `into`: `ca.pem`, `leaf.pem`, and `leaf.key`, never the CA's key.

    Raises:
        OSError: there is no `openssl`, or `into` cannot be written.
        subprocess.CalledProcessError: `openssl` refused.
    """
    with tempfile.TemporaryDirectory(prefix="moody-ca-") as scratch:
        work = Path(scratch)
        config = work / "ca.cnf"
        config.write_text(certificate_config(hosts))
        openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                "-keyout", str(work / "ca.key"), "-out", str(work / "ca.pem"), "-days", str(CERT_DAYS),
                "-config", str(config), "-extensions", "ca")
        openssl("genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", str(work / "leaf.key"))
        openssl("req", "-new", "-key", str(work / "leaf.key"), "-config", str(config), "-subj", f"/CN={hosts[0]}",
                "-out", str(work / "leaf.csr"))
        openssl("x509", "-req", "-in", str(work / "leaf.csr"), "-CA", str(work / "ca.pem"), "-CAkey", str(work / "ca.key"),
                "-set_serial", f"0x{secrets.token_hex(16)}", "-days", str(CERT_DAYS), "-extfile", str(config),
                "-extensions", "leaf", "-out", str(work / "leaf.pem"))
        for name in ("ca.pem", "leaf.pem", "leaf.key"):
            shutil.copyfile(work / name, into / name)


def system_bundle() -> str:
    """The system's CA certificates as one PEM text, or an empty one where none is found."""
    for path in SYSTEM_BUNDLES:
        with contextlib.suppress(OSError):
            return Path(path).read_text()
    with contextlib.suppress(ImportError, OSError):
        import certifi

        return Path(certifi.where()).read_text()
    found = ssl.get_default_verify_paths().cafile
    if found:
        with contextlib.suppress(OSError):
            return Path(found).read_text()
    return ""


def make_directory(directory: Path, owner: int | None) -> None:
    """`directory` and any missing parent, each made the session's (`owner`) as session.sh would have made it."""
    missing = []
    for path in (directory, *directory.parents):
        if path.exists():
            break
        missing.append(path)
    for path in reversed(missing):
        path.mkdir(mode=0o700)
        if owner is not None:
            os.chown(path, owner, owner)
    directory.chmod(0o755)


def install_in_system_store(ca: Path) -> str:
    """Add the machine's CA to the system's store, for programs that read only that; returns what became of it."""
    if not shutil.which("update-ca-certificates"):
        return "the system has no update-ca-certificates, so only bundle.pem holds it"
    try:
        SYSTEM_STORE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ca, SYSTEM_STORE)
        subprocess.run(["update-ca-certificates"], check=True, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as error:
        return f"it is not in the system's store ({type(error).__name__}), only in bundle.pem"
    return "and in the system's store"


def make_ca(directory: Path, owner: int | None, system: bool) -> int:
    """`ca`: the machine's CA and leaf for its connected hosts, and the bundle, which is written whatever else fails.

    A CA is made only where the machine has a relay and connected hosts.
    `owner` is the session's user, which every file is handed to when this
    runs as root; `system` also installs the CA into the system's store.
    """
    previous = os.umask(0o077)
    try:
        owner = owner if owner is not None and os.geteuid() == 0 else None
        make_directory(directory, owner)
        for name in ("ca.pem", "leaf.pem", "leaf.key", "hosts.json", "bundle.pem"):
            (directory / name).unlink(missing_ok=True)
        hosts = sorted(connected_hosts(os.environ.get("MOODY_CONNECTOR_HOSTS", ""))) if os.environ.get("MOODY_RELAY_URL") else []
        said = "no connected hosts, so no CA"
        signed = False
        if hosts:
            try:
                sign(hosts, directory)
                (directory / "hosts.json").write_text(json.dumps(hosts) + "\n")
                signed = True
                said = f"a CA for {', '.join(hosts)}"
            except (OSError, subprocess.SubprocessError) as error:
                said = f"no CA ({type(error).__name__}: {getattr(error, 'stderr', b'') or error}); connected hosts go out as they are"
        bundle = system_bundle()
        if signed:
            bundle = bundle.rstrip("\n") + "\n" + (directory / "ca.pem").read_text()
        partial = directory / "bundle.pem.part"
        partial.write_text(bundle)
        partial.rename(directory / "bundle.pem")
        for name, mode in (("ca.pem", 0o644), ("leaf.pem", 0o644), ("hosts.json", 0o644), ("leaf.key", 0o600), ("bundle.pem", 0o644)):
            path = directory / name
            if path.exists():
                path.chmod(mode)
                if owner is not None:
                    os.chown(path, owner, owner)
        if signed and system and os.geteuid() == 0:
            said += ", " + install_in_system_store(directory / "ca.pem")
        print(f"selkies-modal-proxy: {said}; {directory / 'bundle.pem'} holds the system's CAs" + (" and it" if signed else ""))
        return 0
    finally:
        os.umask(previous)


# The proxy (`serve`)


@dataclass(frozen=True)
class Relay:
    """Where the relay is: the address from `MOODY_RELAY_URL`, the path its connectors are under, and the machine's token."""

    tls: bool
    host: str
    port: int
    base: str
    token: str

    @property
    def authority(self) -> bytes:
        """The relay's `Host` header."""
        default = 443 if self.tls else 80
        return (self.host if self.port == default else f"{self.host}:{self.port}").encode()


def relay_of(url: str, token: str) -> Relay | None:
    """The relay `MOODY_RELAY_URL` names, or `None` where it names none this proxy can reach."""
    try:
        split = urlsplit(url)
        port = split.port
    except ValueError:
        return None
    if split.scheme not in ("http", "https") or not split.hostname:
        return None
    tls = split.scheme == "https"
    return Relay(tls, split.hostname, port or (443 if tls else 80), split.path.rstrip("/"), token)


@dataclass(frozen=True)
class Destination:
    """Where one request is forwarded: the address, the target and headers it goes with, and what to log it as."""

    host: str
    port: int
    tls: ssl.SSLContext | None
    target: bytes
    headers: tuple[tuple[bytes, bytes], ...]
    asked: str
    path: str
    connector: str | None


def authority_of(target: bytes) -> tuple[str, int] | None:
    """A `CONNECT` target's host and port, the host lowercased and bare of IPv6 brackets."""
    try:
        text = target.decode("ascii")
    except UnicodeDecodeError:
        return None
    host, _, port = text.rpartition(":")
    if not host or not port.isdigit() or not 0 < int(port) < 65536:
        return None
    return host.strip("[]").lower().rstrip("."), int(port)


def origin_path(target: bytes) -> bytes | None:
    """A request target in origin form (`/path?query`), from either form a client sends, or `None` for neither."""
    if target.startswith(b"/"):
        return target
    lowered = target.lower()
    for scheme in (b"https://", b"http://"):
        if lowered.startswith(scheme):
            rest = target[len(scheme):]
            cut = min((at for at in (rest.find(b"/"), rest.find(b"?")) if at >= 0), default=-1)
            return b"/" if cut < 0 else (rest[cut:] if rest[cut:cut + 1] == b"/" else b"/" + rest[cut:])
    return None


def logged_path(path: bytes) -> str:
    """A path as the log shows it: without its query, which can carry a credential, and short."""
    return path.split(b"?", 1)[0][:200].decode("ascii", "replace")


def connection_tokens(headers: Iterable[tuple[bytes, bytes]]) -> set[bytes]:
    """The header names a message's `Connection` header lists, which are this hop's alone."""
    return {token.strip().lower() for name, value in headers if name == b"connection" for token in value.split(b",")}


async def receive(conn: h11.Connection, reader: asyncio.StreamReader, seconds: float) -> object:
    """The next h11 event of a connection, or `h11.PAUSED`, reading from `reader` as it needs, at most `seconds` between reads.

    Raises:
        asyncio.TimeoutError: nothing arrived in time.
        h11.RemoteProtocolError: the peer broke HTTP/1.1.
    """
    while True:
        event = conn.next_event()
        if event is not h11.NEED_DATA:
            return event
        conn.receive_data(await asyncio.wait_for(reader.read(CHUNK_BYTES), seconds))


def reusable(conn: h11.Connection) -> bool:
    """Whether a connection can carry another request: both messages whole, and neither side asked to close it."""
    return conn.our_state is h11.DONE and conn.their_state is h11.DONE


async def send(writer: asyncio.StreamWriter, data: bytes | None) -> None:
    """Write bytes h11 made, and wait until they are on their way."""
    if data:
        writer.write(data)
    await writer.drain()


async def refuse(conn: h11.Connection | None, writer: asyncio.StreamWriter, status: int, error: str, detail: str) -> None:
    """Answer a request with a refusal of this proxy's own, as JSON, and say the connection closes after it."""
    body = json.dumps({"error": error, "detail": detail}).encode()
    headers = [*REFUSAL_HEADERS, (b"content-length", str(len(body)).encode())]
    if conn is not None and conn.our_state is h11.SEND_RESPONSE:
        with contextlib.suppress(h11.LocalProtocolError):
            await send(writer, conn.send(h11.Response(status_code=status, headers=headers)) + conn.send(h11.Data(data=body)) + conn.send(h11.EndOfMessage()))
            return
    head = b"".join(name + b": " + value + b"\r\n" for name, value in headers)
    await send(writer, f"HTTP/1.1 {status} Refused\r\n".encode() + head + b"\r\n" + body)


class Proxy:
    """The proxy's state: which hosts it relays, where the relay is, its certificates, and its limits."""

    def __init__(self, hosts: dict[str, str], relay: Relay | None, tls: ssl.SSLContext | None) -> None:
        self.hosts = hosts
        self.relay = relay
        self.tls = tls
        self.relay_tls = ssl.create_default_context() if relay is not None and relay.tls else None
        self.open = 0
        self.slots = asyncio.Semaphore(RELAYED_MOST)

    async def connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Serve one client connection until it closes, whatever goes wrong on it."""
        if self.open >= CONNECTIONS_MOST:
            with contextlib.suppress(OSError):
                await refuse(None, writer, 503, "proxy_busy", "This machine's proxy has too many connections open; try again shortly.")
            writer.close()
            return
        self.open += 1
        try:
            await self.plain(reader, writer)
        except h11.RemoteProtocolError:
            with contextlib.suppress(OSError):
                await refuse(None, writer, 400, "bad_request", "The request is not HTTP/1.1 this proxy can read.")
        except (OSError, asyncio.TimeoutError, ssl.SSLError, h11.LocalProtocolError) as error:
            log.debug("connection ended: %s", type(error).__name__)
        finally:
            self.open -= 1
            writer.close()
            with contextlib.suppress(OSError, ssl.SSLError, asyncio.TimeoutError):
                await asyncio.wait_for(writer.wait_closed(), CONNECT_SECONDS)

    async def plain(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """A connection as it arrives: a `CONNECT`, or plain `http://` requests kept alive between them.

        The first head is read here, to its blank line and not a byte further.
        A `CONNECT` is read without h11, which refuses one with no `Host`
        header, though its target names the host and some clients send none.
        Any bytes a client sends after it stay unread for the tunnel. A
        `CONNECT` after plain requests on the same connection is refused,
        since no client sends one there.
        """
        try:
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), IDLE_SECONDS)
        except asyncio.IncompleteReadError:
            return
        except asyncio.LimitOverrunError:
            await refuse(None, writer, 431, "head_too_large", f"A request head is at most {HEAD_MOST_BYTES} bytes.")
            return
        method, _, rest = head.split(b"\r\n", 1)[0].partition(b" ")
        if method == b"CONNECT":
            await self.connect(rest.rpartition(b" ")[0], reader, writer)
            return
        conn = h11.Connection(h11.SERVER, max_incomplete_event_size=HEAD_MOST_BYTES)
        conn.receive_data(head)
        while True:
            request = await receive(conn, reader, IDLE_SECONDS)
            if not isinstance(request, h11.Request):
                return
            if request.method == b"CONNECT":
                await refuse(conn, writer, 400, "bad_request", "A CONNECT opens its own connection to this proxy.")
                return
            destination = self.plain_destination(request)
            if destination is None:
                await refuse(conn, writer, 400, "bad_request", "A request to this proxy is a CONNECT or names an http:// address.")
                return
            if not await self.exchange(conn, request, reader, writer, destination) or not reusable(conn):
                return
            conn.start_next_cycle()

    def plain_destination(self, request: h11.Request) -> Destination | None:
        """Where a plain `http://` request goes: its own host, as it was asked."""
        try:
            split = urlsplit(request.target.decode("ascii"))
            port = split.port or 80
        except (UnicodeDecodeError, ValueError):
            return None
        if split.scheme != "http" or not split.hostname:
            return None
        path = origin_path(request.target) or b"/"
        return Destination(split.hostname, port, None, path, ((b"host", split.netloc.encode()),), split.hostname, logged_path(path), None)

    def relay_destination(self, request: h11.Request, host: str, connector: str) -> Destination | None:
        """Where a connected host's request goes: the relay, under its connector, with the machine's token and the host."""
        path = origin_path(request.target)
        if path is None or self.relay is None:
            return None
        return Destination(
            self.relay.host,
            self.relay.port,
            self.relay_tls,
            f"{self.relay.base}/{connector}".encode() + path,
            ((b"host", self.relay.authority), (b"x-moody-relay-token", self.relay.token.encode()), (b"x-moody-host", host.encode())),
            host,
            logged_path(path),
            connector,
        )

    async def connect(self, target: bytes, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """A `CONNECT` to `target`: terminated and relayed for a connected host on 443, a blind tunnel to anything else."""
        address = authority_of(target)
        if address is None:
            await refuse(None, writer, 400, "bad_request", "CONNECT names a host and a port.")
            return
        host, port = address
        connector = self.hosts.get(host) if port == 443 and self.tls is not None else None
        if connector is None:
            await self.tunnel(writer, reader, host, port)
            return
        await send(writer, GRANTED)
        try:
            await writer.start_tls(self.tls, ssl_handshake_timeout=CONNECT_SECONDS)
        except (OSError, ssl.SSLError, asyncio.TimeoutError) as error:
            log.info("%s: TLS not set up (%s); a program that does not trust this machine's CA fails here", host, type(error).__name__)
            return
        inner = h11.Connection(h11.SERVER, max_incomplete_event_size=HEAD_MOST_BYTES)
        while True:
            request = await receive(inner, reader, IDLE_SECONDS)
            if not isinstance(request, h11.Request):
                return
            destination = self.relay_destination(request, host, connector)
            if destination is None:
                await refuse(inner, writer, 400, "bad_request", "The request names no path.")
                return
            if not await self.exchange(inner, request, reader, writer, destination) or not reusable(inner):
                return
            inner.start_next_cycle()

    async def tunnel(self, writer: asyncio.StreamWriter, reader: asyncio.StreamReader, host: str, port: int) -> None:
        """A blind tunnel to `host:port`: its bytes copied both ways, never read, until both ends close, either is cut
        off, or it falls idle.

        An end that closes in order leaves the other way open: a program that has sent its whole request is still owed
        the answer. An end that is cut off is owed nothing, so the other is closed at once. Left open, it would wait out
        the idle limit for an end that is gone.
        """
        started = time.monotonic()
        try:
            far_reader, far_writer = await asyncio.wait_for(asyncio.open_connection(host, port), CONNECT_SECONDS)
        except (OSError, asyncio.TimeoutError) as error:
            log.info("tunnel %s:%s: not reached (%s)", host, port, type(error).__name__)
            await refuse(None, writer, 502, "host_unreachable", f"{host}:{port} could not be reached from this machine.")
            return
        await send(writer, GRANTED)
        moved = {"up": 0, "down": 0, "at": time.monotonic()}

        async def pipe(source: asyncio.StreamReader, sink: asyncio.StreamWriter, way: str) -> bool:
            """Copy one way until it ends; whether it ended in order, neither end cut off."""
            try:
                while data := await source.read(CHUNK_BYTES):
                    moved[way] += len(data)
                    moved["at"] = time.monotonic()
                    sink.write(data)
                    await sink.drain()
                if sink.can_write_eof():
                    sink.write_eof()
            except OSError:
                return False
            return True

        pending = {asyncio.ensure_future(pipe(reader, far_writer, "up")), asyncio.ensure_future(pipe(far_reader, writer, "down"))}
        try:
            while pending:
                ended, pending = await asyncio.wait(pending, timeout=TUNNEL_CHECK_SECONDS, return_when=asyncio.FIRST_COMPLETED)
                if not all(task.result() for task in ended) or time.monotonic() - moved["at"] >= TUNNEL_IDLE_SECONDS:
                    break
        finally:
            for task in pending:
                task.cancel()
            far_writer.close()
        log.info("tunnel %s:%s: %d B up, %d B down, %.1f s", host, port, moved["up"], moved["down"], time.monotonic() - started)

    async def exchange(self, conn: h11.Connection, request: h11.Request, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, destination: Destination) -> bool:
        """Forward one request and stream its answer back; returns whether the connection can carry another request."""
        started, status, sizes = time.monotonic(), 0, {"up": 0, "down": 0}
        what = f"{destination.connector or 'http'} {request.method.decode('ascii', 'replace')} {destination.asked}{destination.path}"
        try:
            await asyncio.wait_for(self.slots.acquire(), QUEUE_SECONDS)
        except asyncio.TimeoutError:
            status = 503
            await refuse(conn, writer, 503, "proxy_busy", f"This machine's proxy has {RELAYED_MOST} requests in flight; try again shortly.")
            log.info("%s: 503, busy", what)
            return False
        try:
            if destination.connector is not None and not (self.relay and self.relay.token):
                status = 502
                await refuse(conn, writer, 502, "no_relay_token", f"This machine has no relay token, so nothing was sent to {destination.asked}.")
                return False
            try:
                far_reader, far_writer = await asyncio.wait_for(
                    asyncio.open_connection(destination.host, destination.port, ssl=destination.tls,
                                            server_hostname=destination.host if destination.tls else None),
                    CONNECT_SECONDS,
                )
            except (OSError, asyncio.TimeoutError, ssl.SSLError) as error:
                status = 502
                if destination.connector is not None:
                    detail = f"Moody's connector relay could not be reached ({type(error).__name__}), so nothing was sent to {destination.asked}. Try again in a moment."
                    await refuse(conn, writer, 502, "moody_relay_unreachable", detail)
                else:
                    await refuse(conn, writer, 502, "host_unreachable", f"{destination.asked} could not be reached from this machine.")
                return False
            try:
                status, whole = await self.carry(conn, request, reader, writer, far_reader, far_writer, destination, sizes)
                return whole
            finally:
                far_writer.close()
        finally:
            self.slots.release()
            log.info("%s: %s, %d B up, %d B down, %d ms", what, status or "closed", sizes["up"], sizes["down"], (time.monotonic() - started) * 1000)

    async def carry(
        self,
        conn: h11.Connection,
        request: h11.Request,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        far_reader: asyncio.StreamReader,
        far_writer: asyncio.StreamWriter,
        destination: Destination,
        sizes: dict[str, int],
    ) -> tuple[int, bool]:
        """Send a request and its body over an open connection, and stream the answer back.

        Returns the answer's status (0 for none) and whether both messages went
        whole, so that the client's connection can carry another request.
        """
        far = h11.Connection(h11.CLIENT, max_incomplete_event_size=HEAD_MOST_BYTES)
        dropped = HOP_BY_HOP | REQUEST_SET_HERE | connection_tokens(request.headers)
        headers = [(name, value) for name, value in request.headers if name not in dropped] + list(destination.headers)
        whole = True
        try:
            await send(far_writer, far.send(h11.Request(method=request.method, target=destination.target, headers=headers)))
            if conn.they_are_waiting_for_100_continue:
                await send(writer, conn.send(h11.InformationalResponse(status_code=100, headers=[])))
            while True:
                event = await receive(conn, reader, IDLE_SECONDS)
                if isinstance(event, h11.Data):
                    sizes["up"] += len(event.data)
                    await asyncio.wait_for(send(far_writer, far.send(h11.Data(data=event.data))), ANSWER_SECONDS)
                elif isinstance(event, h11.EndOfMessage):
                    await send(far_writer, far.send(h11.EndOfMessage()))
                    break
                else:
                    return 0, False
        except (OSError, ssl.SSLError):
            # The far end stopped reading, as a server refusing a request does before its body is in: its answer may be waiting
            whole = False
        try:
            answer = await receive(far, far_reader, ANSWER_SECONDS)
            while isinstance(answer, h11.InformationalResponse):
                answer = await receive(far, far_reader, ANSWER_SECONDS)
        except (OSError, ssl.SSLError, asyncio.TimeoutError, h11.RemoteProtocolError) as error:
            answer = error
        if not isinstance(answer, h11.Response):
            source = "Moody's connector relay" if destination.connector else destination.asked
            await refuse(conn, writer, 502, "no_answer", f"{source} gave no answer; the request may or may not have reached it.")
            return 502, False
        dropped = HOP_BY_HOP | connection_tokens(answer.headers)
        kept = [(name, value) for name, value in answer.headers if name not in dropped]
        await send(writer, conn.send(h11.Response(status_code=answer.status_code, headers=kept, reason=answer.reason)))
        try:
            while True:
                event = await receive(far, far_reader, ANSWER_SECONDS)
                if isinstance(event, h11.Data):
                    sizes["down"] += len(event.data)
                    await send(writer, conn.send(h11.Data(data=event.data)))
                elif isinstance(event, h11.EndOfMessage):
                    await send(writer, conn.send(h11.EndOfMessage()))
                    return answer.status_code, whole
                else:
                    return answer.status_code, False
        except (OSError, ssl.SSLError, asyncio.TimeoutError, h11.RemoteProtocolError):
            # Cut off partway: the client sees its answer end early, as it would have from the service
            return answer.status_code, False


def server_tls(directory: Path) -> tuple[ssl.SSLContext | None, set[str]]:
    """The TLS this proxy terminates connected hosts with, and the hosts its certificate covers; `None` and none without one."""
    try:
        covered = set(json.loads((directory / "hosts.json").read_text()))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(directory / "leaf.pem", directory / "leaf.key")
        context.set_alpn_protocols(["http/1.1"])
    except (OSError, ValueError, ssl.SSLError):
        return None, set()
    return context, covered


async def serve(listen: str, directory: Path) -> int:
    """`serve`: the proxy on `listen` until it is stopped; 1 at once where h11 is missing."""
    if h11 is None:
        log.error("h11 is not installed, so there is no proxy: the studio's Python carries it (studio/python.lock)")
        return 1
    asked = connected_hosts(os.environ.get("MOODY_CONNECTOR_HOSTS", ""))
    relay = relay_of(os.environ.get("MOODY_RELAY_URL", ""), os.environ.get("MOODY_RELAY_TOKEN", ""))
    tls, covered = server_tls(directory)
    hosts = {host: connector for host, connector in asked.items() if host in covered} if relay is not None and tls is not None else {}
    if asked and relay is None:
        log.warning("no MOODY_RELAY_URL this proxy can reach; every host is tunneled as it is")
    elif set(asked) - set(hosts):
        log.warning("no certificate covers %s; tunneled as they are", ", ".join(sorted(set(asked) - set(hosts))))
    if relay is not None and not relay.token:
        log.warning("no MOODY_RELAY_TOKEN; requests to connected hosts are refused here")
    proxy = Proxy(hosts, relay, tls)
    host, _, port = listen.rpartition(":")
    server = await asyncio.start_server(proxy.connection, host.strip("[]") or "127.0.0.1", int(port), limit=HEAD_MOST_BYTES, backlog=1024)
    relayed = ", ".join(f"{host} ({connector})" for host, connector in sorted(hosts.items())) or "nothing"
    where = f"{'https' if relay.tls else 'http'}://{relay.authority.decode()}{relay.base}" if relay else "no relay"
    bound = server.sockets[0].getsockname()
    log.info("listening on %s:%d; relaying %s to %s; every other host tunneled", bound[0], bound[1], relayed, where)
    async with server:
        await server.serve_forever()
    return 0


def main(arguments: list[str] | None = None) -> int:
    """Run the command asked for."""
    parser = argparse.ArgumentParser(prog="selkies-modal-proxy", description="A machine's proxy to Moody's connector relay.")
    commands = parser.add_subparsers(dest="command", required=True)
    made = commands.add_parser("ca", help="the machine's CA, its leaf for the connected hosts, and bundle.pem")
    made.add_argument("directory", nargs="?", default=os.environ.get("SELKIES_MODAL_CA_DIR") or CA_DIR)
    made.add_argument("--owner", type=int, help="the user every file is handed to, when run as root")
    made.add_argument("--system", action="store_true", help="also install the CA into the system's store")
    served = commands.add_parser("serve", help="the proxy")
    served.add_argument("--listen", default=LISTEN)
    served.add_argument("--ca", default=os.environ.get("SELKIES_MODAL_CA_DIR") or CA_DIR)
    options = parser.parse_args(arguments)
    if options.command == "ca":
        return make_ca(Path(options.directory), options.owner, options.system)
    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(asctime)s selkies-modal-proxy: %(message)s")
    with contextlib.suppress(KeyboardInterrupt):
        return asyncio.run(serve(options.listen, Path(options.ca)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
