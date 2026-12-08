"""Write down a recording by asking a server: `POST /v1/audio/transcriptions` with the recording as the `file` part, the
way the known providers take it, answered with `{"text": "..."}`.

With the field `timestamp_granularities[]=word` (OpenAI's own way) the answer is the verbose JSON instead: `{"text",
"language", "duration", "words": [{"word", "start", "end"}], "segments": [{"id", "text", "start", "end"}]}`, times in
seconds from the recording's start. `get_transcription_words` asks that way; `get_transcription` stays the plain text.
"""

from __future__ import annotations

import dataclasses

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client

TRANSCRIPTION_PATH = "audio/transcriptions"
TRANSCRIPTION_MODEL = "whisper-small"                         # the model's name in the program's own server's list
WORD_GRANULARITY_FIELD = "timestamp_granularities[]"          # OpenAI's field that asks for word times
WORDS_TIMEOUT_S = 1800                                        # a 10-minute recording takes minutes on a CPU: a shorter setting is raised to this
FORMAT_LIST = ((b"\x1a\x45\xdf\xa3", 0, "webm", "audio/webm"), (b"ftyp", 4, "mp4", "audio/mp4"),
               (b"OggS", 0, "ogg", "audio/ogg"), (b"RIFF", 0, "wav", "audio/wav"))   # what a recording starts with


def _build_recording_file(audio_bytes: bytes) -> MultipartFileSpec:
    """Give me the recording as a file part named for its kind, found from its first bytes (a provider may read the kind
    from the name); a recording of a kind not known here is sent as plain bytes."""

    for start, offset, extension, media_type in FORMAT_LIST:
        if audio_bytes[offset:offset + len(start)] == start:
            return MultipartFileSpec(file_name=f"recording.{extension}", content=audio_bytes, media_type=media_type)

    return MultipartFileSpec(file_name="recording", content=audio_bytes, media_type="application/octet-stream")


def get_transcription(endpoint: ModelEndpointSpec,
                      audio_bytes: bytes,
                      language: str) -> str:
    """Give me the words the server wrote down from the recording, in one line; `language` is a code such as "en", or ""
    to let the server find it out. ModelEndpointError names the URL and the status when it cannot."""

    field_dict = {"model": endpoint.model or TRANSCRIPTION_MODEL, "response_format": "json"}
    if language:
        field_dict["language"] = language
    answer = model_endpoint_client.send_multipart(endpoint=endpoint,
                                                  path=TRANSCRIPTION_PATH,
                                                  field_dict=field_dict,
                                                  file_dict={"file": _build_recording_file(audio_bytes=audio_bytes)})
    text = answer.get("text")
    if not isinstance(text, str):
        raise ModelEndpointError(url=f"{endpoint.base_url}/{TRANSCRIPTION_PATH}", status=200,
                                 detail=f"the answer has no 'text': {str(answer)[:120]}")

    return text


def get_transcription_words(endpoint: ModelEndpointSpec,
                            audio_bytes: bytes,
                            language: str) -> dict:
    """Give me the verbose JSON the server wrote down from the recording: its `text`, and every spoken word with its `start`
    and `end` second in `words`, and the sentences Whisper cut it into in `segments`. `language` is a code such as "en", or ""
    to let the server find it out. ModelEndpointError names the URL and the status when the server cannot, or gives no word
    list."""

    field_dict = {"model": endpoint.model or TRANSCRIPTION_MODEL, "response_format": "verbose_json",
                  WORD_GRANULARITY_FIELD: "word"}
    if language:
        field_dict["language"] = language
    slow_endpoint = dataclasses.replace(endpoint, timeout_s=max(endpoint.timeout_s, WORDS_TIMEOUT_S))
    answer = model_endpoint_client.send_multipart(endpoint=slow_endpoint,
                                                  path=TRANSCRIPTION_PATH,
                                                  field_dict=field_dict,
                                                  file_dict={"file": _build_recording_file(audio_bytes=audio_bytes)})
    if not isinstance(answer.get("words"), list):
        raise ModelEndpointError(url=f"{endpoint.base_url}/{TRANSCRIPTION_PATH}", status=200,
                                 detail=f"the answer has no 'words' list: {str(answer)[:120]}")

    return answer
