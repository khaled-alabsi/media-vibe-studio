"""Redraw a picture as an SVG drawing with Unlimited SVG (Baidu, MIT; the 8-bit MLX copy `Xylolabs/Unlimited-SVG-MLX-8bit`):
the drawing comes in named parts (a jaw, teeth, arms, hair) that a video can animate one by one, and a document page
keeps its lines as real text. It is the host side of `POST /v1/images/svg`, run by `mvs serve-models` on a Mac, where
Apple's MLX runs it; in bench-lab's open models trial a picture took 71 to 144 s, load included.

The model's own script (`unlimited_svg_mlx.py`, installed with its weights) draws, in a process of its own, so its
memory is freed when the drawing is done. Two settings come from the trial: temperature 0.3 (at 0 it repeated itself to
the 30,000-token limit and closed no drawing) and MLX's buffer cache capped at 512 MB (uncapped, it grew past 11 GB).
`mvs setup-model-server` fetches the files into the models folder, and nothing is downloaded when a picture comes.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from models.server_model_errors import SvgNotMadeError
from models.server_model_spec import ServerModelSpec
from services import background_removal_service  # imports config, which points the Hugging Face cache at the models folder

__all__ = ["UNLIMITED_SVG_MODEL", "draw_svg"]

UNLIMITED_SVG_MODEL = ServerModelSpec(kind="svg-drawing", name="unlimited-svg", repository="Xylolabs/Unlimited-SVG-MLX-8bit",
                                      file_patterns=("*.json", "*.jinja", "*.safetensors", "unlimited_svg_mlx.py"),
                                      does="Redraws a picture as an SVG drawing in named parts a video can animate; "
                                           "1 to 2.5 minutes a picture on the owner's Mac, Apple's MLX only",
                                      full_name="Unlimited-SVG (8-bit copy for Apple's MLX)",
                                      maker="Baidu; MLX copy by Xylolabs", licence="MIT")
SCRIPT_NAME = "unlimited_svg_mlx.py"
TEMPERATURE = 0.3
# the largest whole drawing of the trial was 36.5 KB; a drawing that repeats itself runs to this limit and never closes,
# and the script's own 30,000 took 410 s to give up
MAX_TOKENS = 16000
ATTEMPT_COUNT = 2                             # a drawing comes out differently each time: an unfinished one is drawn again
TIMEOUT_S = 600                               # the slowest picture of the trial took 247 s
# runs the model's script unchanged after capping MLX's buffer cache: `python -c <this> <script> <its arguments>`
CACHE_CAPPED_RUNNER = ("import runpy, sys; import mlx.core as mx; mx.set_cache_limit(512 * 1024 * 1024); "
                       "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")


def _find_model_folder() -> Path:
    # host side only: the package comes with the model server's requirements
    huggingface_hub = importlib.import_module("huggingface_hub")

    return Path(huggingface_hub.snapshot_download(UNLIMITED_SVG_MODEL.repository,
                                                  allow_patterns=list(UNLIMITED_SVG_MODEL.file_patterns),
                                                  local_files_only=True))


def _run_drawing_script(picture_path: Path,
                        svg_path: Path) -> None:
    """Run the model's own script on the picture, writing its drawing to `svg_path`; SvgNotMadeError when it ends with
    an error or runs out of time."""

    folder = _find_model_folder()
    try:
        finished = subprocess.run([sys.executable, "-c", CACHE_CAPPED_RUNNER, str(folder / SCRIPT_NAME), str(picture_path),
                                   "--model", str(folder), "--out", str(svg_path), "--temperature", str(TEMPERATURE),
                                   "--max-tokens", str(MAX_TOKENS)],
                                  capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired as late:
        raise SvgNotMadeError(f"Unlimited SVG drew for more than {TIMEOUT_S} s and was stopped") from late
    if finished.returncode != 0:
        last_line = (finished.stderr or finished.stdout).strip().splitlines()[-1:] or ["no output"]
        raise SvgNotMadeError(f"Unlimited SVG ended with code {finished.returncode}: {last_line[0]}")


def _draw_once(picture_path: Path,
               svg_path: Path) -> str:
    _run_drawing_script(picture_path=picture_path, svg_path=svg_path)
    if not svg_path.is_file():
        raise SvgNotMadeError("Unlimited SVG ended and wrote no drawing")
    svg_text = svg_path.read_text(encoding="utf-8")
    try:
        ElementTree.fromstring(svg_text)
    except ElementTree.ParseError as cut_off:
        # at temperature 0 the trial's drawing repeated itself to the token limit and never closed
        raise SvgNotMadeError(f"Unlimited SVG wrote a drawing that is not a whole SVG ({cut_off})") from cut_off

    return svg_text


def draw_svg(picture_bytes: bytes) -> str:
    """Give me the picture redrawn as an SVG drawing, its whole text; ValueError saying so when the bytes are no picture,
    SvgNotMadeError naming the last attempt's fault when no attempt of `ATTEMPT_COUNT` gives a whole drawing."""

    picture = background_removal_service.read_picture(picture_bytes=picture_bytes)
    with tempfile.TemporaryDirectory() as work_folder:
        picture_path = Path(work_folder) / "picture.png"
        picture.save(picture_path)
        for attempt in range(1, ATTEMPT_COUNT + 1):
            svg_path = Path(work_folder) / f"drawing-{attempt}.svg"
            try:
                return _draw_once(picture_path=picture_path, svg_path=svg_path)
            except SvgNotMadeError as unfinished:
                if attempt == ATTEMPT_COUNT:
                    raise SvgNotMadeError(f"{unfinished} (tried {ATTEMPT_COUNT} times)") from unfinished
                print(f"note: Unlimited SVG's drawing {attempt} was not made ({unfinished}); drawing it again",
                      file=sys.stderr, flush=True)

    raise AssertionError("unreachable: the last attempt returns or raises")
