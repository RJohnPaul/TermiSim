"""Terminal keyboard input: raw-mode reading and escape-sequence decoding.

The renderer only ever *writes* to the terminal; this module is the other half
of interactivity. :func:`parse_keys` is a pure decoder from the bytes a
terminal emits to named keys (``"a"``, ``"up"``, ``"ctrl+c"``, ...), so all the
fiddly escape-sequence handling is headless-testable. :class:`RawTerminal`
owns the impure part: it flips the controlling TTY into cbreak mode for
unbuffered, non-blocking reads and restores the original state on exit.

Escape sequences are assumed to arrive whole within a single read (true of
real terminals, which emit them atomically); a lone trailing ``ESC`` byte is
reported as the ``"esc"`` key.
"""

from __future__ import annotations

import os
import sys
from typing import IO, Any

# Final bytes of CSI sequences that map directly to keys.
_CSI_FINAL_KEYS = {
    "A": "up",
    "B": "down",
    "C": "right",
    "D": "left",
    "F": "end",
    "H": "home",
    "Z": "shift+tab",
}

# ``CSI <n> ~`` keys, by their numeric parameter.
_CSI_TILDE_KEYS = {
    1: "home",
    2: "insert",
    3: "delete",
    4: "end",
    5: "pageup",
    6: "pagedown",
    7: "home",
    8: "end",
}

# xterm-style modifier parameter (second CSI param) to key-name prefix.
_MODIFIER_PREFIXES = {2: "shift+", 3: "alt+", 5: "ctrl+"}


def _utf8_length(lead: int) -> int:
    """Sequence length implied by a UTF-8 lead byte (0 if it is invalid)."""
    if lead < 0x80:
        return 1
    if 0xC2 <= lead <= 0xDF:
        return 2
    if 0xE0 <= lead <= 0xEF:
        return 3
    if 0xF0 <= lead <= 0xF4:
        return 4
    return 0


def _parse_csi(data: bytes, start: int) -> tuple[str | None, int]:
    """Decode one CSI sequence beginning at ``data[start] == '['``.

    Returns ``(key or None, index after the sequence)``; unknown sequences
    decode to ``None`` so callers can skip them silently.
    """
    index = start + 1
    params = bytearray()
    while index < len(data) and data[index] in b"0123456789;":
        params.append(data[index])
        index += 1
    if index >= len(data):
        return None, len(data)
    final = chr(data[index])
    index += 1

    fields = [int(part) for part in params.split(b";") if part]
    modifier = _MODIFIER_PREFIXES.get(fields[1], "") if len(fields) >= 2 else ""

    if final == "~" and fields and fields[0] in _CSI_TILDE_KEYS:
        return modifier + _CSI_TILDE_KEYS[fields[0]], index
    if final in _CSI_FINAL_KEYS and final != "Z":
        return modifier + _CSI_FINAL_KEYS[final], index
    if final == "Z":
        return _CSI_FINAL_KEYS[final], index
    return None, index


def parse_keys(data: bytes) -> list[str]:
    """Decode raw terminal bytes into a list of named keys.

    Printable characters decode to themselves (UTF-8 aware); control bytes and
    escape sequences decode to lowercase names such as ``"enter"``, ``"up"``,
    ``"shift+tab"``, or ``"ctrl+c"``. Unrecognized sequences are dropped.
    """
    keys: list[str] = []
    index = 0
    length = len(data)
    while index < length:
        byte = data[index]
        if byte == 0x1B:
            if index + 1 < length and data[index + 1 : index + 2] == b"[":
                key, index = _parse_csi(data, index + 1)
                if key is not None:
                    keys.append(key)
                continue
            if index + 2 < length and data[index + 1 : index + 2] == b"O":
                final = chr(data[index + 2])
                if final in _CSI_FINAL_KEYS:
                    keys.append(_CSI_FINAL_KEYS[final])
                index += 3
                continue
            keys.append("esc")
            index += 1
            continue
        if byte in (0x0D, 0x0A):
            keys.append("enter")
        elif byte == 0x09:
            keys.append("tab")
        elif byte in (0x7F, 0x08):
            keys.append("backspace")
        elif byte == 0x20:
            keys.append("space")
        elif 0x01 <= byte <= 0x1A:
            keys.append(f"ctrl+{chr(byte + 0x60)}")
        elif byte >= 0x80:
            size = _utf8_length(byte)
            if size:
                try:
                    keys.append(data[index : index + size].decode("utf-8"))
                except UnicodeDecodeError:
                    size = 1
            else:
                size = 1
            index += size
            continue
        elif byte >= 0x21:
            keys.append(chr(byte))
        index += 1
    return keys


class RawTerminal:
    """Puts a TTY into cbreak mode for non-blocking, unbuffered key reads.

    Use as a context manager; the original terminal attributes are always
    restored on exit. ``termios`` is imported lazily so merely importing this
    module never fails on platforms without it.
    """

    __slots__ = ("_fd", "_saved", "_stream")

    def __init__(self, stream: IO[str] | None = None) -> None:
        self._stream: IO[str] = stream if stream is not None else sys.stdin
        self._fd: int | None = None
        self._saved: list[Any] | None = None

    def __enter__(self) -> RawTerminal:
        import termios
        import tty

        fd = self._stream.fileno()
        self._saved = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        self._fd = fd
        return self

    def __exit__(self, *exc: object) -> None:
        import termios

        if self._fd is not None and self._saved is not None:
            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
        self._fd = None
        self._saved = None

    def read_keys(self, timeout: float = 0.0) -> list[str]:
        """Return the keys pressed since the last call (waiting ``timeout`` s).

        Returns an empty list if nothing arrives before the timeout, so a
        render loop can poll it once per frame without blocking.
        """
        import select

        if self._fd is None:
            return []
        ready, _, _ = select.select([self._fd], [], [], timeout)
        if not ready:
            return []
        return parse_keys(os.read(self._fd, 1024))


__all__ = ["RawTerminal", "parse_keys"]
