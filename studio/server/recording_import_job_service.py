"""Take the owner's own game recording into a project, in the background: the picture, the game sound and the voice track cut where
the game ends, and `words.json` with the words and the second each was said, all in the project's media folder. The page starts it
(`POST /api/projects/<folder>/recording-import`) and asks how far it is (`GET`), the way it does for the preview video.

The work is d2v's `recording_import_service`; this module runs it in a thread, keeps one job for each project, and writes the words
down with the transcription server `providers.transcription.url` names (the studio has no Whisper of its own). A recording of a
few minutes takes under a minute: reading the picture 5 s, the words 10 s on a CPU.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

import repo_paths
from maker_service import MEDIA_DIR_NAME

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

from models.transcription_errors import TranscriptionHostError, TranscriptionRefusedError  # noqa: E402
from services import recording_import_service  # noqa: E402  d2v's service: finds the files, the game's end, the cut and the words
from services import transcription_service  # noqa: E402  d2v's service: the words of a recording

DEFAULT_SOURCE = Path.home() / "Movies" / "game-recorder"     # where the recorder writes (scripts/game_recorder_obs.py)
JOB_LOCK = threading.Lock()                                   # guards JOB_DICT
JOB_DICT: dict[str, dict] = {}                                # the newest job of each project, by its folder name
THREAD_DICT: dict[str, threading.Thread] = {}


def find_source(source: str) -> Path:
    """Give me the recording the page named (a folder, a base name or one of its files, `~` the user's home), the recorder's own
    folder when it named none."""

    return Path(source.strip()).expanduser() if source.strip() else DEFAULT_SOURCE


def _read_result_from_words(media_dir: Path) -> dict | None:
    """Give me what an earlier import kept, read from the project's `words.json`; None when there is none."""

    words_file = media_dir / recording_import_service.WORDS_FILE
    if not words_file.is_file():
        return None
    document = json.loads(words_file.read_text(encoding="utf-8"))

    return {"recording": document["recording"], "fullSeconds": document["fullSeconds"], "cutSeconds": document["cutSeconds"],
            "keptSeconds": document["cutSeconds"] if document["cutSeconds"] is not None else document["fullSeconds"],
            "wordCount": len(document["words"]), "sentenceCount": len(document["sentences"]), "text": document["text"],
            "files": [name for name in recording_import_service.MEDIA_FILE_NAMES if (media_dir / name).is_file()]}


def _run_job(job: dict,
             source: Path,
             media_dir: Path,
             language: str) -> None:

    def report(phase: str,
               message: str) -> None:
        with JOB_LOCK:
            job.update({"phase": phase, "message": message})

    try:
        outcome = recording_import_service.import_recording(source=source, media_dir=media_dir,
                                                            transcribe=transcription_service.transcribe_words,
                                                            language=language, report=report)
        with JOB_LOCK:
            job.update({"status": "done", "phase": "done", "message": "The recording is in the project.",
                        "result": {"recording": outcome.base_name, "fullSeconds": outcome.full_seconds,
                                   "cutSeconds": outcome.cut_seconds, "keptSeconds": outcome.kept_seconds,
                                   "wordCount": outcome.word_count, "sentenceCount": outcome.sentence_count,
                                   "text": outcome.text, "files": list(outcome.file_names)}})
    except (recording_import_service.RecordingImportError, TranscriptionHostError, TranscriptionRefusedError) as error:
        with JOB_LOCK:                                        # the owner reads why: a missing file, no server for the words
            job.update({"status": "failed", "message": str(error)})
    except Exception as error:                                # any other failure is read, never a silent hang of the page's progress
        with JOB_LOCK:
            job.update({"status": "failed", "message": str(error) or error.__class__.__name__})


def start_import(project: dict,
                 projects_dir: Path,
                 source: str,
                 language: str) -> dict:
    """Start taking the recording `source` names into the project, and give me its job. An import of this project that is still
    running is handed back as it is, never started twice."""

    folder = project["folder"]
    with JOB_LOCK:
        running = JOB_DICT.get(folder)
        if running and running["status"] == "running":
            return dict(running)
        job = {"status": "running", "phase": "finding", "message": "Starting"}
        JOB_DICT[folder] = job
    thread = threading.Thread(target=_run_job, daemon=True,
                              args=(job, find_source(source), projects_dir / folder / MEDIA_DIR_NAME, language or project.get("language") or ""))
    THREAD_DICT[folder] = thread
    thread.start()

    return dict(job)


def wait_for_job(project_folder: str) -> None:
    """Return when the project's newest import has ended; for the tests and for a caller with nothing else to do (the page polls)."""

    thread = THREAD_DICT.get(project_folder)
    if thread is not None:
        thread.join()


def read_job(project_folder: str,
             projects_dir: Path) -> dict:
    """Give me the project's newest import job; with none since the server started, the import kept in its media folder if there is
    one, else an idle job."""

    with JOB_LOCK:
        job = JOB_DICT.get(project_folder)
        if job:
            return dict(job)
    result = _read_result_from_words(media_dir=projects_dir / project_folder / MEDIA_DIR_NAME)
    if result is not None:
        return {"status": "done", "phase": "done", "message": "The recording imported earlier", "result": result}

    return {"status": "idle", "phase": "", "message": ""}
