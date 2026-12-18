"""The singer's clips, made by Vidu S3 Avatar on a model server (`providers.presenter.urls`, the model `vidu-s3-avatar`): her
singing the song's voice, and her listening with her mouth closed over a silent voice. The first is the clip every scene
shows small behind its glass; the second is what `singer_mouth_service` lays over every silent stretch of the voice.

Vidu S3's licence bans any use in the European Union, the United Kingdom, the United States and South Korea without a written
authorization: `VIDU_CONDITIONS` says it in the words of its record, and a clip that is published needs the licence read
first."""

from __future__ import annotations

import dataclasses
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client
from services import presenter_wire_service
from services import vidu_avatar_service

__all__ = ["LISTEN_PROMPT", "SING_PROMPT", "SINGING_MODEL", "VIDU_CONDITIONS", "make_listening_clip", "make_singing_clip"]

SINGING_MODEL = vidu_avatar_service.VIDU_AVATAR_MODEL.name
VIDU_CONDITIONS = vidu_avatar_service.VIDU_AVATAR_CONDITIONS
SING_PROMPT = "She sings into the camera with feeling, her mouth following the song, with small natural head moves."
LISTEN_PROMPT = "She listens to the music with her mouth closed, small natural head moves and blinks, calm."
SILENCE_RATE = 16000                                          # the silent voice's sample rate


def _make_clip(face_path: Path,
               voice_path: Path,
               clip_path: Path,
               prompt: str) -> None:
    """Make the clip on the first server of `providers.presenter.urls` that makes it with Vidu S3 Avatar; ModelEndpointError
    naming every server's reason when none does, or saying that no server is named."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="presenter")
    if not endpoint_list:
        raise ModelEndpointError(url="", status=None, detail=model_endpoint_client.describe_missing_url(kind="presenter"))
    reason_list = []
    for endpoint in endpoint_list:
        try:
            presenter_wire_service.make_clip_through_server(endpoint=dataclasses.replace(endpoint, model=SINGING_MODEL),
                                                            face_path=face_path, audio_path=voice_path, clip_path=clip_path,
                                                            prompt=prompt)
        except ModelEndpointError as failed:
            reason_list.append(str(failed))
            continue
        return
    raise ModelEndpointError(url="", status=None, detail="; ".join(reason_list))


def make_singing_clip(face_path: Path,
                      voice_path: Path,
                      clip_path: Path) -> None:
    """Make the singer's face at `face_path` sing the voice at `voice_path` (the song's voice alone, as a WAV) into
    `clip_path`, as long as the voice lasts."""

    _make_clip(face_path=face_path, voice_path=voice_path, clip_path=clip_path, prompt=SING_PROMPT)


def make_listening_clip(face_path: Path,
                        clip_path: Path,
                        seconds: float) -> None:
    """Make the singer's face at `face_path` listen with her mouth closed for `seconds` into `clip_path`: the same face over
    a silent voice."""

    with tempfile.TemporaryDirectory(prefix="mvs-silence-") as work_name:
        silence_path = Path(work_name) / "silence.wav"
        soundfile.write(silence_path, np.zeros(int(seconds * SILENCE_RATE), dtype=np.float32), SILENCE_RATE)
        _make_clip(face_path=face_path, voice_path=silence_path, clip_path=clip_path, prompt=LISTEN_PROMPT)
