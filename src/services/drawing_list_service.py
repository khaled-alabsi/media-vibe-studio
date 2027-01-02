"""Draw a video's list of pictures with a picture model that keeps a real person from a photo (`POST /v1/images/edits`):
the list a worker writes by the picture protocol, one picture at a time, each saved under its own name.

The list is a JSON file: `ref_dir` (the folder of the reference photos), one look sentence per look as `<look>_look`
(`"strip_look": "..."`), and `jobs`, each with `id`, `look`, `ref` (a photo in `ref_dir`; left out when the picture shows
no person: it is then drawn from its words alone, `POST /v1/images/generations`), `seed` and `prompt`. It may hold
`clothes`, what the person on a reference photo wears, by the photo's file name (`{"zuri.png": "Both sleeves are magenta."}`):
every drawing made from that photo gets these words, since a model paints a part whose colour nobody names in another one.
"""

from __future__ import annotations

import json
from pathlib import Path

from models.drawing_job import DrawingJobSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import image_wire_service
from services import model_endpoint_client

EDITS_PATH = "images/edits"                                   # where a model server draws from reference pictures, under `/v1`
GENERATIONS_PATH = "images/generations"                       # where it draws from words alone, under `/v1`
MODELS_PATH = "models"                                      # what a model server answers when it is up, under `/v1`
REFERENCE_FIELD = "image[]"                                   # OpenAI's name for a reference picture of an edits form
# the media type each photo ending is sent as; a reference photo of another kind is refused by name
MEDIA_TYPE_BY_SUFFIX = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def _read_job(job: dict,
              list_dict: dict,
              reference_dir: Path) -> DrawingJobSpec:
    """Give me one job of the list; ValueError naming the job and what it lacks."""

    job_id = job.get("id", "")
    look_key = f"{job.get('look', '')}_look"
    if not job_id or not job.get("prompt"):
        raise ValueError(f"a drawing in the list has no id or no prompt: {str(job)[:120]}")
    if not list_dict.get(look_key):
        raise ValueError(f"drawing {job_id!r} names the look {job.get('look')!r}, and the list has no {look_key!r}")
    reference_path = None                                     # a drawing with no person in it names no reference photo
    if job.get("ref"):
        reference_path = reference_dir / job["ref"]
        if not reference_path.is_file():
            raise ValueError(f"drawing {job_id!r}: its reference photo {reference_path} is not there")
        if reference_path.suffix.lower() not in MEDIA_TYPE_BY_SUFFIX:
            raise ValueError(f"drawing {job_id!r}: its reference photo {reference_path.name} is no PNG, JPEG or WebP")

    look_sentence = list_dict[look_key]
    clothes = list_dict.get("clothes", {}).get(job.get("ref", ""), "")
    if clothes:
        look_sentence = f"{look_sentence} {clothes}"

    return DrawingJobSpec(job_id=job_id, prompt=job["prompt"], look_sentence=look_sentence,
                          reference_path=reference_path, seed=int(job.get("seed", 0)))


def load_drawing_jobs(list_path: Path,
                      asked_id_list: list[str] | None = None) -> list[DrawingJobSpec]:
    """Give me the drawings of the list file asked for, or every one, in the list's order; ValueError naming the first one
    that cannot be drawn or that the list does not hold."""

    list_dict = json.loads(list_path.read_text(encoding="utf-8-sig"))
    raw_job_list = list_dict.get("jobs", [])
    unused_photo_list = sorted(set(list_dict.get("clothes", {})) - {job.get("ref", "") for job in raw_job_list})
    if unused_photo_list:
        raise ValueError(f"the list's clothes name {', '.join(unused_photo_list)}, and no drawing is made from it")
    if asked_id_list:
        unknown_id_list = sorted(set(asked_id_list) - {job.get("id", "") for job in raw_job_list})
        if unknown_id_list:
            raise ValueError(f"the list has no drawing named {', '.join(unknown_id_list)}")
        raw_job_list = [job for job in raw_job_list if job.get("id", "") in asked_id_list]

    reference_dir = Path(list_dict.get("ref_dir", ""))
    has_reference = any(job.get("ref") for job in raw_job_list)
    if has_reference and not reference_dir.is_dir():
        raise ValueError(f"the list's ref_dir {reference_dir} is no folder")

    return [_read_job(job=job, list_dict=list_dict, reference_dir=reference_dir) for job in raw_job_list]


def is_server_up(endpoint: ModelEndpointSpec) -> bool:
    """Does the model server answer at its address?"""

    try:
        model_endpoint_client.get_json(endpoint=endpoint, path=MODELS_PATH)
    except ModelEndpointError:
        return False  # nobody answered: the caller starts the server or says it is down

    return True


def _ask_for_picture(endpoint: ModelEndpointSpec,
                     job: DrawingJobSpec,
                     path: str,
                     model_name: str,
                     size: str) -> dict:
    """Give me the server's answer for one drawing: from its reference photo when it has one, else from its words."""

    if job.reference_path is None:
        body = {"model": model_name, "prompt": job.build_full_prompt(), "size": size, "n": 1,
                "response_format": image_wire_service.RESPONSE_FORMAT}
        if job.seed > 0:
            body["seed"] = job.seed                           # the server takes a seed above zero, or none

        return model_endpoint_client.send_json(endpoint=endpoint, path=path, body=body)

    reference = MultipartFileSpec(file_name=job.reference_path.name, content=job.reference_path.read_bytes(),
                                  media_type=MEDIA_TYPE_BY_SUFFIX[job.reference_path.suffix.lower()])
    field_dict = {"model": model_name, "prompt": job.build_full_prompt(), "size": size, "seed": str(job.seed)}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path=path, field_dict=field_dict,
                                                file_dict={REFERENCE_FIELD: reference})


def draw_job(endpoint: ModelEndpointSpec,
             job: DrawingJobSpec,
             picture_path: Path,
             model_name: str,
             size: str) -> None:
    """Draw one picture of the list and save it at `picture_path`; ModelEndpointError when the server cannot."""

    path = GENERATIONS_PATH if job.reference_path is None else EDITS_PATH
    answer = _ask_for_picture(endpoint=endpoint, job=job, path=path, model_name=model_name, size=size)
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=path, answer=answer)
    picture_bytes = model_endpoint_client.read_base64_field(endpoint=endpoint, path=path, answer=item,
                                                            field=image_wire_service.RESPONSE_FORMAT)
    picture_path.parent.mkdir(parents=True, exist_ok=True)
    picture_path.write_bytes(picture_bytes)
