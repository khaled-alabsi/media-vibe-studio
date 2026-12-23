"""Make a video shot by asking a server: OpenAI's `/v1/videos` job, the request `mvs-sp serve-models` answers with a video model.
`POST /v1/videos` carries the `model`, the `prompt`, the `seconds`, the `size`, the `seed`, the `negative_prompt`, the
`model_path` (a file or folder of weights on the server's machine, when the shot is to use them) and, for a model that takes
one, the reference picture as the `input_reference` part, and answers a job at once; `GET /v1/videos/{id}?wait=1` answers when
the job has ended and `GET /v1/videos/{id}/content` is the clip. The server is `providers.video.url`."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.video_shot_request import VideoShotRequest
from services import model_endpoint_client
from services import presenter_wire_service

__all__ = ["make_shot", "make_shot_through_server"]

VIDEO_KIND = "video"                                          # the kind of `providers.video`


def _build_form(shot: VideoShotRequest) -> tuple[dict[str, str], dict[str, MultipartFileSpec]]:
    """Give me the fields and the files of the request that asks for `shot`."""

    field_dict = {"model": shot.model, "prompt": shot.prompt, "seconds": f"{shot.seconds:g}",
                  "size": f"{shot.width}x{shot.height}", "seed": str(shot.seed)}
    if shot.negative_prompt:
        field_dict["negative_prompt"] = shot.negative_prompt
    if shot.model_path is not None:
        field_dict["model_path"] = str(shot.model_path)
    file_dict = {}
    if shot.reference_path is not None:
        media_type = mimetypes.guess_type(shot.reference_path.name)[0] or "application/octet-stream"
        file_dict["input_reference"] = MultipartFileSpec(file_name=shot.reference_path.name,
                                                         content=shot.reference_path.read_bytes(), media_type=media_type)

    return field_dict, file_dict


def make_shot_through_server(endpoint: ModelEndpointSpec,
                             shot: VideoShotRequest,
                             clip_path: Path) -> None:
    """Make `shot` into `clip_path` on the server; ModelEndpointError naming the URL and the status, or the reason the
    server gave for a job that failed, when it cannot."""

    field_dict, file_dict = _build_form(shot=shot)
    created = model_endpoint_client.send_multipart(endpoint=endpoint, path=presenter_wire_service.VIDEOS_PATH,
                                                   field_dict=field_dict, file_dict=file_dict)
    presenter_wire_service.read_clip_of_job(endpoint=endpoint, created=created, clip_path=clip_path)


def make_shot(shot: VideoShotRequest,
              clip_path: Path) -> None:
    """Make `shot` into `clip_path` on the server `providers.video.url` names; ModelEndpointError saying so when no server
    is named, or the reason the server gave."""

    endpoint_list = model_endpoint_client.find_endpoints(kind=VIDEO_KIND)
    if not endpoint_list:
        raise ModelEndpointError(url="", status=None, detail=model_endpoint_client.describe_missing_url(kind=VIDEO_KIND))
    make_shot_through_server(endpoint=endpoint_list[0], shot=shot, clip_path=clip_path)
