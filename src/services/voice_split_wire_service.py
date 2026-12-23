"""Split a song's voice from its music by asking a server: `POST /v1/audio/separations` carries the song as the `file` part and
the part wanted as the `stem` field, and answers that part as a WAV. The server is `providers.voice_split.url`."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.server_model_spec import ServerModelSpec
from services import model_endpoint_client

__all__ = ["DEMUCS_MODEL", "split_voice"]

VOICE_SPLIT_KIND = "voice_split"                              # the kind of `providers.voice_split`
SEPARATIONS_PATH = "audio/separations"                        # where a model server is asked, under its `/v1`
VOCALS = "vocals"                                             # the part that holds the singing voice
DEMUCS_MODEL = ServerModelSpec(                               # the model mvs-sp splits with, as the studio shows it
    kind="audio-separation", name="htdemucs", repository="", file_patterns=(),
    does="Splits a song into its voice, drums, bass and the rest, on the processor; a 3-minute song takes under 2 minutes",
    full_name="Hybrid Transformer Demucs (htdemucs)", maker="Meta (Facebook Research)", licence="MIT")


def split_voice(song_path: Path,
                part_path: Path,
                stem: str = VOCALS) -> None:
    """Write the part `stem` of the song at `song_path` to `part_path` as a WAV, split on the server `providers.voice_split.url`
    names; ModelEndpointError saying so when no server is named, or naming the URL and the reason the server gave."""

    endpoint_list = model_endpoint_client.find_endpoints(kind=VOICE_SPLIT_KIND)
    if not endpoint_list:
        raise ModelEndpointError(url="", status=None,
                                 detail=model_endpoint_client.describe_missing_url(kind=VOICE_SPLIT_KIND))
    media_type = mimetypes.guess_type(song_path.name)[0] or "application/octet-stream"
    song = MultipartFileSpec(file_name=song_path.name, content=song_path.read_bytes(), media_type=media_type)
    part_bytes = model_endpoint_client.send_multipart_for_bytes(endpoint=endpoint_list[0], path=SEPARATIONS_PATH,
                                                                field_dict={"stem": stem}, file_dict={"file": song})
    part_path.parent.mkdir(parents=True, exist_ok=True)
    part_path.write_bytes(part_bytes)
