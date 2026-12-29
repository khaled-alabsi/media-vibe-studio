"""Asks the service provider (mvs-sp) for songs and videos over HTTP. It holds no model and no state."""

from __future__ import annotations

import json
import shutil
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from song_studio_errors import ProviderAwayError
from song_studio_errors import ProviderRefusedError

MUSIC_MODEL = "ace-music-v1-flash"
VIDEO_MODEL = "song-visualizer"
MUSIC_PATH = "/v1/audio/music"
VIDEOS_PATH = "/v1/videos"
ANSWER_TIMEOUT_S = 8                                          # for a short question; the provider answers these at once
FILE_TIMEOUT_S = 300                                          # for a song or a video of some hundred megabytes on the home network


def _read_refusal(refused: urllib.error.HTTPError) -> str:
    """Give me the sentence in the provider's error answer, or its status when it holds none."""

    try:
        return str(json.loads(refused.read())["error"]["message"])
    except (ValueError, KeyError, TypeError):
        return f"the service provider answered with the status {refused.code}"


class ProviderClient:
    """One service provider at one address."""

    def __init__(self,
                 url: str) -> None:
        self.url = url.rstrip("/").removesuffix("/v1")

    def _open(self,
              method: str,
              path: str,
              body: bytes | None = None,
              content_type: str = "application/json",
              timeout: float = ANSWER_TIMEOUT_S):
        header_dict = {"Content-Type": content_type} if body is not None else {}
        request = urllib.request.Request(url=self.url + path, data=body, headers=header_dict, method=method)
        try:
            return urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as refused:
            raise ProviderRefusedError(message=_read_refusal(refused), status=refused.code) from refused
        except (urllib.error.URLError, TimeoutError, ConnectionError) as away:
            raise ProviderAwayError("The computer that makes the songs does not answer.") from away

    def _ask(self,
             method: str,
             path: str,
             **option_dict) -> dict:
        with self._open(method=method, path=path, **option_dict) as answer:
            return json.loads(answer.read())

    def read_model(self,
                   model: str) -> dict:
        """Give me what the provider says of one of its models."""

        return self._ask(method="GET", path=f"/v1/models/{model}")

    def start_song(self,
                   prompt: str,
                   lyrics: str,
                   seconds: int,
                   seed: int) -> dict:
        """Start a song and give me its job."""

        body = {"model": MUSIC_MODEL, "input": prompt, "lyrics": lyrics, "seconds": seconds, "seed": seed, "score": True, "background": True}

        return self._ask(method="POST", path=MUSIC_PATH, body=json.dumps(body).encode())

    def start_video(self,
                    song_path: Path,
                    field_dict: dict[str, str]) -> dict:
        """Start the drawing of a song's video and give me its job."""

        boundary = f"song-studio-{uuid.uuid4().hex}"
        part_list = [f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
                     for name, value in {"model": VIDEO_MODEL, **field_dict}.items()]
        part_list.append(f'--{boundary}\r\nContent-Disposition: form-data; name="audio"; filename="song{song_path.suffix}"\r\n'
                         "Content-Type: application/octet-stream\r\n\r\n".encode())
        body = b"".join(part_list) + song_path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()

        return self._ask(method="POST", path=VIDEOS_PATH, body=body, content_type=f"multipart/form-data; boundary={boundary}", timeout=FILE_TIMEOUT_S)

    def read_job(self,
                 path: str,
                 job_id: str) -> dict:
        return self._ask(method="GET", path=f"{path}/{job_id}")

    def fetch_file(self,
                   path: str,
                   job_id: str,
                   part: str,
                   file_path: Path) -> None:
        """Save a finished job's `part` (`content`, `score`) as `file_path`; a broken download leaves no file under that name."""

        unfinished_path = file_path.with_name(f"{file_path.name}.tmp")
        with self._open(method="GET", path=f"{path}/{job_id}/{part}", timeout=FILE_TIMEOUT_S) as answer, unfinished_path.open("wb") as file:
            shutil.copyfileobj(answer, file)
            expected_size = answer.headers.get("Content-Length")
        if expected_size is not None and unfinished_path.stat().st_size != int(expected_size):
            unfinished_path.unlink()
            raise ProviderAwayError("The connection broke while the file was fetched.")
        unfinished_path.replace(file_path)

    def delete_job(self,
                   path: str,
                   job_id: str) -> None:
        self._ask(method="DELETE", path=f"{path}/{job_id}")
