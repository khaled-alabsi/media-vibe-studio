"""`mvs draw LIST.json`: draw a video's list of pictures, one after the other, each from a real photo of its person, and
print the seconds each took; the model server is started first when nobody answers at its address."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Callable

import config
from cli import serve_models_command
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import drawing_list_service

DEFAULT_MODEL = "klein"                                       # FLUX.2 klein: the picture model that keeps a person from a photo
DEFAULT_SIZE = "1024x1024"                                    # a square, the shape of a strip's frame (picture protocol, part 5)
DRAW_TIMEOUT_S = 3600                                         # one drawing took up to 268 s on the owner's Mac, its first one more
SERVER_START_WAIT_S = 120                                     # how long a server started here may take to answer
SERVER_POLL_S = 2.0                                           # how often a starting server is asked whether it answers


def _start_server_process(host: str,
                          port: int,
                          log_path: Path) -> subprocess.Popen:
    """Start `mvs serve-models` on `host`:`port` as its own process, its output in `log_path`, left running after this
    command ends."""

    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log_file:
        return subprocess.Popen([sys.executable, sys.argv[0], "serve-models", "--host", host, "--port", str(port)],
                                stdout=log_file, stderr=subprocess.STDOUT, start_new_session=True)


_server_starter: Callable[[str, int, Path], subprocess.Popen] = _start_server_process
_sleeper: Callable[[float], None] = time.sleep


def set_server_starter(starter: Callable[[str, int, Path], subprocess.Popen]) -> Callable[[str, int, Path], subprocess.Popen]:
    """Replace how the model server is started (a test's stand-in); give back the one replaced."""

    global _server_starter
    replaced, _server_starter = _server_starter, starter

    return replaced


def set_sleeper(sleeper: Callable[[float], None]) -> Callable[[float], None]:
    """Replace how this command waits between two asks of a starting server (a test's stand-in); give back the old one."""

    global _sleeper
    replaced, _sleeper = _sleeper, sleeper

    return replaced


def _find_endpoint(server_url: str | None) -> ModelEndpointSpec:
    """Give me the server to draw on: `--server`, else `providers.image.url`, else `mvs serve-models`' own address."""

    url = server_url or config.settings.providers.image.url or \
        f"http://{serve_models_command.DEFAULT_HOST}:{serve_models_command.DEFAULT_PORT}/v1"

    return ModelEndpointSpec(base_url=url, api_key_env="", timeout_s=DRAW_TIMEOUT_S)


def _make_server_answer(endpoint: ModelEndpointSpec,
                        log_path: Path) -> bool:
    """Start the model server at the endpoint's address when nobody answers there, and wait until it does; does it
    answer?"""

    if drawing_list_service.is_server_up(endpoint=endpoint):
        return True
    address = urllib.parse.urlsplit(endpoint.base_url)
    print(f"nobody answers at {endpoint.base_url}: starting mvs serve-models there, its output in {log_path}")
    _server_starter(address.hostname or serve_models_command.DEFAULT_HOST,
                    address.port or serve_models_command.DEFAULT_PORT, log_path)
    waited_s = 0.0
    while waited_s < SERVER_START_WAIT_S:
        _sleeper(SERVER_POLL_S)
        waited_s += SERVER_POLL_S
        if drawing_list_service.is_server_up(endpoint=endpoint):
            return True

    return False


def add_draw_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("list_path", type=Path, help="the list of drawings: ref_dir, <look>_look sentences and jobs")
    parser.add_argument("--only", nargs="+", default=[], help="draw only these ids of the list, in the list's order")
    parser.add_argument("--suffix", default="", help="added to each file's name, so a redraw keeps the last one: --suffix=-b")
    parser.add_argument("--out", type=Path, default=None, help="the folder the pictures go in (default: drawings/ "
                                                                "beside the list)")
    parser.add_argument("--server", default=None, help="the model server's address up to /v1 (default: "
                                                       "providers.image.url, else mvs serve-models' own address)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="the picture model (default klein)")
    parser.add_argument("--size", default=DEFAULT_SIZE, help="WIDTHxHEIGHT of each picture (default 1024x1024)")


def cmd_draw(args: argparse.Namespace) -> int:
    """Draw each picture of the list and print its seconds; exit 0 when all were drawn, 1 when one failed, 2 when the
    list cannot be drawn or no server answers."""

    # 1. Read the list, and the ids asked for
    try:
        job_list = drawing_list_service.load_drawing_jobs(list_path=args.list_path)
    except (ValueError, OSError) as unusable:
        print(f"REFUSED: {unusable}")
        return 2
    unknown_id_list = sorted(set(args.only) - {job.job_id for job in job_list})
    if unknown_id_list:
        print(f"REFUSED: the list has no drawing named {', '.join(unknown_id_list)}")
        return 2
    chosen_job_list = [job for job in job_list if not args.only or job.job_id in args.only]

    # 2. A server that answers, started here when it is down
    out_dir = args.out or args.list_path.parent / "drawings"
    endpoint = _find_endpoint(server_url=args.server)
    if not _make_server_answer(endpoint=endpoint, log_path=args.list_path.parent / "model-server.log"):
        print(f"REFUSED: the model server at {endpoint.base_url} did not answer within {SERVER_START_WAIT_S} s")
        return 2

    # 3. Each picture, one after the other, with its seconds
    exit_code = 0
    for number, job in enumerate(chosen_job_list, start=1):
        picture_path = out_dir / f"{job.job_id}{args.suffix}.png"
        started = time.monotonic()
        try:
            drawing_list_service.draw_job(endpoint=endpoint, job=job, picture_path=picture_path, model_name=args.model,
                                          size=args.size)
        except ModelEndpointError as failed:
            print(f"[{number}/{len(chosen_job_list)}] {job.job_id} FAILED: {failed}", flush=True)
            exit_code = 1
            continue
        print(f"[{number}/{len(chosen_job_list)}] {job.job_id} drawn in {time.monotonic() - started:.0f} s: {picture_path}",
              flush=True)

    return exit_code
