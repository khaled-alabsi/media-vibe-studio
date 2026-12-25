"""`mvs make-music` makes a new track on a model server and puts it into the sound library: even in loudness, with no silent
stretch, and with an entry a video can name. A stand-in server answers here with a tone; no model runs, and the library is a
copy in a temporary folder."""

import argparse
import contextlib
import io
import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from cli import make_music_command
from models.library_track_spec import LibraryTrackSpec
from services import music_bed_service
from services import music_library_service

SAMPLE_RATE = 44100
SECONDS = 20
FIRST_ENTRY = '    {"id": "calm-jazzy-piano", "file": "music/calm-jazzy-piano.mp3", "kind": "music", "seconds": 115.48, "mood": "calm"}'
INDEX_TEXT = '{\n  "about": "the library",\n  "sounds": [\n' + FIRST_ENTRY + "\n  ]\n}\n"
WORDS = ("--id", "ann-lee-longing-cello", "--title", "Longing on the cello, for Ann Lee", "--feeling", "longing",
         "--mood", "a slow cello over warm piano; a story of a wish", "--description", "Slow cello over warm piano chords")


def _build_wav(silent_from: int | None = None,
               silent_seconds: float = SECONDS) -> bytes:
    """Give me a tone of SECONDS seconds as a WAV, silent for `silent_seconds` from second `silent_from` on when it is given."""

    tone = 0.2 * np.sin(2 * np.pi * 220 * np.arange(SECONDS * SAMPLE_RATE) / SAMPLE_RATE)
    if silent_from is not None:
        first = silent_from * SAMPLE_RATE
        tone[first:first + int(silent_seconds * SAMPLE_RATE)] = 0.0
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=np.stack([tone, tone], axis=1), samplerate=SAMPLE_RATE, format="WAV", subtype="PCM_16")

    return buffer.getvalue()


class _StandInHandler(BaseHTTPRequestHandler):
    """Answers `/v1/audio/music` with the next sound of `answer_list` (its last one again when they run out)."""

    answer_list: list[bytes] = []
    body_list: list[dict] = []

    def log_message(self, format, *args) -> None:  # the stand-in prints nothing
        return

    def do_POST(self) -> None:
        self.body_list.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        content = self.answer_list[min(len(self.body_list), len(self.answer_list)) - 1]
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


@contextlib.contextmanager
def _open_library(answer_list: list[bytes]):
    """A stand-in server that gives these sounds, and a library of one track in a temporary folder: its address and folder."""

    _StandInHandler.answer_list, _StandInHandler.body_list = answer_list, []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _StandInHandler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    saved = (music_bed_service.SOUND_DIR, music_bed_service.INDEX_FILE)
    saved_tagger = make_music_command.set_tempo_tagger(lambda track_id: None)
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        (folder / "music").mkdir()
        (folder / "index.json").write_text(INDEX_TEXT, encoding="utf-8")
        music_bed_service.SOUND_DIR, music_bed_service.INDEX_FILE = folder, folder / "index.json"
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}/v1", folder
        finally:
            music_bed_service.SOUND_DIR, music_bed_service.INDEX_FILE = saved
            make_music_command.set_tempo_tagger(saved_tagger)
            server.shutdown()
            server.server_close()


def _run(server_url: str, *argument_list: str) -> tuple[int, str]:
    """Run the command: give me its exit code and what it printed."""

    parser = argparse.ArgumentParser()
    make_music_command.add_make_music_arguments(parser)
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exit_code = make_music_command.cmd_make_music(parser.parse_args([*argument_list, "--server", server_url]))

    return exit_code, printed.getvalue()


def test_a_new_track_is_made_and_can_be_named_by_a_video():
    with _open_library(answer_list=[_build_wav()]) as (server_url, folder):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("the command ends well", exit_code == 0, printed)
        body = _StandInHandler.body_list[0]
        harness.check("the model reads the feeling, the description and that the track goes on evenly",
                      body["input"].startswith("longing: Slow cello over warm piano chords")
                      and music_library_service.EVEN_TRACK_WORDS in body["input"] and body["seconds"] == SECONDS, str(body))
        index_text = (folder / "index.json").read_text(encoding="utf-8")
        entry = next(sound for sound in json.loads(index_text)["sounds"] if sound["id"] == "ann-lee-longing-cello")
        harness.check("the entry says its mood, its licence and its credit",
                      entry["mood"].startswith("longing: a slow cello") and "Stability AI Community License" in entry["licence"]
                      and entry["credit"] == "Powered by Stability AI", str(entry))
        harness.check("the older entry is as it was", FIRST_ENTRY + "," in index_text.split("\n"), index_text)
        harness.check("the track's file is there and lasts its seconds",
                      abs(soundfile.info(str(folder / entry["file"])).duration - SECONDS) < 0.2 and entry["seconds"] == SECONDS, str(entry))
        harness.check("a video can name it", music_bed_service.find_music_track("ann-lee-longing-cello") is not None)


def test_a_track_with_a_silent_stretch_is_made_again_and_never_kept():
    with _open_library(answer_list=[_build_wav(silent_from=8), _build_wav()]) as (server_url, folder):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("the second try is kept", exit_code == 0 and len(_StandInHandler.body_list) == 2, printed)
    with _open_library(answer_list=[_build_wav(silent_from=8)]) as (server_url, folder):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("after the last try it says where the track is silent, and fails",
                      exit_code == 1 and "silent" in printed and len(_StandInHandler.body_list) == music_library_service.MAX_TRIES, printed)
        harness.check("nothing is put into the library", (folder / "index.json").read_text(encoding="utf-8") == INDEX_TEXT
                      and list((folder / "music").iterdir()) == [])


def test_a_gap_of_two_and_a_half_seconds_inside_the_track_is_refused_and_a_short_pause_is_kept_defect():
    # The defect: a slow bolero went into the library with the music gone for about two seconds at 0:47, since only a gap that filled
    # one of the fixed blocks of three seconds was seen.
    # The fix: a window of two seconds slides over the whole track.
    with _open_library(answer_list=[_build_wav(silent_from=8, silent_seconds=2.5), _build_wav()]) as (server_url, _):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("the track with the gap is made again", exit_code == 0 and len(_StandInHandler.body_list) == 2, printed)
    with _open_library(answer_list=[_build_wav(silent_from=8, silent_seconds=0.75)]) as (server_url, _):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("a pause of three quarters of a second is kept", exit_code == 0 and len(_StandInHandler.body_list) == 1, printed)


def test_a_track_whose_sound_stops_wholly_for_more_than_a_second_is_made_again_defect():
    # The defect: a tuba tune went into the library with no sound at all for 1.2 seconds in its middle, since only a gap of two
    # seconds counted.
    # The fix: a second window looks for one whole second with no sound.
    with _open_library(answer_list=[_build_wav(silent_from=8, silent_seconds=1.25), _build_wav()]) as (server_url, _):
        exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
        harness.check("the track with the stop is made again", exit_code == 0 and len(_StandInHandler.body_list) == 2, printed)


def test_a_track_silent_only_at_its_start_or_end_is_kept_without_its_silent_ends_defect():
    # The defect: a waltz of 120 seconds that ended at second 118 was thrown away as silent, in all three tries, four runs in a row.
    # The fix: the silent start and end are cut off, and only a track that keeps too little of its length, or is silent inside, is made again.
    for name, silent_from in (("start", 0), ("end", 17)):
        with _open_library(answer_list=[_build_wav(silent_from=silent_from, silent_seconds=3)]) as (server_url, folder):
            exit_code, printed = _run(server_url, *WORDS, "--seconds", str(SECONDS))
            harness.check(f"a track with a silent {name} is kept at its first try", exit_code == 0 and len(_StandInHandler.body_list) == 1, printed)
            entry = json.loads((folder / "index.json").read_text(encoding="utf-8"))["sounds"][-1]
            file_seconds = soundfile.info(str(folder / entry["file"])).duration
            harness.check(f"its silent {name} is cut off, and the entry says the length that is left",
                          abs(file_seconds - 17) < 0.4 and abs(entry["seconds"] - file_seconds) < 0.2, f"{file_seconds} {entry}")


def test_a_track_that_is_there_already_or_a_name_no_file_can_have_is_refused_before_the_model_works():
    with _open_library(answer_list=[_build_wav()]) as (server_url, _):
        for track_id in ("calm-jazzy-piano", "Ann Lee!"):
            exit_code, printed = _run(server_url, "--id", track_id, *WORDS[2:], "--seconds", str(SECONDS))
            harness.check(f"{track_id!r} is refused by name", exit_code == 2 and track_id in printed, printed)
        harness.check("the model was never asked", _StandInHandler.body_list == [], str(_StandInHandler.body_list))


def test_an_entry_is_added_as_the_last_line_of_the_library():
    track = LibraryTrackSpec(track_id="b", title="B", feeling="joy", mood="light", description="Light piano", seconds=20)
    added_text = music_library_service.add_entry_to_index_text(index_text=INDEX_TEXT, track=track)
    harness.check("one line more, the last one of the list", [sound["id"] for sound in json.loads(added_text)["sounds"]] == ["calm-jazzy-piano", "b"]
                  and len(added_text.split("\n")) == len(INDEX_TEXT.split("\n")) + 1, added_text)


def test_an_entry_goes_into_a_list_whose_bracket_stands_on_the_last_entrys_line_defect():
    # The defect: a new track was written behind the list's closing bracket, so no build could read the library any more.
    # The fix: what stands behind the last entry moves to a line of its own, below the new entry.
    track = LibraryTrackSpec(track_id="b", title="B", feeling="joy", mood="light", description="Light piano", seconds=20)
    glued_text = INDEX_TEXT.replace(FIRST_ENTRY + "\n  ]", FIRST_ENTRY + "  ]")
    harness.check("the bracket stands on the entry's line", FIRST_ENTRY + "  ]" in glued_text and len(json.loads(glued_text)["sounds"]) == 1, glued_text)
    added_text = music_library_service.add_entry_to_index_text(index_text=glued_text, track=track)
    harness.check("the library reads again, the new track last", [sound["id"] for sound in json.loads(added_text)["sounds"]] == ["calm-jazzy-piano", "b"], added_text)
