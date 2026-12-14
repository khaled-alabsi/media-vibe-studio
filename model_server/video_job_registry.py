"""The presenter's clips the server is making, one job each, the way the known providers' video requests work: a request
creates a job and answers at once, the job runs on a thread of its own while no other request holds a model, and the
caller asks for its end and then for its clip."""

from __future__ import annotations

import threading
import traceback
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

from models.model_endpoint import MultipartFileSpec

IN_PROGRESS = "in_progress"
COMPLETED = "completed"
FAILED = "failed"


@dataclass
class VideoJobState:
    job_id: str
    model: str                                                # the presenter model that makes the clip
    work_dir: TemporaryDirectory                              # the face, the narration and the clip, until the clip is taken
    status: str = IN_PROGRESS
    error: str = ""                                           # why the job failed
    clip_path: Path | None = None
    is_over: threading.Event = field(default_factory=threading.Event)   # set when the job completed or failed


class VideoJobRegistry:
    """Starts the jobs and finds them again by id."""

    def __init__(self,
                 make_clip: Callable[[str, Path, Path, Path], None],
                 model_lock: threading.Lock) -> None:
        self.make_clip = make_clip
        self.model_lock = model_lock
        self.log: Callable[[str], None] = print               # where a failed job's trace goes
        self._job_dict: dict[str, VideoJobState] = {}
        self._dict_lock = threading.Lock()

    def _run(self,
             job: VideoJobState,
             face_path: Path,
             audio_path: Path) -> None:
        clip_path = Path(job.work_dir.name) / "clip.mp4"
        try:
            with self.model_lock:
                self.make_clip(job.model, face_path, audio_path, clip_path)
            if not clip_path.is_file():
                raise FileNotFoundError("the model ended without writing the clip")
            job.clip_path = clip_path
            job.status = COMPLETED
        except Exception as failure:  # noqa: BLE001
            # the one place a clip's failure ends: the caller asks for the job and reads the reason, and the trace goes to
            # the server's own log
            self.log(traceback.format_exc())
            job.error = f"{type(failure).__name__}: {failure}"
            job.status = FAILED
        finally:
            job.is_over.set()

    def start_job(self,
                  model: str,
                  face: MultipartFileSpec,
                  audio: MultipartFileSpec) -> VideoJobState:
        """Give me the job in which the presenter model `model` makes the clip of `face` speaking `audio`, already
        running."""

        job = VideoJobState(job_id=f"video_{uuid.uuid4().hex[:16]}", model=model,
                            work_dir=TemporaryDirectory(prefix="mvs-clip-"))
        face_path = Path(job.work_dir.name) / f"face-{Path(face.file_name).name}"
        audio_path = Path(job.work_dir.name) / f"audio-{Path(audio.file_name).name}"
        face_path.write_bytes(face.content)
        audio_path.write_bytes(audio.content)
        with self._dict_lock:
            self._job_dict[job.job_id] = job
        threading.Thread(target=self._run, kwargs={"job": job, "face_path": face_path, "audio_path": audio_path},
                         daemon=True).start()

        return job

    def find_job(self,
                 job_id: str) -> VideoJobState | None:
        with self._dict_lock:
            return self._job_dict.get(job_id)

    def take_clip(self,
                  job: VideoJobState) -> bytes:
        """Give me the clip of a completed job and free its files: a clip is fetched once."""

        with self._dict_lock:
            was_waiting = self._job_dict.pop(job.job_id, None) is not None
        if not was_waiting:
            raise KeyError(job.job_id)          # another request took this clip a moment ago
        content = job.clip_path.read_bytes()
        job.work_dir.cleanup()

        return content
