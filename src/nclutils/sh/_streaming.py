"""Pipe reader used by run_command to capture, mirror, and report output as it arrives."""

from __future__ import annotations

import re
from typing import IO, TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from io import BufferedReader

_READ_SIZE = 65536
_NEWLINE = re.compile(rb"\n")
_ANY_LINE_ENDING = re.compile(rb"\r\n|\r|\n")


class _LineSplitter:
    r"""Split chunks of bytes into lines, each returned as soon as its ending arrives.

    Splitting happens before decoding, which keeps a multi-byte character that spans two
    chunks intact.

    Args:
        cr_ends_line: Treat `\r` and `\r\n` as line endings too, so a progress bar that only
            ever writes `\r` still produces lines.
    """

    def __init__(self, *, cr_ends_line: bool) -> None:
        self._cr_ends_line = cr_ends_line
        self._ending = _ANY_LINE_ENDING if cr_ends_line else _NEWLINE
        self._unfinished: list[bytes] = []
        self._ended_with_cr = False

    def feed(self, chunk: bytes) -> list[bytes]:
        """Return the lines that `chunk` completes, without their endings."""
        # The line was returned at its `\r`, so a `\n` that opens the next chunk ends nothing
        body = chunk.removeprefix(b"\n") if self._ended_with_cr else chunk
        self._ended_with_cr = self._cr_ends_line and chunk.endswith(b"\r")
        first, *rest = self._ending.split(body)
        self._unfinished.append(first)
        if not rest:
            return []
        *complete, unfinished = [b"".join(self._unfinished), *rest]
        self._unfinished = [unfinished]
        return complete

    def finish(self) -> bytes:
        """Return the text left without a line ending, or empty bytes."""
        return b"".join(self._unfinished)


def _iter_and_report(pipe: IO[bytes], report: Callable[[bytes], None]) -> Iterator[bytes]:
    r"""Yield the lines that iterating `pipe` would, and report lines that end in `\r` at once.

    Iterating the pipe directly would hold a `\r` line back until the next `\n`.
    """
    captured = _LineSplitter(cr_ends_line=False)
    reported = _LineSplitter(cr_ends_line=True)
    while chunk := cast("BufferedReader", pipe).read1(_READ_SIZE):
        for raw in captured.feed(chunk):
            yield raw + b"\n"
        for raw in reported.feed(chunk):
            report(raw)
    if remainder := captured.finish():
        yield remainder
    if remainder := reported.finish():
        report(remainder)


def _decode_kept(raw: bytes, exclude_pattern: re.Pattern[str] | None) -> str | None:
    """Decode a line, or return None when `exclude_pattern` drops it."""
    line = raw.decode("utf-8")
    if exclude_pattern is not None and exclude_pattern.search(line):
        return None
    return line


def pump_pipe(
    pipe: IO[bytes],
    buffer: list[str],
    sink: IO[str] | None,
    exclude_pattern: re.Pattern[str] | None,
    on_line: Callable[[str], None] | None = None,
) -> None:
    r"""Read ``pipe`` line-by-line, decode, filter, and forward each line.

    Designed to run in a worker thread; the caller owns ``buffer`` and must
    not read it until the worker has joined.

    A line that is not valid UTF-8 is skipped, and the pipe is still read to its end:
    closing it early would kill a command that has more to write.

    The sink is flushed after every line so block-buffered redirection
    (e.g., ``> file.log``) still produces real-time output.

    Args:
        pipe: A binary-mode readable pipe (stdout or stderr from a subprocess).
        buffer: Accumulator list; each decoded line is appended in order.
        sink: Optional text-mode stream to mirror output to (e.g. sys.stdout).
            Pass ``None`` to suppress forwarding.
        exclude_pattern: Pre-compiled regex; lines that match are dropped from
            ``buffer``, ``sink``, and ``on_line``.  Pass ``None`` to keep every line.
        on_line: Optional callback that receives each line without its ending. ``\r``
            also ends a line here, unlike for ``buffer`` and ``sink``.

    Raises:
        UnicodeDecodeError: A line was not valid UTF-8. Raised for the first such line,
            after the pipe closes.
    """
    decode_error: UnicodeDecodeError | None = None

    def decode(raw: bytes) -> str | None:
        nonlocal decode_error
        try:
            return _decode_kept(raw, exclude_pattern)
        except UnicodeDecodeError as e:
            decode_error = decode_error or e
            return None

    def report(raw: bytes) -> None:
        line = decode(raw)
        if on_line is not None and line is not None:
            on_line(line)

    try:
        for raw in pipe if on_line is None else _iter_and_report(pipe, report):
            line = decode(raw)
            if line is None:
                continue
            buffer.append(line)
            if sink is not None:
                sink.write(line)
                sink.flush()
    finally:
        pipe.close()
    if decode_error is not None:
        raise decode_error
