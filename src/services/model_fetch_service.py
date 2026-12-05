"""Fetch the files of a voice model the first time it is used: from a Hugging Face repository (with the person's token when
`HF_TOKEN` is set) or from a GitHub archive, each file with a stall limit that drops and resumes a slow connection."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from pathlib import Path

HF_TOKEN_ENV = "HF_TOKEN"                                     # the person's Hugging Face token; none: an anonymous download
HF_API_URL = "https://huggingface.co/api/models/{repository}"
HF_FILE_URL = "https://huggingface.co/{repository}/resolve/{revision}/{file_name}"
LIST_TIMEOUT_S = 60
# a connection under 1 MB a second for 2 minutes is dropped and continued where it stopped, up to 20 times
STALL_ARGUMENT_LIST = ["-C", "-", "--speed-limit", "1048576", "--speed-time", "120", "--retry", "20", "--retry-all-errors"]


class ModelFetchError(RuntimeError):
    """A model file could not be fetched; the message names the file and the address."""


def _build_header_argument_list() -> list[str]:
    token = os.environ.get(HF_TOKEN_ENV, "")
    if not token:
        return []

    return ["-H", f"Authorization: Bearer {token}"]


def fetch_file(url: str,
               target_path: Path,
               header_argument_list: list[str]) -> None:
    """Download `url` to `target_path`; the file appears under its name only once it is whole, and a half file is continued."""

    target_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = target_path.with_name(target_path.name + ".partial")
    command = ["curl", "-L", "--fail", "-sS", *STALL_ARGUMENT_LIST, *header_argument_list, "-o", str(partial_path), url]
    done = subprocess.run(args=command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ModelFetchError(f"could not fetch {target_path.name} from {url}: {done.stderr.strip() or done.returncode}")
    partial_path.replace(target_path)


def list_repository_file_names(repository: str) -> list[str]:
    """Give me the name of every file in the Hugging Face repository `repository`."""

    request = urllib.request.Request(url=HF_API_URL.format(repository=repository))
    token = os.environ.get(HF_TOKEN_ENV, "")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(url=request, timeout=LIST_TIMEOUT_S) as reply:
        sibling_list = json.loads(reply.read())["siblings"]

    return [sibling["rfilename"] for sibling in sibling_list]


def fetch_repository_files(repository: str,
                           file_name_list: list[str],
                           target_dir: Path,
                           folder_in_repository: str = "",
                           revision: str = "main") -> None:
    """Fetch each file of `file_name_list` that `target_dir` does not hold yet from the Hugging Face repository `repository`
    (its `revision`, the newest by default) into it, at the path the file has in the repository without its leading folder
    `folder_in_repository`, written with its slash (`gguf/`)."""

    header_argument_list = _build_header_argument_list()
    for file_name in file_name_list:
        target_path = target_dir / file_name.removeprefix(folder_in_repository)
        if target_path.is_file():
            continue
        fetch_file(url=HF_FILE_URL.format(repository=repository, revision=revision, file_name=file_name),
                   target_path=target_path,
                   header_argument_list=header_argument_list)


def fetch_archive(url: str,
                  target_dir: Path) -> None:
    """Fetch the .tar.gz archive at `url` and unpack it into `target_dir`, without the archive's one top folder."""

    target_dir.mkdir(parents=True, exist_ok=True)
    archive_path = target_dir.with_name(target_dir.name + ".tar.gz")
    fetch_file(url=url, target_path=archive_path, header_argument_list=[])
    done = subprocess.run(args=["tar", "-xzf", str(archive_path), "-C", str(target_dir), "--strip-components=1"],
                          capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ModelFetchError(f"could not unpack {archive_path.name}: {done.stderr.strip() or done.returncode}")
    archive_path.unlink()
