"""Make the presenter's clip by asking a server: the video requests of the known providers. `POST /v1/videos` carries the
face as the `input_reference` part and the narration as an `audio` part and answers a job, `GET /v1/videos/{id}?wait=1`
answers when the job has ended, and `GET /v1/videos/{id}/content` is the clip.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client

VIDEOS_PATH = "videos"
PRESENTER_MODEL = "flashhead"                                 # the model's name in the program's own server's list
PROMPT = "The face speaks the audio, looking at the camera."  # `prompt` is required by the providers' video request
COMPLETED_STATUS = "completed"                                # a job's `status` when its clip can be fetched


def _build_file_part(path: Path) -> MultipartFileSpec:
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"

    return MultipartFileSpec(file_name=path.name, content=path.read_bytes(), media_type=media_type)


def make_clip_through_server(endpoint: ModelEndpointSpec,
                             face_path: Path,
                             audio_path: Path,
                             clip_path: Path) -> None:
    """Make the face speaking the narration into `clip_path` on the server; ModelEndpointError naming the URL and the
    status, or the reason the server gave for a job that failed, when it cannot."""

    created = model_endpoint_client.send_multipart(endpoint=endpoint,
                                                   path=VIDEOS_PATH,
                                                   field_dict={"model": endpoint.model or PRESENTER_MODEL, "prompt": PROMPT},
                                                   file_dict={"input_reference": _build_file_part(path=face_path),
                                                              "audio": _build_file_part(path=audio_path)})
    job_id = created.get("id")
    if not isinstance(job_id, str) or not job_id:
        raise ModelEndpointError(url=f"{endpoint.base_url}/{VIDEOS_PATH}", status=200,
                                 detail=f"the answer has no job 'id': {str(created)[:120]}")
    job_url = f"{endpoint.base_url.rstrip('/')}/{VIDEOS_PATH}/{job_id}"
    finished = model_endpoint_client.get_json(endpoint=endpoint, path=f"{VIDEOS_PATH}/{job_id}?wait=1")
    if finished.get("status") != COMPLETED_STATUS:
        error = finished.get("error")
        reason = error.get("message") if isinstance(error, dict) else error
        raise ModelEndpointError(url=job_url, status=200,
                                 detail=f"the clip was not made (status {finished.get('status')!r}): {reason}")
    part_path = clip_path.with_name(clip_path.name + ".part")
    part_path.write_bytes(model_endpoint_client.get_bytes(endpoint=endpoint, path=f"{VIDEOS_PATH}/{job_id}/content"))
    part_path.replace(clip_path)
