"""The channel a waiting run reads the harness's answer from, and the one call that writes an answer into it.

Where the system has named pipes (macOS, Linux) the channel is a pipe: the run opens it and blocks in `select` until a
line arrives or its deadline passes. Where it has none (Windows) the run listens on a free port of this machine and
writes the port number into the file the pipe would have been; the sender reads the number and connects. Both are a
readiness signal, never a poll. The answer is one line of text, so a reader knows where it ends.
"""

from __future__ import annotations

import errno
import json
import os
import select
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from models.harness_errors import HarnessAnswerMissing, HarnessNotWaiting

PIPE_FILE = "answer.pipe"                                     # the named pipe beside the request file; the port file with no pipes
NOTICE_PIPE_FILE = "next.pipe"                                # where the run says which request waits next, or that it ended
READ_CHUNK_BYTES = 65536                                      # one read; an answer of a few kilobytes takes one or two
LOCAL_ADDRESS = "127.0.0.1"                                   # the channel without pipes never leaves this machine
CONNECT_TIMEOUT_S = 5.0                                       # a connection to this machine's own listening port is taken at once

__all__ = ["PIPE_FILE", "NOTICE_PIPE_FILE", "build_pipe_path", "wait_for_answer", "send_answer", "send_notice",
           "NoticeHandles", "open_notice_handles", "wait_for_notice", "find_answer_mismatch"]


def find_answer_mismatch(request_text: str,
                         answer: dict) -> str | None:
    """Say which fields the waiting worker's answer schema requires that `answer` lacks, or None when it has them all
    (or the request holds no schema). The schema is the request's last line that is a JSON object with `properties`.
    A casting answer sent to a waiting repair step was taken as the repair, and cost the scene a try."""

    for line in reversed(request_text.strip().splitlines()):
        if not line.startswith("{"):
            continue
        try:
            schema = json.loads(line)
        except ValueError:
            continue
        if isinstance(schema, dict) and "properties" in schema:
            missing = [field for field in schema.get("required", []) if field not in answer]
            if missing:
                worker = request_text.split("\n", 1)[0].removeprefix("Worker: ").strip()
                return (f"the waiting worker ({worker}) needs {', '.join(missing)}, which the answer lacks; the answer "
                        f"holds {', '.join(answer) or 'nothing'}")
            return None

    return None


def build_pipe_path(request_dir: Path) -> Path:
    return request_dir / PIPE_FILE


def _has_named_pipes() -> bool:
    """Does this system have named pipes? Windows has none, so its channel is a port of this machine."""

    return hasattr(os, "mkfifo")


def _open_listener_on_free_port(port_path: Path) -> socket.socket:
    """Give me a socket listening on a free port of this machine, with the port number written into `port_path` for
    whoever sends to it."""

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind((LOCAL_ADDRESS, 0))
    listener.listen(1)
    port_path.parent.mkdir(parents=True, exist_ok=True)
    partial = port_path.with_name(port_path.name + ".partial")  # written whole, so a sender never reads half a number
    partial.write_text(str(listener.getsockname()[1]), encoding="utf-8")
    partial.replace(port_path)

    return listener


def _close_listener(listener: socket.socket,
                    port_path: Path) -> None:
    """Stop listening and remove the port number, so a sender finds nobody waiting."""

    listener.close()
    port_path.unlink(missing_ok=True)


def _accept_line(listener: socket.socket,
                 deadline_s: float) -> bytes | None:
    """Give me the one line a sender writes to the listening port, or None when none comes before the deadline."""

    is_ready, _unused_write, _unused_error = select.select([listener], [], [], deadline_s)
    if not is_ready:
        return None
    connection, _unused_address = listener.accept()
    received = b""
    with connection:
        while not received.endswith(b"\n"):
            is_ready, _unused_write, _unused_error = select.select([connection], [], [], deadline_s)
            if not is_ready:
                return None
            chunk = connection.recv(READ_CHUNK_BYTES)
            if not chunk:                                      # the sender closed without ending its line
                break
            received += chunk

    return received or None


def _send_line_to_port(port_path: Path,
                       line: bytes) -> bool:
    """Write `line` to the run listening on the port named in `port_path`; False when nobody listens there."""

    try:
        port = int(port_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False
    try:
        connection = socket.create_connection(address=(LOCAL_ADDRESS, port), timeout=CONNECT_TIMEOUT_S)
    except ConnectionRefusedError:                             # the port file of a run that has ended
        return False
    with connection:
        connection.sendall(line)

    return True


def _open_writer(pipe_path: Path) -> int | None:
    """A writing end of the pipe, or None when the pipe is missing or nobody reads it."""

    try:
        return os.open(pipe_path, os.O_WRONLY | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as refused:
        if refused.errno != errno.ENXIO:                      # ENXIO: the pipe exists and nobody reads it
            raise
        return None


def send_notice(request_dir: Path,
                notice: str) -> None:
    """Tell an `answer --wait` that listens which request waits now, or that the run ended. Nobody listening is fine:
    the console says the same."""

    notice_line = (notice.replace("\n", " ") + "\n").encode("utf-8")
    if not _has_named_pipes():
        _send_line_to_port(request_dir / NOTICE_PIPE_FILE, notice_line)
        return
    writer = _open_writer(request_dir / NOTICE_PIPE_FILE)
    if writer is None:
        return
    try:
        os.write(writer, notice_line)
    finally:
        os.close(writer)


@dataclass
class NoticeHandles:
    """What `answer --wait` listens with. With named pipes: the reading end, and a writing end of our own that keeps
    it from reading as closed between the run's writes. Without: the listening port and the file holding its number."""

    reader: int | None = None
    keeper: int | None = None
    listener: socket.socket | None = None
    port_path: Path | None = None


def open_notice_handles(request_dir: Path) -> NoticeHandles:
    """Start listening for the run's next notice. Called BEFORE the answer is sent, so the notice finds a listener."""

    pipe_path = request_dir / NOTICE_PIPE_FILE
    request_dir.mkdir(parents=True, exist_ok=True)
    if not _has_named_pipes():
        return NoticeHandles(listener=_open_listener_on_free_port(pipe_path), port_path=pipe_path)
    if not pipe_path.exists():
        os.mkfifo(pipe_path)
    reader = os.open(pipe_path, os.O_RDONLY | os.O_NONBLOCK)

    return NoticeHandles(reader=reader, keeper=os.open(pipe_path, os.O_WRONLY | os.O_NONBLOCK))


def wait_for_notice(handles: NoticeHandles,
                    deadline_s: float) -> str | None:
    """Give me the next notice line, or None when none comes before the deadline. Closes the handles either way."""

    if handles.listener is not None:
        try:
            received = _accept_line(listener=handles.listener, deadline_s=deadline_s)
        finally:
            _close_listener(listener=handles.listener, port_path=handles.port_path)

        return received.decode("utf-8").splitlines()[0] if received else None
    received = b""
    try:
        while not received.endswith(b"\n"):
            is_ready, _unused_write, _unused_error = select.select([handles.reader], [], [], deadline_s)
            if not is_ready:
                return None
            received += os.read(handles.reader, READ_CHUNK_BYTES)
    finally:
        os.close(handles.keeper)
        os.close(handles.reader)

    return received.decode("utf-8").splitlines()[0]


def _wait_on_pipe(channel_path: Path,
                  deadline_s: float,
                  on_waiting: Callable[[], None]) -> bytes | None:
    """Give me the line written into the pipe, or None when none comes before the deadline."""

    if not channel_path.exists():
        os.mkfifo(channel_path)
    reader = os.open(channel_path, os.O_RDONLY | os.O_NONBLOCK)
    # a writer of our own keeps the pipe from reading as closed between the agent's writes
    keeper = os.open(channel_path, os.O_WRONLY | os.O_NONBLOCK)
    received = b""
    try:
        on_waiting()
        while not received.endswith(b"\n"):
            is_ready, _unused_write, _unused_error = select.select([reader], [], [], deadline_s)
            if not is_ready:
                return None
            received += os.read(reader, READ_CHUNK_BYTES)
    finally:
        os.close(keeper)
        os.close(reader)

    return received


def _wait_on_port(channel_path: Path,
                  deadline_s: float,
                  on_waiting: Callable[[], None]) -> bytes | None:
    """Give me the line sent to this machine's port, or None when none comes before the deadline."""

    listener = _open_listener_on_free_port(channel_path)
    try:
        on_waiting()

        return _accept_line(listener=listener, deadline_s=deadline_s)
    finally:
        _close_listener(listener=listener, port_path=channel_path)


def wait_for_answer(pipe_path: Path,
                    deadline_s: float,
                    request_path: Path,
                    on_waiting: Callable[[], None]) -> str:
    """Give me the one-line answer written into the channel, or raise `HarnessAnswerMissing` when none comes in time.
    `on_waiting` runs once the channel is open, so whoever it tells to answer finds a reader."""

    wait = _wait_on_pipe if _has_named_pipes() else _wait_on_port
    received = wait(channel_path=pipe_path, deadline_s=deadline_s, on_waiting=on_waiting)
    if received is None:
        raise HarnessAnswerMissing(f"no answer to {request_path} within {deadline_s:.0f} s; answer it with "
                                   "`mvs answer --file <answer.json>`")

    return received.decode("utf-8").rstrip("\n")


def send_answer(pipe_path: Path,
                answer_text: str) -> None:
    """Write one answer, as one line, to the run waiting on the channel; raise `HarnessNotWaiting` when none waits."""

    # JSON keeps no raw line break inside a string, so a printed-over-lines answer joins into one line unchanged
    answer_line = (" ".join(answer_text.splitlines()) + "\n").encode("utf-8")
    if not _has_named_pipes():
        if not _send_line_to_port(pipe_path, answer_line):
            raise HarnessNotWaiting(f"no run waits for an answer on {pipe_path}")
        return
    writer = _open_writer(pipe_path)
    if writer is None:
        raise HarnessNotWaiting(f"no run waits for an answer on {pipe_path}")
    os.set_blocking(writer, True)                             # a long answer fills the pipe; the reader drains it
    try:
        os.write(writer, answer_line)
    finally:
        os.close(writer)
