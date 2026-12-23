"""Turn recorded sound into text through the model server `providers.transcription.url` names.

`transcribe_audio` is push to talk: the sound the page recorded, as one line of text. `transcribe_words` gives word times too:
the verbose JSON (`text`, `language`, `duration`, `words: [{word, start, end}]`, `segments`), for a long recording (up to
`MAX_WORDS_AUDIO_BYTES`) such as a game recording's voice, never for push to talk."""

from __future__ import annotations

from models.model_endpoint_errors import ModelEndpointError
from models.transcription_errors import TranscriptionHostError
from models.transcription_errors import TranscriptionRefusedError
from services import model_endpoint_client
from services import transcription_wire_service

LANGUAGE_CODES = ("en", "de", "tr")                       # the languages the studio's projects have; any other value means "find out"
MAX_AUDIO_BYTES = 20 * 1024 * 1024                        # a recording of a few minutes; larger is refused before it is sent
MAX_WORDS_AUDIO_BYTES = 256 * 1024 * 1024                 # a recording to write down with word times: 2 hours at 16 kHz mono, 22 minutes of a 48 kHz stereo file


def _check_recording(audio_bytes: bytes,
                     max_bytes: int = MAX_AUDIO_BYTES) -> None:
    if not audio_bytes:
        raise TranscriptionRefusedError("The recording is empty. Hold the microphone button while you speak, then let go.")
    if len(audio_bytes) > max_bytes and max_bytes == MAX_AUDIO_BYTES:
        raise TranscriptionRefusedError("The recording is too long to write down. Speak for a minute or two at a time.")
    if len(audio_bytes) > max_bytes:
        raise TranscriptionRefusedError(f"The recording is too long to write down with word times "
                                        f"({len(audio_bytes) // 1_000_000} MB; "
                                        f"at most {max_bytes // 1_000_000} MB). Send it as 16 kHz mono sound, or in parts.")


def transcribe_audio(audio_bytes: bytes,
                     language: str) -> str:
    """Give me the words spoken in a recording the browser made, in one line of text; `language` is "en", "de" or "tr", and
    anything else lets the model find the language out. The server of `providers.transcription.url` writes it down;
    TranscriptionHostError naming that setting when none is named."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="transcription")
    if not endpoint_list:
        raise TranscriptionHostError(f"Push to talk cannot write the recording down: "
                                     f"{model_endpoint_client.describe_missing_url(kind='transcription')}.")
    _check_recording(audio_bytes=audio_bytes)
    try:
        return transcription_wire_service.get_transcription(endpoint=endpoint_list[0],
                                                            audio_bytes=audio_bytes,
                                                            language=language if language in LANGUAGE_CODES else "")
    except ModelEndpointError as failed:
        raise TranscriptionHostError(f"The voice-to-text server did not write the recording down: {failed}") from failed


def transcribe_words(audio_bytes: bytes,
                     language: str) -> dict:
    """Give me the verbose JSON of a recording: `text`, `language`, `duration`, every word with its `start` and `end` second
    in `words` and the sentences in `segments`. The server of `providers.transcription.url` writes it down (the recording is
    sent as it is: the caller converts a long one to 16 kHz mono first); TranscriptionHostError naming that setting when none is
    named."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="transcription")
    if not endpoint_list:
        raise TranscriptionHostError(f"The recording's words cannot be written down: "
                                     f"{model_endpoint_client.describe_missing_url(kind='transcription')}.")
    _check_recording(audio_bytes=audio_bytes, max_bytes=MAX_WORDS_AUDIO_BYTES)
    try:
        return transcription_wire_service.get_transcription_words(endpoint=endpoint_list[0], audio_bytes=audio_bytes,
                                                                  language=language if language in LANGUAGE_CODES else "")
    except ModelEndpointError as failed:
        raise TranscriptionHostError(f"The voice-to-text server did not write the recording down: {failed}") from failed
