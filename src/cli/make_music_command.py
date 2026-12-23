"""`mvs make-music`: make a new music track that follows a story's feeling, on the model server, and put it into the sound
library under a name a video's project can use."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from typing import Callable

import config
from models.library_track_spec import LibraryTrackSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_server_process_service
from services import music_library_service

DEFAULT_SECONDS = 120.0                                       # the concept's shortest track: no short loop repeats under a whole Short
MUSIC_TIMEOUT_S = 1800                                        # the model server's own limit for one piece (music_generation_service)
TEMPO_SCRIPT = config.PLAYBOOK_ROOT / "scripts" / "tag_music_tempo.py"


def _write_tempo(track_id: str) -> None:
    """Have the tempo script write the track's bar lines, so a longer video repeats it on a bar; without them it loops as before."""

    finished = subprocess.run([sys.executable, str(TEMPO_SCRIPT), track_id], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=False)
    print((finished.stdout or finished.stderr).strip(), flush=True)


_tempo_tagger: Callable[[str], None] = _write_tempo


def set_tempo_tagger(tagger: Callable[[str], None]) -> Callable[[str], None]:
    """Replace what writes a track's bar lines (a test's stand-in); give back the old one."""

    global _tempo_tagger
    replaced, _tempo_tagger = _tempo_tagger, tagger

    return replaced


def add_make_music_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--id", dest="track_id", required=True, help="the track's name in small letters and dashes: ann-lee-longing-cello")
    parser.add_argument("--title", required=True, help="what a person reads in the library")
    parser.add_argument("--feeling", required=True, help="the story's feeling in one word; the music follows it")
    parser.add_argument("--mood", required=True, help="what is heard and which story it fits")
    parser.add_argument("--description", required=True, help="the instruments, the pace and the colour, for the music model")
    parser.add_argument("--seconds", type=float, default=DEFAULT_SECONDS, help="how long the track lasts (default 120)")
    parser.add_argument("--server", default=None, help="the model server's address up to /v1 (default: mvs-sp's own address)")


def cmd_make_music(args: argparse.Namespace) -> int:
    """Make the track and print where it is; exit 0 when it is in the library, 1 when no music came, 2 when its name cannot be used."""

    track = LibraryTrackSpec(track_id=args.track_id, title=args.title, feeling=args.feeling, mood=args.mood,
                             description=args.description, seconds=args.seconds)
    refusal = music_library_service.find_refusal(track=track)
    if refusal is not None:
        print(f"REFUSED: {refusal}")
        return 2
    url = args.server or f"http://{model_server_process_service.DEFAULT_HOST}:{model_server_process_service.DEFAULT_PORT}/v1"
    started = time.monotonic()
    try:
        track_file = music_library_service.make_track(endpoint=ModelEndpointSpec(base_url=url, api_key_env="", timeout_s=MUSIC_TIMEOUT_S),
                                                      track=track)
    except (ModelEndpointError, music_library_service.SilentTrackError) as failed:
        print(f"FAILED: {failed}")
        return 1
    _tempo_tagger(track.track_id)
    print(f"{track.track_id} made in {time.monotonic() - started:.0f} s: {track_file}", flush=True)

    return 0
