"""The speech models and voices the studio's voice menu offers, and the sounds a person uploaded to copy a voice from.

The stock voices of each model are listed in the program's own file (`assets/voices/stock-voices.json`). The uploaded sounds
are kept by the computer that runs the voice server (`mvs serve-models`, the host `providers.speech.url` names), in one local
folder git ignores, so the same sound is never uploaded twice: the studio lists them from the server and passes an upload on to
it. A server that does not answer lists no saved sounds; it is not an error of the page."""

from __future__ import annotations

import base64
import sys

import repo_paths
from studio_errors import StudioHostError, StudioRequestError

MAX_SOUND_BYTES = 30_000_000                              # a sound to copy a voice from is a few seconds; 30 MB is a long recording
NO_SPEECH_HOST_MESSAGE = ("No voice server is set, so a sound cannot be saved. Ask whoever runs the studio to connect one "
                          "(the setting `providers.speech.url`).")

# the models that speak in the voice menu: [the engine a project's voice names in front of its voice, the words the menu shows,
# whether the model can copy a voice from a sound]; Kokoro and the models with no voice list of their own are not here, since
# their voices are the page's own lists (voice_choices.js)
SPEECH_MODELS = [
    {"engine": "chatterbox", "label": "Chatterbox", "copiesVoices": True},
    {"engine": "qwen3-tts", "label": "Qwen3-TTS", "copiesVoices": False},
    {"engine": "zonos3", "label": "ZONOS3-Mini", "copiesVoices": True},
]


def _import_program_services() -> None:
    services_path = str(repo_paths.D2V_DIR / "src")      # the program's services, imported at the first call, not at server start
    if services_path not in sys.path:
        sys.path.insert(0, services_path)


def list_stock_voices() -> dict[str, list[dict]]:
    """Give me the stock voices of every model that ships its own, by engine, each as {id, label, language}."""

    _import_program_services()
    from services import stock_voice_service

    voice_dict = {model["engine"]: stock_voice_service.list_stock_voices(engine=model["engine"]) for model in SPEECH_MODELS}

    return {engine: voice_list for engine, voice_list in voice_dict.items() if voice_list}


def list_saved_voices() -> list[dict]:
    """Give me the sounds saved on the voice server as {id, label, engines}: `clone:<name>`, its name, and the models that can
    copy it. None are listed when no server is named or it does not answer."""

    _import_program_services()
    from models.model_endpoint_errors import ModelEndpointError
    from services import model_endpoint_client

    endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not endpoint_list:
        return []
    try:
        answer = model_endpoint_client.get_json(endpoint=endpoint_list[0], path="voices")
    except ModelEndpointError:
        return []

    if not isinstance(answer, dict):
        return []

    return [{"id": voice["id"], "label": voice.get("label", voice["id"]), "engines": voice.get("engine_list", [])}
            for voice in answer.get("data", []) if voice.get("kind") == "saved" and "id" in voice]


def save_sound(name: str,
               file_name: str,
               data_base64: str) -> dict:
    """Give me the voice `clone:<name>` after the sound in `data_base64` (the upload named `file_name`) was saved on the voice
    server under `name`, as {id}; StudioHostError when no server is named or it refuses."""

    name = name.strip()
    if not name:
        raise StudioRequestError("Give the sound a name first, so you can find it again.")
    try:
        content = base64.b64decode(data_base64, validate=True)
    except (ValueError, TypeError) as error:
        raise StudioRequestError(f"The studio could not read \"{file_name}\". Choose the file again.") from error
    if len(content) > MAX_SOUND_BYTES:
        raise StudioRequestError(f"\"{file_name}\" is {len(content) // 1_000_000} MB; a sound can be at most "
                                 f"{MAX_SOUND_BYTES // 1_000_000} MB.")
    _import_program_services()
    from models.model_endpoint import MultipartFileSpec
    from models.model_endpoint_errors import ModelEndpointError
    from services import model_endpoint_client

    endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not endpoint_list:
        raise StudioHostError(NO_SPEECH_HOST_MESSAGE)
    try:
        answer = model_endpoint_client.send_multipart(endpoint=endpoint_list[0], path="voices", field_dict={"name": name},
                                                      file_dict={"file": MultipartFileSpec(file_name=file_name or "sound.wav",
                                                                                           content=content,
                                                                                           media_type="audio/wav")})
    except ModelEndpointError as refused:
        raise StudioHostError(f"The sound was not saved: {refused.detail}.") from refused

    if not isinstance(answer, dict) or "id" not in answer:
        raise StudioHostError("The voice server saved the sound but did not say which voice it is. Reload the voice list before saving again.")

    return {"id": answer["id"]}
