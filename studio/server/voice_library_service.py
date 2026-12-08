"""The speech models and voices the studio's voice menu offers, and the sounds a person uploaded to copy a voice from.

The stock voices of each model are listed in the program's own file (`assets/voices/stock-voices.json`). The uploaded sounds
are kept by the computer that runs the voice server (`mvs serve-models`, the host `providers.speech.url` names), in one local
folder git ignores, so the same sound is never uploaded twice: the studio lists them from the server and passes an upload on to
it. A server that does not answer lists no saved sounds; it is not an error of the page."""

from __future__ import annotations

import base64
import sys
import tempfile
from pathlib import Path

import maker_service
import repo_paths
from studio_errors import StudioHostError, StudioRequestError

MAX_SOUND_BYTES = 30_000_000                              # a sound to copy a voice from is a few seconds; 30 MB is a long recording
MAX_RECORDING_BYTES = 300_000_000                         # a recording the page uploads to copy a voice from; only its cleanest seconds go on to the voice server
NO_SPEECH_HOST_MESSAGE = ("No voice server is set, so a sound cannot be saved. Ask whoever runs the studio to connect one "
                          "(the setting `providers.speech.url`).")
NO_VOICE_MAKER_MESSAGE = ("No voice server is set, so a voice cannot be made. Ask whoever runs the studio to connect one "
                          "(the setting `providers.speech.url`).")
VELVET_NOT_INSTALLED_MESSAGE = ("VelvetVoice is not installed on the voice server, so it cannot make a voice. Ask whoever runs "
                                "the voice server to install it.")
SAMPLE_SENTENCE = "Hello, this is how the new voice sounds."   # what a voice made from words says once, so the person hears it
HTTP_MODEL_NOT_INSTALLED = 503                             # the voice server's answer when the model that makes the voice is not installed

# the models that speak in the voice menu: [the engine a project's voice names in front of its voice, the words the menu shows,
# whether the model can copy a voice from a sound, whether it can make a new voice from a sentence describing it]; Kokoro and
# the models with no voice list of their own are not here, since their voices are the page's own lists (voice_choices.js)
SPEECH_MODELS = [
    {"engine": "chatterbox", "label": "Chatterbox", "copiesVoices": True, "describesVoices": False},
    {"engine": "qwen3-tts", "label": "Qwen3-TTS", "copiesVoices": False, "describesVoices": False},
    {"engine": "velvet", "label": "VelvetVoice", "copiesVoices": True, "describesVoices": True},
    {"engine": "zonos3", "label": "ZONOS3-Mini", "copiesVoices": True, "describesVoices": False},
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


def describe_voice(name: str,
                   description: str) -> dict:
    """Give me the voice `clone:<name>` that VelvetVoice made on the voice server from the sentence `description` ("a calm older
    man, slow and warm"), as {id}; it takes about 2 minutes and the server keeps it with the saved sounds. StudioHostError when
    no server is named, VelvetVoice is not installed there, or it refuses."""

    name = name.strip()
    description = description.strip()
    if not name:
        raise StudioRequestError("Give the voice a name first, so you can find it again.")
    if not description:
        raise StudioRequestError("Describe the voice in a sentence first, for example \"a calm older man, slow and warm\".")
    _import_program_services()
    from models.model_endpoint_errors import ModelEndpointError
    from services import model_endpoint_client

    endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not endpoint_list:
        raise StudioHostError(NO_VOICE_MAKER_MESSAGE)
    try:
        answer = model_endpoint_client.send_multipart(endpoint=endpoint_list[0], path="voices",
                                                      field_dict={"name": name, "description": description}, file_dict={})
    except ModelEndpointError as refused:
        if refused.status == HTTP_MODEL_NOT_INSTALLED:
            raise StudioHostError(VELVET_NOT_INSTALLED_MESSAGE) from refused
        raise StudioHostError(f"The voice was not made: {refused.detail}.") from refused

    if not isinstance(answer, dict) or "id" not in answer:
        raise StudioHostError("The voice server made the voice but did not say which voice it is. Reload the voice list before making it again.")

    return {"id": answer["id"]}


def describe_voice_with_sample(project_dir: Path,
                               name: str,
                               description: str) -> dict:
    """Give me the voice `describe_voice` made, with a sample of it spoken once into the project's media folder:
    {id, sample: {url, seconds} or None, sampleProblem}. A sample that cannot be spoken leaves the voice made and kept, and
    says why in `sampleProblem`."""

    _import_program_services()
    from models.model_endpoint_errors import ModelEndpointError

    made = describe_voice(name=name, description=description)
    try:
        spoken = maker_service.make_voice(project_dir=project_dir, text=SAMPLE_SENTENCE, face="", voice=f"velvet:{made['id']}",
                                          language="en")
    except (StudioHostError, ModelEndpointError) as unspoken:   # the voice is made and saved; only hearing it failed, and the page says why
        reason = unspoken.detail if isinstance(unspoken, ModelEndpointError) else str(unspoken)

        return {"id": made["id"], "sample": None,
                "sampleProblem": f"The voice was made and kept, but its sample could not be spoken: {reason}"}

    return {"id": made["id"], "sample": {"url": spoken["url"], "seconds": spoken["seconds"]}, "sampleProblem": ""}


def save_voice_from_recording(name: str,
                              recording_path: str = "",
                              file_name: str = "",
                              data_base64: str = "",
                              target_seconds: float | None = None) -> dict:
    """Give me the voice `clone:<name>` made of the cleanest seconds of a long recording of one voice (about 10, or
    `target_seconds`), saved on the voice server, as {id, seconds, speechSeconds, taken: [{start, end}], recording}: the recording
    is the file `recording_path` on this computer, or the upload `data_base64` named `file_name`. StudioRequestError when the
    recording is missing, is not sound or holds too little speech; StudioHostError when no server is named or it refuses."""

    name = name.strip()
    if not name:
        raise StudioRequestError("Give the voice a name first, so you can find it again.")
    if not recording_path.strip() and not data_base64:
        raise StudioRequestError("Choose a recording first: a sound file of your voice, as long as you like.")
    upload_bytes = b""
    if not recording_path.strip():
        try:
            upload_bytes = base64.b64decode(data_base64, validate=True)
        except (ValueError, TypeError) as error:
            raise StudioRequestError(f"The studio could not read \"{file_name}\". Choose the file again.") from error
        if len(upload_bytes) > MAX_RECORDING_BYTES:
            raise StudioRequestError(f"\"{file_name}\" is {len(upload_bytes) // 1_000_000} MB; a recording can be at most "
                                     f"{MAX_RECORDING_BYTES // 1_000_000} MB.")
    _import_program_services()
    from models.voice_sample_errors import VoiceSampleError
    from services import voice_sample_service

    with tempfile.TemporaryDirectory() as folder:
        if recording_path.strip():
            recording = Path(recording_path.strip()).expanduser()
        else:
            recording = Path(folder) / (Path(file_name).name or "recording.wav")
            recording.write_bytes(upload_bytes)
        try:
            result = voice_sample_service.make_voice_sample(recording=recording,
                                                            target_seconds=target_seconds or voice_sample_service.TARGET_SECONDS)
        except VoiceSampleError as refused:
            raise StudioRequestError(str(refused)) from refused
        saved = save_sound(name=name, file_name="sample.wav",
                           data_base64=base64.b64encode(voice_sample_service.build_sample_wav(result=result)).decode("ascii"))

    return {"id": saved["id"], "seconds": round(result.seconds, 2), "speechSeconds": round(result.speech_seconds, 1),
            "taken": [{"start": round(start, 2), "end": round(end, 2)} for start, end in result.stretch_list],
            "recording": recording.name}
