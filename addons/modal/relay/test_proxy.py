# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The machine's proxy (`proxy.py`) between programs and a stand-in of the control plane's relay.

Each test makes a machine's certificates with `proxy.py ca`, as session.sh's
root phase does, and runs `proxy.py serve` on a free loopback port. Then
programs reach it as a machine's do: curl and Python through `HTTPS_PROXY` and
the bundle, and a raw client for what neither shows. The stand-in records what
the relay was sent. Requests for connected hosts never leave the loopback, so
no test needs the network.
"""

from __future__ import annotations

import json
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import h11
import pytest

PROXY = Path(__file__).resolve().parent / "proxy.py"
HOSTS = {"treg.to": "treg", "api.elevenlabs.io": "elevenlabs"}
TOKEN = "mrl_session1.TOKEN-SECRET-0123"


class StandIn(BaseHTTPRequestHandler):
    """The relay as the proxy reaches it: what it was sent is in `seen`, and it answers with what it saw."""

    protocol_version = "HTTP/1.1"
    seen: list[dict] = []

    def log_message(self, *_: object) -> None:
        pass

    def body(self) -> bytes:
        if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
            parts = []
            while size := int(self.rfile.readline().split(b";")[0], 16):
                parts.append(self.rfile.read(size))
                self.rfile.readline()
            self.rfile.readline()
            return b"".join(parts)
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def handle_any(self) -> None:
        sent = {"method": self.command, "path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": self.body()}
        StandIn.seen.append(sent)
        answer = json.dumps({"path": self.path, "size": len(sent["body"])}).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("x-treg-cost-micro", "800")
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    do_GET = do_POST = do_PUT = do_DELETE = handle_any


def serve_in_thread(server: ThreadingHTTPServer) -> int:
    """Serve on a thread and return the port."""
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def closed_port() -> int:
    """A loopback port nothing listens on."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@dataclass
class Machine:
    """A proxy as a machine runs it: where it listens, its bundle, and its log."""

    port: int
    bundle: Path
    log: Path

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def environment(self) -> dict[str, str]:
        """A program's environment on the machine: every proxy variable pointing here, nothing exempt."""
        kept = {name: value for name, value in os.environ.items() if name.lower() not in ("https_proxy", "http_proxy", "no_proxy", "all_proxy")}
        return {**kept, "HTTPS_PROXY": self.url, "https_proxy": self.url, "HTTP_PROXY": self.url, "http_proxy": self.url}

    def curl(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(["curl", "-sS", "--cacert", str(self.bundle), *arguments], capture_output=True, env=self.environment(), timeout=30)


def start_machine(tmp_path: Path, relay_url: str) -> tuple[Machine, subprocess.Popen]:
    """Make the certificates and start the proxy with a machine's relay variables; returns once it listens."""
    environment = {**os.environ, "MOODY_RELAY_URL": relay_url, "MOODY_RELAY_TOKEN": TOKEN, "MOODY_CONNECTOR_HOSTS": json.dumps(HOSTS)}
    ca = tmp_path / "ca"
    subprocess.run([sys.executable, str(PROXY), "ca", str(ca)], check=True, env=environment, capture_output=True)
    log = tmp_path / "proxy.log"
    with log.open("wb") as written:
        process = subprocess.Popen([sys.executable, str(PROXY), "serve", "--listen", "127.0.0.1:0", "--ca", str(ca)], env=environment, stderr=written)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        found = re.search(r"listening on 127\.0\.0\.1:(\d+);", log.read_text())
        if found:
            return Machine(int(found.group(1)), ca / "bundle.pem", log), process
        time.sleep(0.05)
    process.kill()
    raise AssertionError(f"the proxy did not start: {log.read_text()}")


def logged_once(machine: Machine, text: str, seconds: float = 5.0) -> str:
    """The proxy's log once it holds `text`, since a request's line is written after its answer has gone out."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        logged = machine.log.read_text()
        if text in logged:
            return logged
        time.sleep(0.05)
    raise AssertionError(f"{text!r} never reached the log: {machine.log.read_text()}")


@pytest.fixture
def machine(tmp_path: Path) -> Iterator[Machine]:
    """A proxy relaying to the stand-in."""
    StandIn.seen = []
    relay = ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    port = serve_in_thread(relay)
    started, process = start_machine(tmp_path, f"http://127.0.0.1:{port}/v1/relay")
    yield started
    process.terminate()
    process.wait(10)
    relay.shutdown()


def test_curl_and_python_reach_a_connected_host_through_the_relay_with_the_machines_token_and_the_asked_host(machine: Machine) -> None:
    fetched = machine.curl("https://treg.to/catalog/search?q=voice")
    assert fetched.returncode == 0, fetched.stderr
    assert json.loads(fetched.stdout) == {"path": "/v1/relay/treg/catalog/search?q=voice", "size": 0}
    context = ssl.create_default_context(cafile=str(machine.bundle))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"https": machine.url}), urllib.request.HTTPSHandler(context=context))
    sent = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/v1", data=b'{"text": "hi"}', method="POST",
                                  headers={"Content-Type": "application/json", "xi-api-key": "placeholder"})
    with opener.open(sent, timeout=30) as answer:
        assert answer.status == 200 and answer.headers["x-treg-cost-micro"] == "800"
        assert json.loads(answer.read()) == {"path": "/v1/relay/elevenlabs/v1/text-to-speech/v1", "size": 14}
    searched, spoken = StandIn.seen
    assert (searched["method"], searched["headers"]["x-moody-host"], searched["headers"]["x-moody-relay-token"]) == ("GET", "treg.to", TOKEN)
    assert (spoken["method"], spoken["headers"]["x-moody-host"], spoken["body"]) == ("POST", "api.elevenlabs.io", b'{"text": "hi"}')
    # The program's own headers go on as they came: the relay is what drops a credential one carries
    assert spoken["headers"]["xi-api-key"] == "placeholder" and spoken["headers"]["content-type"] == "application/json"


def test_another_host_is_tunneled_blind_and_a_plain_http_request_goes_as_it_is(machine: Machine, tmp_path: Path) -> None:
    key, certificate = tmp_path / "far.key", tmp_path / "far.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", str(key),
                    "-out", str(certificate), "-days", "1", "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                   check=True, capture_output=True)
    far = ThreadingHTTPServer(("127.0.0.1", 0), FarSite)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certificate, key)
    far.socket = context.wrap_socket(far.socket, server_side=True)
    port = serve_in_thread(far)
    plain = ThreadingHTTPServer(("127.0.0.1", 0), FarSite)
    plain_port = serve_in_thread(plain)
    try:
        # Trusting the far site's own certificate and not the machine's CA: only an untouched tunnel answers
        tunneled = subprocess.run(["curl", "-sS", "--cacert", str(certificate), f"https://127.0.0.1:{port}/secret"],
                                  capture_output=True, env=machine.environment(), timeout=30)
        assert tunneled.returncode == 0, tunneled.stderr
        assert tunneled.stdout == b"PLAINTEXT-ONLY-THE-FAR-END-SEES"
        forwarded = machine.curl(f"http://127.0.0.1:{plain_port}/hello")
        assert forwarded.returncode == 0 and forwarded.stdout == b"PLAINTEXT-ONLY-THE-FAR-END-SEES"
        # A client of its own making: a CONNECT with no Host header, its TLS hello sent in the same write
        raw = socket.create_connection(("127.0.0.1", machine.port), timeout=30)
        hello = ssl.create_default_context(cafile=str(certificate)).wrap_bio(ssl.MemoryBIO(), outgoing := ssl.MemoryBIO(), server_hostname="127.0.0.1")
        with pytest.raises(ssl.SSLWantReadError):
            hello.do_handshake()
        raw.sendall(f"CONNECT 127.0.0.1:{port} HTTP/1.1\r\n\r\n".encode() + outgoing.read())
        granted = raw.recv(39)
        raw.close()
        assert granted == b"HTTP/1.1 200 Connection established\r\n\r\n"
    finally:
        far.shutdown()
        plain.shutdown()
    assert StandIn.seen == []
    logged = logged_once(machine, f"tunnel 127.0.0.1:{port}:")
    assert "PLAINTEXT" not in logged and "/secret" not in logged


def tunneled(machine: Machine) -> tuple[socket.socket, socket.socket]:
    """The two ends of a tunnel through the proxy: a program's connection, and the one its site was reached on."""
    with socket.create_server(("127.0.0.1", 0)) as listening:
        listening.settimeout(10)
        program = socket.create_connection(("127.0.0.1", machine.port), timeout=10)
        program.sendall(f"CONNECT 127.0.0.1:{listening.getsockname()[1]} HTTP/1.1\r\n\r\n".encode())
        assert program.recv(39) == b"HTTP/1.1 200 Connection established\r\n\r\n"
        site, _ = listening.accept()
    site.settimeout(10)
    return program, site


@pytest.mark.parametrize("cut", ["program", "site"])
def test_a_tunnel_with_one_end_cut_off_closes_the_other_at_once(machine: Machine, cut: str) -> None:
    program, site = tunneled(machine)
    gone, left = (program, site) if cut == "program" else (site, program)
    # Closing without lingering resets the connection, as a program that closes on bytes it has not read does
    gone.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    gone.close()
    with left:
        assert left.recv(1) == b"", "the other end hears of it well before the tunnel's idle limit"


def test_a_program_that_has_sent_its_whole_request_still_gets_the_answer(machine: Machine) -> None:
    program, site = tunneled(machine)
    with program, site, site.makefile("rb") as asked, program.makefile("rb") as answered:
        program.sendall(b"the whole request")
        program.shutdown(socket.SHUT_WR)
        assert asked.read() == b"the whole request", "its end is passed on"
        site.sendall(b"the whole answer")
        site.shutdown(socket.SHUT_WR)
        assert answered.read() == b"the whole answer"


class FarSite(BaseHTTPRequestHandler):
    """A site that is not a connected host."""

    def log_message(self, *_: object) -> None:
        pass

    def do_GET(self) -> None:
        answer = b"PLAINTEXT-ONLY-THE-FAR-END-SEES"
        self.send_response(200)
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)


def answer_of(conn: h11.Connection, tls: ssl.SSLSocket) -> tuple[int, bytes]:
    """One whole answer read off a client connection."""
    status, body = 0, b""
    while True:
        event = conn.next_event()
        if event is h11.NEED_DATA:
            conn.receive_data(tls.recv(65536))
        elif isinstance(event, h11.Response):
            status = event.status_code
        elif isinstance(event, h11.Data):
            body += event.data
        elif isinstance(event, h11.EndOfMessage):
            return status, body


def test_a_chunked_upload_and_a_second_request_share_one_kept_alive_connection(machine: Machine) -> None:
    raw = socket.create_connection(("127.0.0.1", machine.port), timeout=30)
    raw.sendall(b"CONNECT treg.to:443 HTTP/1.1\r\nHost: treg.to:443\r\n\r\n")
    assert raw.recv(4096).startswith(b"HTTP/1.1 200")
    context = ssl.create_default_context(cafile=str(machine.bundle))
    context.set_alpn_protocols(["h2", "http/1.1"])
    with context.wrap_socket(raw, server_hostname="treg.to") as tls:
        assert tls.selected_alpn_protocol() == "http/1.1"
        conn = h11.Connection(h11.CLIENT)
        upload = [(b"host", b"treg.to"), (b"transfer-encoding", b"chunked"), (b"content-type", b"application/octet-stream")]
        tls.sendall(conn.send(h11.Request(method="POST", target="/call/fishaudio.voices.create", headers=upload)))
        for part in (b"first part, ", b"second part"):
            tls.sendall(conn.send(h11.Data(data=part)))
        tls.sendall(conn.send(h11.EndOfMessage()))
        assert answer_of(conn, tls) == (200, b'{"path": "/v1/relay/treg/call/fishaudio.voices.create", "size": 23}')
        conn.start_next_cycle()
        tls.sendall(conn.send(h11.Request(method="GET", target="/calls/abc123/result", headers=[(b"host", b"treg.to")])) + conn.send(h11.EndOfMessage()))
        assert answer_of(conn, tls)[0] == 200
    uploaded, asked = StandIn.seen
    assert uploaded["body"] == b"first part, second part" and uploaded["headers"]["transfer-encoding"] == "chunked"
    assert asked["path"] == "/v1/relay/treg/calls/abc123/result"


def test_a_relay_that_cannot_be_reached_is_a_502_saying_so_and_nothing_goes_elsewhere(tmp_path: Path) -> None:
    unreachable, process = start_machine(tmp_path, f"http://127.0.0.1:{closed_port()}/v1/relay")
    try:
        refused = unreachable.curl("https://treg.to/catalog/search?q=voice", "-w", "\n%{http_code}")
    finally:
        process.terminate()
        process.wait(10)
    body, _, status = refused.stdout.rpartition(b"\n")
    assert status == b"502"
    assert json.loads(body)["error"] == "moody_relay_unreachable"


def test_the_log_names_requests_but_never_a_header_value_a_query_or_a_body(machine: Machine) -> None:
    called = machine.curl("https://api.elevenlabs.io/v1/voices?key=QUERY-SECRET", "-H", "Authorization: Bearer HEADER-SECRET",
                          "-H", "xi-api-key: KEY-SECRET", "--data-binary", "BODY-SECRET")
    assert called.returncode == 0, called.stderr
    logged = logged_once(machine, "elevenlabs POST api.elevenlabs.io/v1/voices: 200")
    for secret in ("QUERY-SECRET", "HEADER-SECRET", "KEY-SECRET", "BODY-SECRET", TOKEN):
        assert secret not in logged


def test_the_certificate_step_writes_the_bundle_even_without_openssl_and_keeps_no_signing_key(tmp_path: Path) -> None:
    environment = {**os.environ, "MOODY_RELAY_URL": "http://127.0.0.1:1/v1/relay", "MOODY_CONNECTOR_HOSTS": json.dumps(HOSTS)}
    made = tmp_path / "made"
    subprocess.run([sys.executable, str(PROXY), "ca", str(made)], check=True, env=environment, capture_output=True)
    assert sorted(path.name for path in made.iterdir()) == ["bundle.pem", "ca.pem", "hosts.json", "leaf.key", "leaf.pem"]
    assert (made / "ca.pem").read_text() in (made / "bundle.pem").read_text()
    names = subprocess.run(["openssl", "x509", "-in", str(made / "leaf.pem"), "-noout", "-ext", "subjectAltName"], capture_output=True, text=True).stdout
    assert "DNS:api.elevenlabs.io" in names and "DNS:treg.to" in names
    bare = tmp_path / "bare"
    subprocess.run([sys.executable, str(PROXY), "ca", str(bare)], check=True, env={**environment, "PATH": str(tmp_path / "nothing")}, capture_output=True)
    assert sorted(path.name for path in bare.iterdir()) == ["bundle.pem"]
    assert "BEGIN CERTIFICATE" in (bare / "bundle.pem").read_text()
