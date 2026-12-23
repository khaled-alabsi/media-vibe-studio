"""Make the presenter's clip ("portrait + speech to video") by asking a server: the video requests of the known providers.

Two styles, chosen by `providers.presenter.style`:

- `openai` (the default): OpenAI's `/v1/videos` job. `POST /v1/videos` carries the portrait as the `input_reference` part,
  the narration as an extra `audio` part and a `prompt`, and answers a job; `GET /v1/videos/{id}?wait=1` answers when the
  job has ended; `GET /v1/videos/{id}/content` is the clip. `mvs-sp serve-models` answers it with a talking-face model on
  a machine with a graphics card.
- `fal`: fal.ai's queue API. `POST <url>` (`https://queue.fal.run/<model-id>`) carries `{"image_url", "audio_url"}` as
  `data:` URLs and answers `request_id`, `status_url` and `response_url`; the status URL is read until it says
  `COMPLETED`, the response URL answers `{"video": {"url"}}`, and that URL is the clip. The key goes in `Authorization: Key`.
"""

from __future__ import annotations

import dataclasses
import mimetypes
import time
from pathlib import Path

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client

VIDEOS_PATH = "videos"
PRESENTER_MODEL = "flashhead"                                 # the model's name in the program's own server's list
# what the face does, in the words Vidu S3 Avatar reads (the same as its own default, so a narrated video's clip is the
# same as before); FlashHead has no prompt. The providers' video request requires one; a singer's request sends its own
PROMPT = "The person looks into the camera and talks with lively expressions, with small natural nods."
COMPLETED_STATUS = "completed"                                # a job's `status` when its clip can be fetched
FAL_STYLE = "fal"
FAL_COMPLETED = "COMPLETED"                                   # a fal request's `status` when its result can be fetched
FAL_POLL_PAUSE_S = 2.0                                        # between two reads of a fal request's status
wait_seconds = time.sleep                                     # the pause between two status reads; a test replaces it


def _build_file_part(path: Path) -> MultipartFileSpec:
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"

    return MultipartFileSpec(file_name=path.name, content=path.read_bytes(), media_type=media_type)


def _write_clip(clip_path: Path,
                content: bytes) -> None:
    part_path = clip_path.with_name(clip_path.name + ".part")
    part_path.write_bytes(content)
    part_path.replace(clip_path)


def read_clip_of_job(endpoint: ModelEndpointSpec,
                     created: dict,
                     clip_path: Path) -> None:
    """Wait for the `/v1/videos` job `created` (the server's answer to the request that started it) to end, and write its clip
    to `clip_path`; ModelEndpointError naming the URL and the reason the server gave when the job did not complete."""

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
    _write_clip(clip_path=clip_path,
                content=model_endpoint_client.get_bytes(endpoint=endpoint, path=f"{VIDEOS_PATH}/{job_id}/content"))


def _make_clip_through_openai_style(endpoint: ModelEndpointSpec,
                                    face_path: Path,
                                    audio_path: Path,
                                    clip_path: Path,
                                    prompt: str) -> None:
    created = model_endpoint_client.send_multipart(endpoint=endpoint,
                                                   path=VIDEOS_PATH,
                                                   field_dict={"model": endpoint.model or PRESENTER_MODEL, "prompt": prompt},
                                                   file_dict={"input_reference": _build_file_part(path=face_path),
                                                              "audio": _build_file_part(path=audio_path)})
    read_clip_of_job(endpoint=endpoint, created=created, clip_path=clip_path)


def _read_fal_address(endpoint: ModelEndpointSpec,
                      answer: dict,
                      field: str) -> str:
    address = answer.get(field)
    if not isinstance(address, str) or not address.startswith(("http://", "https://")):
        raise ModelEndpointError(url=endpoint.base_url, status=200, detail=f"the answer has no {field!r}: {str(answer)[:120]}")

    return address


def _make_clip_through_fal_style(endpoint: ModelEndpointSpec,
                                 face_path: Path,
                                 audio_path: Path,
                                 clip_path: Path) -> None:
    """fal.ai's queue: submit the portrait and the speech as `data:` URLs, read the status until `COMPLETED`, read the
    result's `video.url` and download it. The key is sent to the queue only, never to the address the video is on."""

    face, audio = _build_file_part(path=face_path), _build_file_part(path=audio_path)
    submitted = model_endpoint_client.send_json(
        endpoint=endpoint, path="",
        body={"image_url": model_endpoint_client.build_data_url(content=face.content, media_type=face.media_type),
              "audio_url": model_endpoint_client.build_data_url(content=audio.content, media_type=audio.media_type)})
    status_url = _read_fal_address(endpoint=endpoint, answer=submitted, field="status_url")
    response_url = _read_fal_address(endpoint=endpoint, answer=submitted, field="response_url")
    deadline = time.monotonic() + endpoint.timeout_s
    status = model_endpoint_client.get_json(endpoint=endpoint, path=status_url)
    while status.get("status") != FAL_COMPLETED:
        if time.monotonic() > deadline:
            raise ModelEndpointError(url=status_url, status=200,
                                     detail=f"the clip was not ready after {endpoint.timeout_s} s (status {status.get('status')!r})")
        wait_seconds(FAL_POLL_PAUSE_S)
        status = model_endpoint_client.get_json(endpoint=endpoint, path=status_url)
    if status.get("error"):
        raise ModelEndpointError(url=status_url, status=200, detail=f"the clip was not made: {status.get('error')}")
    result = model_endpoint_client.get_json(endpoint=endpoint, path=response_url)
    video = result.get("video")
    video_url = video.get("url") if isinstance(video, dict) else None
    if not isinstance(video_url, str) or not video_url:
        raise ModelEndpointError(url=response_url, status=200, detail=f"the result has no video url: {str(result)[:120]}")
    without_key = dataclasses.replace(endpoint, api_key_env="")
    _write_clip(clip_path=clip_path, content=model_endpoint_client.get_bytes(endpoint=without_key, path=video_url))


def make_clip_through_server(endpoint: ModelEndpointSpec,
                             face_path: Path,
                             audio_path: Path,
                             clip_path: Path,
                             prompt: str = PROMPT) -> None:
    """Make the face speaking the narration into `clip_path` on the server, in the request style `endpoint.style` names,
    doing what `prompt` says (a style that takes no prompt, fal's, ignores it); ModelEndpointError naming the URL and the
    status, or the reason the server gave for a job that failed, when it cannot."""

    if endpoint.style == FAL_STYLE:
        _make_clip_through_fal_style(endpoint=endpoint, face_path=face_path, audio_path=audio_path, clip_path=clip_path)
        return
    _make_clip_through_openai_style(endpoint=endpoint, face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                    prompt=prompt)
