"""The models a music video uses, each with its licence and what the licence asks, so the user reads them before using a model: the
singer's clip (Vidu S3 Avatar), the video shots (Wan 2.1 VACE and text-to-video), and the voice split (Demucs). The facts come from
the program's own record of each model, which `GET /v1/models/{id}` of a model server repeats; the server only says whether it has
the model and can run it. A model server that is not named or does not answer changes nothing in the facts."""

from __future__ import annotations

import dataclasses
import sys

import repo_paths

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

from models.model_endpoint_errors import ModelEndpointError  # noqa: E402  the program's error for a model server that does not answer
from services import model_endpoint_client  # noqa: E402  finds the model servers the settings name and asks them
from services import video_generation_service  # noqa: E402  the two video models' records
from services import vidu_avatar_service  # noqa: E402  the singer's clip model's record
from services import voice_split_wire_service  # noqa: E402  the voice split model's record

PROBE_TIMEOUT_SECONDS = 5                                 # a model server that takes longer is called not answering: the page must not hang on it
MODEL_LIST_PATH = "models?installed=all"                  # `GET /v1/models` with the models the server lacks too
SERVER_KIND_DICT = {"presenter": "presenter", "video": "video", "audio-separation": "voice_split"}   # model kind -> the settings' kind of server
MODEL_SPEC_LIST = [vidu_avatar_service.VIDU_AVATAR_MODEL, *video_generation_service.VIDEO_MODEL_LIST, voice_split_wire_service.DEMUCS_MODEL]
MODEL_WORD_DICT = {                                       # the studio's own words for what each model does for a music video
    vidu_avatar_service.VIDU_AVATAR_MODEL.name: "Makes the singer's face sing the song's voice, and listen with her mouth closed.",
    video_generation_service.VACE_MODEL.name: "Makes a video shot of up to 5 seconds from words and a picture of the singer.",
    video_generation_service.WAN_TEXT_TO_VIDEO_MODEL.name: "Makes a video shot of up to 5 seconds from words alone.",
    voice_split_wire_service.DEMUCS_MODEL.name:"Splits the song's voice from its music.",
}


def _build_endpoint_list(model_kind: str) -> list:
    """Give me the model servers the settings name for the kind of model, each with the short time a look may take."""

    return [dataclasses.replace(endpoint, timeout_s=PROBE_TIMEOUT_SECONDS)
            for endpoint in model_endpoint_client.find_endpoints(kind=SERVER_KIND_DICT[model_kind])]


def _read_server_models(endpoint_list: list) -> tuple[dict[str, dict], dict[str, object], list[str]]:
    """Give me what the servers say: each listed model by its id with the server's address, and the sentence of each server that does not
    answer."""

    entry_dict, endpoint_dict, problem_list = {}, {}, []
    for endpoint in endpoint_list:
        try:
            answer = model_endpoint_client.get_json(endpoint=endpoint, path=MODEL_LIST_PATH)
        except ModelEndpointError as unreachable:
            problem_list.append(f"The model server at {endpoint.base_url} does not answer: {unreachable.detail}")
            continue
        for entry in answer.get("data", []):
            entry_dict.setdefault(entry["id"], entry)
            endpoint_dict.setdefault(entry["id"], endpoint)

    return entry_dict, endpoint_dict, problem_list


def _read_model_record(endpoint: object,
                       model_id: str) -> dict:
    """Give me the server's whole record of the model (`GET /v1/models/{id}`); an empty one when it does not give it."""

    try:
        return model_endpoint_client.get_json(endpoint=endpoint, path=f"models/{model_id}")
    except ModelEndpointError:
        return {}


def _say_server(model_id: str,
                endpoint_list: list,
                entry_dict: dict[str, dict],
                endpoint_dict: dict[str, object],
                problem_list: list[str]) -> str:
    """Give me one sentence on whether a model server has the model and can run it."""

    if not endpoint_list:
        return "No model server is named for this model in this computer's settings, so it cannot be used yet."
    entry = entry_dict.get(model_id)
    if entry is None:
        return " ".join(problem_list) if problem_list else f"The model server at {endpoint_list[0].base_url} does not list this model."
    address = endpoint_dict[model_id].base_url
    if entry["installed"] is False:
        return f"Not installed on the model server at {address}: {entry['unavailable_reason']}"
    if entry["available"] is False:
        return f"The model server at {address} has it but cannot run it: {entry['unavailable_reason']}"

    return f"Ready on the model server at {address}."


def list_model_cards() -> list[dict]:
    """Give me one card for each model of a music video: `{id, kind, fullName, role, maker, licence, conditions, secondsPerItem,
    huggingFaceUrl, serverNote, isReady}`, where `serverNote` says whether a model server has it. The licence and its conditions are the
    program's record of the model, which the server's own record replaces when it gives one."""

    server_dict = {}
    for model_kind in SERVER_KIND_DICT:
        endpoint_list = _build_endpoint_list(model_kind=model_kind)
        server_dict[model_kind] = (endpoint_list, *_read_server_models(endpoint_list=endpoint_list))
    card_list = []
    for spec in MODEL_SPEC_LIST:
        endpoint_list, entry_dict, endpoint_dict, problem_list = server_dict[spec.kind]
        record = _read_model_record(endpoint=endpoint_dict[spec.name], model_id=spec.name) if spec.name in endpoint_dict else {}
        details = record.get("details") or {}
        entry = entry_dict.get(spec.name)
        card_list.append({
            "id": spec.name, "kind": spec.kind, "fullName": record.get("name") or spec.full_name, "role": MODEL_WORD_DICT[spec.name],
            "maker": record.get("maker") or spec.maker, "licence": record.get("licence") or spec.licence,
            "conditions": details.get("conditions") or spec.conditions or "",
            "secondsPerItem": record.get("seconds_per_item") or spec.seconds_per_item,
            "huggingFaceUrl": record.get("huggingface_url") or "",
            "serverNote": _say_server(model_id=spec.name, endpoint_list=endpoint_list, entry_dict=entry_dict,
                                      endpoint_dict=endpoint_dict, problem_list=problem_list),
            "isReady": bool(entry and entry["installed"] and entry["available"])})

    return card_list
