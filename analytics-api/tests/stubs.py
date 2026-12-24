"""Small stub MySQL servers for the failure tests (reliability-design.md, NFR6.6).

Each stub listens on ``127.0.0.1`` at a free port, serves one client in a daemon thread
and records ``reached``, the furthest step it got to, so a test can prove the failure
happened at the step it meant to exercise:

- ``SilentServer``: accepts the connection and sends nothing (``accepted``);
- ``StallingServer``: sends a MySQL 4.1 handshake offering ``mysql_native_password``,
  answers OK to the login and to every ``COM_QUERY`` that is not a ``SELECT`` (the
  character set, ``init_command`` and autocommit statements). On the first ``SELECT`` it
  records ``select_received`` and then sends nothing;
- ``DroppingServer``: the same, but it closes the socket on the first ``SELECT``.

Only the standard library is used. Use a stub as a context manager.
"""

from __future__ import annotations

import socket
import struct
import threading

_PROTOCOL_41 = 0x00000200
_CAPABILITIES = (
    0x00000001  # LONG_PASSWORD
    | 0x00000008  # CONNECT_WITH_DB
    | _PROTOCOL_41
    | 0x00002000  # TRANSACTIONS
    | 0x00008000  # SECURE_CONNECTION
    | 0x00080000  # PLUGIN_AUTH
)
_UTF8MB4_GENERAL_CI = 45
_STATUS_AUTOCOMMIT = 0x0002
_COM_QUIT = 0x01
_COM_QUERY = 0x03


def _packet(sequence: int, payload: bytes) -> bytes:
    return struct.pack("<I", len(payload))[:3] + bytes([sequence & 0xFF]) + payload


def _handshake() -> bytes:
    salt = b"stubsalt" + b"stubsalt1234"  # 8 + 12 bytes
    return (
        b"\x0a"
        + b"8.0.99-stub\x00"
        + struct.pack("<I", 1)
        + salt[:8]
        + b"\x00"
        + struct.pack("<H", _CAPABILITIES & 0xFFFF)
        + bytes([_UTF8MB4_GENERAL_CI])
        + struct.pack("<H", _STATUS_AUTOCOMMIT)
        + struct.pack("<H", _CAPABILITIES >> 16)
        + bytes([21])
        + b"\x00" * 10
        + salt[8:]
        + b"\x00"
        + b"mysql_native_password\x00"
    )


_OK = b"\x00\x00\x00" + struct.pack("<HH", _STATUS_AUTOCOMMIT, 0)


class _StubServer:
    """Listen on 127.0.0.1, serve one client in a daemon thread, record ``reached``."""

    def __init__(self) -> None:
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(1)
        self._listener.settimeout(0.2)
        self.port = int(self._listener.getsockname()[1])
        self.reached = "listening"
        self.bytes_sent = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def __enter__(self) -> _StubServer:
        self._thread.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._stop.set()
        self._thread.join(timeout=5)
        self._listener.close()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                client, _ = self._listener.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            self.reached = "accepted"
            client.settimeout(15)
            try:
                self.handle(client)
            except OSError:
                pass
            finally:
                client.close()
            return

    def _send(self, client: socket.socket, data: bytes) -> None:
        client.sendall(data)
        self.bytes_sent += len(data)

    def _read_packet(self, client: socket.socket) -> tuple[int, bytes] | None:
        header = self._read_exact(client, 4)
        if header is None:
            return None
        length = int.from_bytes(header[:3], "little")
        payload = self._read_exact(client, length)
        return (header[3], payload) if payload is not None else None

    @staticmethod
    def _read_exact(client: socket.socket, count: int) -> bytes | None:
        data = b""
        while len(data) < count:
            chunk = client.recv(count - len(data))
            if not chunk:
                return None
            data += chunk
        return data

    def wait_for_stop(self) -> None:
        self._stop.wait(30)

    def handle(self, client: socket.socket) -> None:
        raise NotImplementedError


class SilentServer(_StubServer):
    """Accept the connection and never send anything."""

    def handle(self, client: socket.socket) -> None:
        self.wait_for_stop()


class StallingServer(_StubServer):
    """Greet, accept the login and session statements, then stall on the first SELECT."""

    def handle(self, client: socket.socket) -> None:
        self._send(client, _packet(0, _handshake()))
        self.reached = "greeting_sent"
        login = self._read_packet(client)
        if login is None:
            return
        self._send(client, _packet(login[0] + 1, _OK))
        self.reached = "logged_in"
        while True:
            packet = self._read_packet(client)
            if packet is None:
                return
            sequence, payload = packet
            command = payload[:1]
            if command == bytes([_COM_QUIT]):
                return
            text = payload[1:].decode("utf-8", "replace").lstrip().upper()
            if command == bytes([_COM_QUERY]) and text.startswith("SELECT"):
                self.reached = "select_received"
                self.on_select(client)
                return
            self._send(client, _packet(sequence + 1, _OK))

    def on_select(self, client: socket.socket) -> None:
        self.wait_for_stop()


class DroppingServer(StallingServer):
    """Like StallingServer, but close the socket on the first SELECT."""

    def on_select(self, client: socket.socket) -> None:
        client.shutdown(socket.SHUT_RDWR)
        client.close()
