"""Draw a picture on another machine of the owner's network when no image model can draw it on this one: the words and
the description the picture writer and critic agreed go over SSH to that machine's d2v, its `main.py draw-picture`
draws the picture by the same code a run uses there, and the PNG is copied back into this machine's picture cache under
the name that machine gave it. Nothing else is copied; the SSH part is `machine_host_service`.

The machines are `image.hosts` in `playbook.local.json`, tried in order. A machine may unload the language model its
LM Studio holds for the drawing only when this machine's workers call that LM Studio (the model is then this program's,
and its workers wait while the picture is drawn); `draw-picture` there still leaves it loaded while it is in use.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import config
from models.image_generation_errors import PictureHostError
from models.image_model_spec import GeneratedPictureResult
from services import machine_host_service

__all__ = ["RESULT_PREFIX", "draw_picture_on_hosts"]

DRAW_TIMEOUT_S = 1800                            # a picture (mflux: up to 600 s) and the host's model loaded again (900 s)
COPY_TIMEOUT_S = 120                             # one PNG over the home network
RESULT_PREFIX = "picture: "                      # draw-picture's last line: what it made, as JSON


def _draw_on_host(host: config.ImageHostSettings,
                  words: str,
                  kind: str,
                  description: str,
                  cache_dir: Path) -> GeneratedPictureResult:
    """Give me the picture `host` drew, copied into `cache_dir`; PictureHostError saying why it did not."""

    argument_list = ["draw-picture", "--words", words, "--kind", kind, "--description", description]
    if machine_host_service.does_program_use_host_models(host):
        argument_list.append("--free-gpu")
    try:
        finished = machine_host_service.run_main_command(host=host,
                                                         argument_list=argument_list,
                                                         timeout_s=DRAW_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PictureHostError(detail=f"no answer in {DRAW_TIMEOUT_S} s") from None
    result_lines = [line for line in (finished.stdout or "").splitlines() if line.startswith(RESULT_PREFIX)]
    if finished.returncode != 0 or not result_lines:
        raise PictureHostError(detail=machine_host_service.find_reason(finished))
    made = json.loads(result_lines[-1][len(RESULT_PREFIX):])

    # 2. the PNG comes back under the name the host gave it: the same words, description and model give the same name
    #    here, so the next picture of them is served from this machine's cache
    cache_dir.mkdir(parents=True, exist_ok=True)
    local_path = cache_dir / Path(made["path"]).name
    try:
        copied = machine_host_service.copy_from_host(host=host,
                                                     remote_path=made["path"],
                                                     local_path=local_path,
                                                     timeout_s=COPY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PictureHostError(detail=f"the picture was not copied back in {COPY_TIMEOUT_S} s") from None
    if copied.returncode != 0 or not local_path.is_file():
        raise PictureHostError(detail=f"the picture was not copied back: {machine_host_service.find_reason(copied)}")

    return GeneratedPictureResult(path=str(local_path), credit=made["credit"])


def draw_picture_on_hosts(words: str,
                          kind: str,
                          description: str,
                          cache_dir: Path) -> GeneratedPictureResult:
    """Give me the picture of `words` (`kind` scene or cutout, drawn as `description` says) made by the first machine of
    `image.hosts` that can draw it now, copied into `cache_dir`; PictureHostError naming each machine's reason when
    none can."""

    reason_list = []
    for host in config.settings.image.hosts:
        print(f"  {kind}: {words} (on {host.ssh})", flush=True)
        started = time.monotonic()
        try:
            made = _draw_on_host(host=host, words=words, kind=kind, description=description, cache_dir=cache_dir)
        except PictureHostError as failed:
            print(f"    not drawn there in {time.monotonic() - started:.1f} s: {failed.detail}", flush=True)
            reason_list.append(f"{host.ssh}: {failed.detail}")
            continue
        print(f"    made in {time.monotonic() - started:.1f} s on {host.ssh}", flush=True)

        return made

    raise PictureHostError(detail="; ".join(reason_list) or "no picture host is set")
