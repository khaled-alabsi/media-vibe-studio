"""Draw a build's scenes on a Windows machine with a free graphics card, and keep each drawing where the next build looks for it.

A 3D scene takes about a minute of drawing for each second of video, and one build draws its scenes one after the other. Start the build
until its log says "opened N scenes before the drawing" and stop it there. Then run this once for each machine, each with scenes of its own,
and build again: the build takes every scene that was drawn elsewhere.

    .venv/bin/python scripts/draw_scenes_elsewhere.py <run folder> --host <user@address> --folder 'D:\\mvs-draw' [scene folder name ...]

The other machine needs Node.js, FFmpeg, and in `--folder` a `node_modules` with Playwright whose browser is installed. The first call sends
the downloaded surfaces and fonts and the pages' libraries too (`--with-assets`). Not for a scene drawn by Manim, a scene with a film clip or one with a screen filter.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import time
from pathlib import Path, PureWindowsPath

PROGRAM_ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "main.py").is_file())
sys.path[:0] = [str(PROGRAM_ROOT), str(PROGRAM_ROOT / "src")]

from steps import scene_build_service  # noqa: E402
from validators import scene_validator  # noqa: E402

VIDEO_FILE = "video.mp4"
WEB_TIMELINE_FILE = "web-timeline.json"          # the timeline with every event's start, which the build wrote when it opened the page
WEB_STYLE_FILE = "web-style.json"                # the look's colours, written at the same moment
PAGE_FOLDER = "renderer_web"
ASSET_FOLDER_LIST = ["assets/fonts", "assets/downloaded/fonts", "assets/downloaded/highway", "assets/downloaded/poker", "assets/downloaded/windows"]
PAGE_FILE_TYPES = {".html", ".js", ".mjs"}
LIBRARY_PATTERN = re.compile(r"node_modules/(?:@[\w.-]+/)?[\w.-]+")
JOBS_FOLDER = "jobs"                            # on the other machine: one folder for each scene
MOST_PATH_LETTERS = 1024                         # a longer text is words, never a file's path


def replace_local_files(value: object,
                        remote_folder: PureWindowsPath,
                        file_dict: dict[str, Path]) -> object:
    """Give me the timeline with every file of this machine named by its place on the other one; `file_dict` gets each file to send,
    under the name it has there."""

    if isinstance(value, dict):
        return {key: replace_local_files(value=part, remote_folder=remote_folder, file_dict=file_dict) for key, part in value.items()}
    if isinstance(value, list):
        return [replace_local_files(value=part, remote_folder=remote_folder, file_dict=file_dict) for part in value]
    if isinstance(value, str) and len(value) < MOST_PATH_LETTERS and os.path.isabs(value) and os.path.isfile(value):
        path = Path(value)
        name = hashlib.sha256(path.read_bytes()).hexdigest()[:24] + path.suffix
        file_dict[name] = path

        return str(remote_folder / name)

    return value


def _add_text(archive: tarfile.TarFile,
              name: str,
              text: str) -> None:
    content = text.encode("utf-8")
    entry = tarfile.TarInfo(name)
    entry.size = len(content)
    entry.mtime = int(time.time())
    archive.addfile(entry, io.BytesIO(content))


def _leave_out_caches(entry: tarfile.TarInfo) -> tarfile.TarInfo | None:
    return None if "__pycache__" in entry.name or ".DS_Store" in entry.name else entry


def _send(ssh_command: list[str],
          folder: PureWindowsPath,
          archive_bytes: bytes) -> None:
    subprocess.run([*ssh_command, f'if not exist "{folder}" mkdir "{folder}"'], check=True)
    subprocess.run([*ssh_command, f'cd /d "{folder}" && tar -xf -'], input=archive_bytes, check=True)


def list_page_libraries() -> list[str]:
    """Give me the folder of every library a page of the program loads, such as `node_modules/gsap`."""

    page_list = [path for path in (PROGRAM_ROOT / PAGE_FOLDER).rglob("*") if path.suffix in PAGE_FILE_TYPES]
    name_set = {name for page in page_list for name in LIBRARY_PATTERN.findall(page.read_text(encoding="utf-8"))}

    return sorted(name for name in name_set if (PROGRAM_ROOT / name).is_dir())


def _pack_program(is_with_assets: bool) -> bytes:
    """Give me the web pages, and the surfaces, fonts and libraries they load when asked, as one archive."""

    folder_list = [PAGE_FOLDER, *([*ASSET_FOLDER_LIST, *list_page_libraries()] if is_with_assets else [])]
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for folder in folder_list:
            archive.add(name=PROGRAM_ROOT / folder, arcname=folder, filter=_leave_out_caches)

    return buffer.getvalue()


def _pack_scene(scene_dir: Path,
                remote_scene: PureWindowsPath) -> bytes:
    """Give me the scene's timeline, look and pictures as one archive that unpacks into its folder of the other machine."""

    timeline = json.loads((scene_dir / WEB_TIMELINE_FILE).read_text(encoding="utf-8"))
    timeline.pop("openOnly", None)
    file_dict: dict[str, Path] = {}
    timeline = replace_local_files(value=timeline, remote_folder=remote_scene, file_dict=file_dict)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        _add_text(archive=archive, name=WEB_TIMELINE_FILE, text=json.dumps(timeline))
        _add_text(archive=archive, name=WEB_STYLE_FILE, text=(scene_dir / WEB_STYLE_FILE).read_text(encoding="utf-8"))
        for name, path in file_dict.items():
            archive.add(name=path, arcname=name)

    return buffer.getvalue()


def _keep_drawing(target: Path,
                  archive_bytes: bytes,
                  build_name: str) -> None:
    """Write the drawing that came back under the place the next build looks at, the video last, so half a drawing is never taken for one."""

    with tarfile.open(fileobj=io.BytesIO(archive_bytes)) as archive:
        content_dict = {name: archive.extractfile(name).read() for name in (scene_validator.LAYOUT_REPORT_FILE, VIDEO_FILE)}
    target.mkdir(parents=True, exist_ok=True)
    (target / scene_build_service.MADE_IN_FILE).write_text(build_name, encoding="utf-8")
    (target / scene_validator.LAYOUT_REPORT_FILE).write_bytes(content_dict[scene_validator.LAYOUT_REPORT_FILE])
    (target / VIDEO_FILE).write_bytes(content_dict[VIDEO_FILE])


def _draw_scene(scene_dir: Path,
                ssh_command: list[str],
                folder: PureWindowsPath,
                args: argparse.Namespace) -> bool:
    """Draw one scene on the other machine and keep its drawing here; give me whether it worked."""

    timeline = json.loads((scene_dir / scene_build_service.OPEN_TIMELINE_FILE).read_text(encoding="utf-8"))
    timeline.pop("openOnly", None)
    target = scene_build_service.find_drawing_folder(timeline)
    if (target / VIDEO_FILE).is_file():
        print(f"{scene_dir.name}: drawn already", flush=True)

        return True
    if timeline.get("screenFilter"):
        print(f"{scene_dir.name}: has a screen filter, which only the build itself lays over it", flush=True)

        return False
    remote_scene = folder / JOBS_FOLDER / f"{scene_dir.parent.parent.parent.parent.name}-{scene_dir.name}"
    _send(ssh_command=ssh_command,
          folder=remote_scene,
          archive_bytes=_pack_scene(scene_dir=scene_dir, remote_scene=remote_scene))
    print(f"{scene_dir.name}: drawing {timeline['duration']:.1f} s of video", flush=True)
    started = time.monotonic()
    path_part = f'set "PATH={args.tools};%PATH%" && ' if args.tools else ""
    drawn = subprocess.run([*ssh_command, f'cd /d "{folder}" && {path_part}"{args.node}" {PAGE_FOLDER}\\render_web_clip.mjs '
                                          f'--timeline "{remote_scene / WEB_TIMELINE_FILE}" --style-file "{remote_scene / WEB_STYLE_FILE}" '
                                          f'--output-dir "{remote_scene}" 2>&1'],
                           stdout=subprocess.PIPE, encoding="utf-8", errors="replace", check=False)
    if drawn.returncode != 0:
        print(f"{scene_dir.name}: FAILED\n{drawn.stdout[-3000:]}", flush=True)

        return False
    fetched = subprocess.run([*ssh_command, f'cd /d "{remote_scene}" && tar -cf - {scene_validator.LAYOUT_REPORT_FILE} {VIDEO_FILE}'],
                             stdout=subprocess.PIPE, check=True)
    _keep_drawing(target=target, archive_bytes=fetched.stdout, build_name=scene_dir.parent.parent.name)
    print(f"{scene_dir.name}: kept in {target.name} after {time.monotonic() - started:.0f} s", flush=True)

    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_folder", type=Path, help="the build's folder, such as output/<project>/full/video-1")
    parser.add_argument("scenes", nargs="*", help="folder names under 05_scenes/; all of them when left out")
    parser.add_argument("--host", required=True, help="user@address, or a name of the SSH settings")
    parser.add_argument("--ssh-options", default="", help="options of the ssh call, in one text")
    parser.add_argument("--folder", required=True, type=PureWindowsPath, help="the folder on the other machine")
    parser.add_argument("--node", default="node", help="Node.js on the other machine")
    parser.add_argument("--tools", default="", help="a folder with FFmpeg to add to the other machine's PATH")
    parser.add_argument("--with-assets", dest="is_with_assets", action="store_true", help="send the surfaces, fonts and libraries too")
    args = parser.parse_args()

    ssh_command = ["ssh", *shlex.split(args.ssh_options), args.host]
    scenes_dir = args.run_folder / "05_scenes"
    scene_name_list = args.scenes or sorted(path.parent.name for path in scenes_dir.glob(f"*/{scene_build_service.OPEN_TIMELINE_FILE}"))
    _send(ssh_command=ssh_command,
          folder=args.folder,
          archive_bytes=_pack_program(is_with_assets=args.is_with_assets))
    failed_list = [name for name in scene_name_list
                   if not _draw_scene(scene_dir=scenes_dir / name, ssh_command=ssh_command, folder=args.folder, args=args)]
    if failed_list:
        print(f"not drawn: {', '.join(failed_list)}")

    return 1 if failed_list else 0


if __name__ == "__main__":
    sys.exit(main())
