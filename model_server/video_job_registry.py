"""The clips the server is making, one job each, the way the known providers' video requests work: a request creates a job
and answers at once, the job runs on a thread of its own while no other request holds a model, and the caller asks for its
end and then for its clip. A job is the presenter's clip (a face speaking a narration) or a shot of a video model (words and,
perhaps, a reference picture)."""

from __future__ import annotations

import dataclasses
import threading
import traceback
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

from models.model_endpoint import MultipartFileSpec
from models.video_shot_request import VideoShotRequest

IN_PROGRESS = "in_progress"
COMPLETED = "completed"
FAILED = "failed"


@dataclass
class VideoJobState:
    job_id: str
    model: str                                                # the presenter or video model that makes the clip
    work_dir: TemporaryDirectory                              # the inputs and the clip, until the clip is taken
    status: str = IN_PROGRESS
    error: str = ""                                           # why the job failed
    clip_path: Path | None = None
    seconds: float | None = None                              # a video shot's length; None for a presenter's clip
    size: str = ""                                            # a video shot's size as `480x832`; empty for a presenter's clip
    is_over: threading.Event = field(default_factory=threading.Event)   # set when the job completed or failed


class VideoJobRegistry:
    """Starts the jobs and finds them again by id."""

    def __init__(self,
                 make_clip: Callable[[str, Path, Path, Path, str], None] | None,
                 model_lock: threading.Lock,
                 make_video: Callable[[VideoShotRequest, Path], None] | None = None) -> None:
        self.make_clip = make_clip
        self.make_video = make_video
        self.model_lock = model_lock
        self.log: Callable[[str], None] = print               # where a failed job's trace goes
        self._job_dict: dict[str, VideoJobState] = {}
        self._dict_lock = threading.Lock()

    def _run(self,
             job: VideoJobState,
             make: Callable[[Path], None]) -> None:
        """Make the job's clip with `make`, which writes it to the path it is given, while no other request holds a model."""

        clip_path = Path(job.work_dir.name) / "clip.mp4"
        try:
            with self.model_lock:
                make(clip_path)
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

    def _start(self,
               job: VideoJobState,
               make: Callable[[Path], None]) -> VideoJobState:
        with self._dict_lock:
            self._job_dict[job.job_id] = job
        threading.Thread(target=self._run, kwargs={"job": job, "make": make}, daemon=True).start()

        return job

    def start_job(self,
                  model: str,
                  face: MultipartFileSpec,
                  audio: MultipartFileSpec,
                  prompt: str) -> VideoJobState:
        """Give me the job in which the presenter model `model` makes the clip of `face` speaking `audio`, as `prompt` says
        (empty: the model's own words), already running."""

        job = VideoJobState(job_id=f"video_{uuid.uuid4().hex[:16]}", model=model,
                            work_dir=TemporaryDirectory(prefix="mvs-clip-"))
        face_path = Path(job.work_dir.name) / f"face-{Path(face.file_name).name}"
        audio_path = Path(job.work_dir.name) / f"audio-{Path(audio.file_name).name}"
        face_path.write_bytes(face.content)
        audio_path.write_bytes(audio.content)

        return self._start(job=job, make=lambda clip_path: self.make_clip(model, face_path, audio_path, clip_path, prompt))

    def start_shot_job(self,
                       shot: VideoShotRequest,
                       reference: MultipartFileSpec | None) -> VideoJobState:
        """Give me the job in which the video model `shot.model` makes `shot`, already running; the reference picture, when
        there is one, is written into the job's folder and named in the shot the model gets."""

        job = VideoJobState(job_id=f"video_{uuid.uuid4().hex[:16]}", model=shot.model,
                            work_dir=TemporaryDirectory(prefix="mvs-shot-"), seconds=shot.seconds,
                            size=f"{shot.width}x{shot.height}")
        if reference is not None:
            reference_path = Path(job.work_dir.name) / f"reference-{Path(reference.file_name).name}"
            reference_path.write_bytes(reference.content)
            shot = dataclasses.replace(shot, reference_path=reference_path)

        return self._start(job=job, make=lambda clip_path: self.make_video(shot, clip_path))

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
