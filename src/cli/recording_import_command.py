"""`mvs import-recording SOURCE --into MEDIA_DIR`: take in the owner's own game recording (the picture, the game sound and the
voice track the OBS recorder wrote): cut all three where the game ends, let the server of `providers.transcription.url` write
down the words of the voice with their times, and keep the picture, the game sound, the voice and `words.json` in a Studio
project's media folder."""

from __future__ import annotations

import argparse
from pathlib import Path

from models.transcription_errors import TranscriptionHostError
from models.transcription_errors import TranscriptionRefusedError
from services import recording_import_service
from services import transcription_service


def add_import_recording_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("source", type=Path,
                        help="the folder the recorder wrote (its newest recording is taken), or one recording's base name, "
                             "its .mkv, or any of its three files")
    parser.add_argument("--into", type=Path, required=True,
                        help="the project's media folder the picture, the game sound, the voice and words.json are written to")
    parser.add_argument("--language", default="", help="the language the voice speaks (en, de, tr); empty lets Whisper find it out")


def cmd_import_recording(args: argparse.Namespace) -> int:
    """Take the recording in; exit 0 when it is in, 2 when a file of the recording is missing, 1 when the words could not be
    written down."""

    try:
        result = recording_import_service.import_recording(
            source=args.source, media_dir=args.into, transcribe=transcription_service.transcribe_words, language=args.language,
            report=lambda phase, message: print(message))
    except recording_import_service.RecordingImportError as refused:
        print(f"ERROR: {refused}")
        return 2
    except (TranscriptionHostError, TranscriptionRefusedError) as failed:
        print(f"ERROR: {failed}")
        return 1
    if result.cut_seconds is None:
        print(f"The picture never leaves the game: all {result.full_seconds:.1f} s are kept.")
    else:
        print(f"The game ends at {result.cut_seconds:.2f} s of {result.full_seconds:.1f} s: the picture, the game sound and the voice "
              f"are cut there.")
    print(f"{result.word_count} words in {result.sentence_count} sentences: {result.text}")
    print(f"Written to {args.into}: {', '.join(result.file_names)}")

    return 0
