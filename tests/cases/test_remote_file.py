"""A video on another machine is read over SSH as if it lay here. The stand-in for the other machine is this one: the same
reader script runs, only without SSH."""

import importlib.util
import io
import os
import sys
import tempfile
from pathlib import Path

from googleapiclient.http import MediaIoBaseUpload
from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


class FakeHost:
    """A stand-in for the other machine: it runs each command here and keeps what was asked of it."""

    def __init__(self):
        self.wanted_list = []                                         # the last word of each command: "size" or a first byte

    def build_command(self, host, command):
        self.wanted_list.append(command[-1])
        return [sys.executable, str(SCRIPTS_DIR / "read_file_part.py"), *command[2:]]


def _load_module(host: FakeHost):
    """Give me the module loaded fresh, talking to `host` with no wait between two tries."""

    spec = importlib.util.spec_from_file_location("remote_file_under_test", SCRIPTS_DIR / "remote_file.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.run_on_host = host.build_command
    module.WAIT_SECONDS = 0

    return module


def test_only_a_host_and_a_path_name_a_file_on_another_machine():
    module = _load_module(host=FakeHost())
    remote = module.build_file(text="pc:D:/song-videos-8k/devour-maw-8k-mvs.mp4")
    harness.check("the host is read", remote.host == "pc", remote.host)
    harness.check("the path is read", str(remote.file_path) == "D:/song-videos-8k/devour-maw-8k-mvs.mp4", str(remote))
    harness.check("the name is the file's", remote.name == "devour-maw-8k-mvs.mp4", remote.name)
    for text in ("/tmp/film.mp4", "output/film.mp4", "D:/film.mp4", "pc:D:/a & del b.mp4"):
        harness.check(f"{text} is a file here", isinstance(module.build_file(text=text), Path))


def test_the_upload_reads_every_byte_in_order_over_one_connection():
    host = FakeHost()
    module = _load_module(host=host)
    content = os.urandom(3_300_000)
    with tempfile.TemporaryDirectory() as folder_name:
        video_path = Path(folder_name) / "film.mp4"
        video_path.write_bytes(content)
        remote = module.RemoteFile(host="pc", file_path=str(video_path))
        with remote.open("rb") as opened_file:
            media = MediaIoBaseUpload(opened_file, mimetype="video/mp4", chunksize=1024 * 1024, resumable=True)
            piece_list = []
            for start in range(0, media.size(), media.chunksize()):
                stream = media.stream()
                stream.seek(start)
                piece_list.append(stream.read(media.chunksize()))
    harness.check("the upload knows the size", media.size() == len(content), str(media.size()))
    harness.check("every byte came, in order", b"".join(piece_list) == content)
    harness.check("one connection reads the whole file", host.wanted_list == ["size", "0"], str(host.wanted_list))


def test_a_lost_connection_goes_on_at_the_same_byte():
    module = _load_module(host=FakeHost())
    content = os.urandom(5_000_000)
    with tempfile.TemporaryDirectory() as folder_name:
        video_path = Path(folder_name) / "film.mp4"
        video_path.write_bytes(content)
        with module.RemoteFile(host="pc", file_path=str(video_path)).open("rb") as opened_file:
            start = opened_file.read(1_500_000)
            opened_file.raw.process.kill()
            harness.check("the file is whole after a lost connection", start + opened_file.read() == content)
            opened_file.seek(100)
            harness.check("a jump back reads from there", opened_file.read(50) == content[100:150])
            opened_file.seek(-10, io.SEEK_END)
            harness.check("a jump to the end reads the last bytes", opened_file.read() == content[-10:])


def test_a_machine_that_was_away_for_minutes_is_a_lost_line_defect():
    # Defect: the PC was away for four minutes, and the upload of a five hour video ended at once, although it waits half an hour for a lost line.
    # Fix: the reader says "a lost line" (ConnectionError), which the upload knows and waits for.
    module = _load_module(host=FakeHost())
    with tempfile.TemporaryDirectory() as folder_name:
        video_path = Path(folder_name) / "film.mp4"
        video_path.write_bytes(b"film" * 100)
        with module.RemoteFile(host="pc", file_path=str(video_path)).open("rb") as opened_file:
            module.run_on_host = lambda host, command: [sys.executable, "-c", ""]      # the machine sends nothing
            is_lost_line = False
            try:
                opened_file.read()
            except ConnectionError:
                is_lost_line = True
            harness.check("the upload can wait for it", is_lost_line)
            module.run_on_host = FakeHost().build_command                              # the machine is back
            opened_file.seek(0)
            harness.check("the same opened file reads on", opened_file.read() == b"film" * 100)


def test_a_file_that_ends_too_early_is_an_error_never_a_short_video():
    module = _load_module(host=FakeHost())
    with tempfile.TemporaryDirectory() as folder_name:
        video_path = Path(folder_name) / "film.mp4"
        video_path.write_bytes(b"film" * 100)
        remote = module.RemoteFile(host="pc", file_path=str(video_path))
        with remote.open("rb") as opened_file:
            opened_file.raw.size += 1                                 # the machine said one byte more than it sends
            try:
                opened_file.read()
                error_text = ""
            except OSError as error:
                error_text = str(error)
        harness.check("a short read is an error", "stopped at byte 400 of 401" in error_text, error_text)

        missing = module.RemoteFile(host="pc", file_path=str(video_path) + ".gone")
        harness.check("a file that is not there is no file", not missing.is_file())
        try:
            missing.stat()
            error_text = ""
        except FileNotFoundError as error:
            error_text = str(error)
        harness.check("the error names the missing file", "film.mp4.gone" in error_text, error_text)
