"""Reads a file that lies on another machine, over SSH, as if it lay here, with nothing saved on this machine's disk.

`<ssh host>:<path>` names such a file (`pc:D:/videos/film.mp4`). The other machine needs `scripts/read_file_part.py`, a
Python and, for a video's size, ffprobe; these settings say where:
MVS_REMOTE_READER (the script's path there), MVS_REMOTE_PYTHON ("python") and MVS_REMOTE_FFPROBE ("ffprobe").

Used by `scripts/youtube_upload.py` and by the private copy tool of the upload protocol."""

import io
import os
import re
import subprocess
import time
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

# a host has two letters or more, so a Windows drive ("D:/film.mp4") is no host; a path holds nothing a shell would read
REMOTE_PATTERN = re.compile(r"(?P<host>[A-Za-z0-9_][A-Za-z0-9_.@-]+):(?P<path>[A-Za-z0-9_.:/~-]+)")
SSH_COMMAND = ["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=10",
               "-o", "ServerAliveCountMax=6"]
CONNECT_TRIES = 6                                             # connections in a row that bring no byte before the read fails
WAIT_SECONDS = 10                                             # between two such connections; a test sets it to 0


def build_host_command(host: str,
                       command: list[str]) -> list[str]:
    """Give me the command that runs `command` on the other machine."""

    return [*SSH_COMMAND, host, *command]


run_on_host = build_host_command                              # a test puts a stand-in here


class RemoteReader(io.RawIOBase):
    """The opened file: one connection sends its bytes in order, and a jump or a lost connection starts a new one."""

    def __init__(self, remote_file: "RemoteFile") -> None:
        super().__init__()
        self.remote_file = remote_file
        self.size = remote_file.stat().st_size
        self.position = 0
        self.process: subprocess.Popen | None = None

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def _disconnect(self) -> None:
        """End the connection, if there is one."""

        if self.process:
            self.process.stdout.close()
            self.process.terminate()
            self.process.wait()
            self.process = None

    def seek(self,
             offset: int,
             whence: int = io.SEEK_SET) -> int:
        """Go to a byte; the connection stays when it is the next byte anyway."""

        start = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        if start + offset != self.position:
            self._disconnect()
            self.position = start + offset

        return self.position

    def tell(self) -> int:
        return self.position

    def readinto(self, buffer: memoryview) -> int:
        """Fill `buffer` with the next bytes; a connection that ends too early is made again at the same byte."""

        if self.position >= self.size or not len(buffer):
            return 0
        for try_number in range(CONNECT_TRIES):
            if try_number:
                time.sleep(WAIT_SECONDS)
            if not self.process:
                command = self.remote_file.build_reader_command(wanted=str(self.position))
                self.process = subprocess.Popen(command, stdout=subprocess.PIPE, bufsize=0)
            count = self.process.stdout.readinto(buffer)
            if count:
                self.position += count
                return count
            self._disconnect()

        # youtube_upload.py waits and goes on after a ConnectionError, and ends the upload at any other error
        raise ConnectionError(f"{self.remote_file} stopped at byte {self.position} of {self.size}")

    def close(self) -> None:
        self._disconnect()
        super().close()


class RemoteFile:
    """A file on another machine, with the parts of `Path` an upload uses."""

    def __init__(self,
                 host: str,
                 file_path: str) -> None:

        self.host = host
        self.file_path = PurePosixPath(file_path)
        self.name = self.file_path.name
        self.stem = self.file_path.stem
        self.parent = self.file_path.parent

    def __str__(self) -> str:
        return f"{self.host}:{self.file_path}"

    def build_reader_command(self, wanted: str) -> list[str]:
        """Give me the command that sends the file's bytes from `wanted` on, or its size."""

        python = os.environ.get("MVS_REMOTE_PYTHON", "python")
        reader = os.environ.get("MVS_REMOTE_READER", "read_file_part.py")

        return run_on_host(host=self.host, command=[python, reader, str(self.file_path), wanted])

    def build_ffprobe_command(self, arguments: list[str]) -> list[str]:
        """Give me the command that asks the other machine's ffprobe about the file."""

        ffprobe = os.environ.get("MVS_REMOTE_FFPROBE", "ffprobe")

        return run_on_host(host=self.host, command=[ffprobe, *arguments, str(self.file_path)])

    def stat(self) -> SimpleNamespace:
        """Give me the file's size as `st_size`; a file that is not there or a machine that is off is an OSError."""

        answer = subprocess.run(self.build_reader_command(wanted="size"), capture_output=True, text=True, check=False)
        if answer.returncode != 0 or not answer.stdout.strip().isdigit():
            last_line = (answer.stderr.strip().splitlines() or ["no answer"])[-1]
            raise FileNotFoundError(f"{self}: {last_line}")

        return SimpleNamespace(st_size=int(answer.stdout))

    def is_file(self) -> bool:
        """Say whether the other machine has the file."""

        try:
            return self.stat().st_size >= 0
        except FileNotFoundError:                             # not there, or the machine is off: no file to read either way
            return False

    def open(self, mode: str = "rb") -> io.BufferedReader:
        """Give me the file opened for reading."""

        if mode != "rb":
            raise ValueError(f"a file on another machine is only read, never opened as {mode!r}")

        return io.BufferedReader(RemoteReader(remote_file=self), buffer_size=1_000_000)


def build_file(text: str) -> Path | RemoteFile:
    """Give me the file `text` names: one on another machine for `<host>:<path>`, else one here."""

    match = REMOTE_PATTERN.fullmatch(text)
    if match and not Path(text).exists():
        return RemoteFile(host=match["host"], file_path=match["path"])

    return Path(text)
