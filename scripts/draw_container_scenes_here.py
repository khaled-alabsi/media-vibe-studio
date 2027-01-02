"""Draw the 3D scenes of a build that runs in a container on another machine (`build_in_container.sh`) with this machine's graphics card.

Without a graphics card a 3D scene takes a minute or more of drawing for each second of video. Start the build, and run this once its log
says "opened N scenes before the drawing": the build takes each scene that is drawn here by the time it comes to it. A scene the build drew
too slowly and refused is taken by the same build command given again.

    .venv/bin/python scripts/draw_container_scenes_here.py <user@address> <folder there> <project name> <video number> [scene folder name ...]

With no scene named it draws every scene whose tool needs a graphics card. `MVS_SSH_KEY` names the SSH key's file.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath

PROGRAM_ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "main.py").is_file())
sys.path[:0] = [str(PROGRAM_ROOT), str(PROGRAM_ROOT / "src")]

from services import scene_render_service  # noqa: E402
from steps import scene_build_service  # noqa: E402
from validators import scene_validator  # noqa: E402

CONTAINER_ROOT = PurePosixPath("/app")           # where the container of `build_in_container.sh` holds the program
CONTAINER_IMAGE = "mvs-tools"                    # its tools; its files there belong to the container, so they are read and written through it
BUILD_FOLDERS = ("output", ".cache")             # the build's own files (its pictures, the people it cut out of them): only the other machine has them
OUTPUT_FOLDER = BUILD_FOLDERS[0]
VIDEO_FILE = "video.mp4"
TIMELINE_FILE = "timeline.json"
NEW_DRAWING_ENDING = ".new"                      # a drawing on its way there has another name until it is whole
SPARE_ROOM_MB = 300                              # with less free here no scene is started: the build draws it itself


def list_build_files(value: object) -> list[str]:
    """Give me every file of the build that a timeline names, by its path in the container."""

    if isinstance(value, dict):
        return [path for part in value.values() for path in list_build_files(part)]
    if isinstance(value, list):
        return [path for part in value for path in list_build_files(part)]
    is_build_file = isinstance(value, str) and any(value.startswith(f"{CONTAINER_ROOT / folder}/") for folder in BUILD_FOLDERS)

    return [value] if is_build_file else []


def place_files_here(value: object,
                     build_folder: Path) -> object:
    """Give me the timeline with every file of the container named by its place here: a build's file in `build_folder`, the program's own
    files in this program."""

    if isinstance(value, dict):
        return {name: place_files_here(value=part, build_folder=build_folder) for name, part in value.items()}
    if isinstance(value, list):
        return [place_files_here(value=part, build_folder=build_folder) for part in value]
    if not isinstance(value, str) or not value.startswith(f"{CONTAINER_ROOT}/"):
        return value
    place = PurePosixPath(value).relative_to(CONTAINER_ROOT)
    root = build_folder if place.parts[0] in BUILD_FOLDERS else PROGRAM_ROOT

    return str(root / place)


def needs_graphics_card(template: str) -> bool:
    contract_path = scene_build_service.WEB_RENDERER_DIR / scene_build_service.WEB_TEMPLATES_DIR_NAME / f"{template}.contract.json"
    if not contract_path.is_file():
        return False
    contract = json.loads(contract_path.read_text(encoding="utf-8"))

    return bool(contract.get("graphics", {}).get("needs_graphics_card"))


def _run_there(container_command: list[str],
               args: argparse.Namespace,
               sent_bytes: bytes | None = None) -> bytes:
    """Run a command in the container's tools on the other machine, on the program's folder there, and give me what it prints."""

    ssh_command = ["ssh", "-o", "BatchMode=yes"]
    if os.environ.get("MVS_SSH_KEY"):
        ssh_command += ["-i", str(Path(os.environ["MVS_SSH_KEY"]).expanduser())]
    docker_command = ["docker", "run", "--rm", "-i", "-v", f"{args.folder}/program:{CONTAINER_ROOT}", "-w", str(CONTAINER_ROOT), CONTAINER_IMAGE, *container_command]
    completed = subprocess.run([*ssh_command, args.machine, shlex.join(docker_command)],
                               input=sent_bytes or b"",
                               stdout=subprocess.PIPE,
                               check=True)

    return completed.stdout


def _pack_drawing(scene_dir: Path,
                  build_name: str) -> bytes:
    buffer = io.BytesIO()
    (scene_dir / scene_build_service.MADE_IN_FILE).write_text(build_name, encoding="utf-8")
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name in (scene_build_service.MADE_IN_FILE, scene_validator.LAYOUT_REPORT_FILE, VIDEO_FILE):
            archive.add(name=scene_dir / name, arcname=name)

    return buffer.getvalue()


def _draw_scene(scene_name: str,
                there_dir: PurePosixPath,
                args: argparse.Namespace) -> bool:
    """Draw one scene here and lay its drawing where the build looks for it; give me whether the build has one now."""

    # 1. The scene as the build opened it, with its files
    timeline_bytes = _run_there(container_command=["cat", str(there_dir / scene_name / scene_build_service.OPEN_TIMELINE_FILE)], args=args)
    timeline = scene_build_service.read_opened_timeline(timeline_bytes.decode("utf-8"))
    if not args.scenes and not needs_graphics_card(timeline["template"]):
        return True
    with tempfile.TemporaryDirectory(prefix="mvs-draw-") as folder_name:
        folder = Path(folder_name)
        file_list = sorted({str(PurePosixPath(path).relative_to(CONTAINER_ROOT)) for path in list_build_files(timeline)})
        if file_list:
            packed = _run_there(container_command=["tar", "-chf", "-", *file_list], args=args)
            with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
                archive.extractall(path=folder, filter="data")
        timeline = place_files_here(value=timeline, build_folder=folder)

        # 2. Its drawing, unless the build has one
        cache_folder = scene_build_service.RENDER_CACHE_DIR.relative_to(PROGRAM_ROOT)
        target = PurePosixPath(cache_folder.as_posix()) / scene_build_service.find_drawing_folder(timeline).name
        known = _run_there(container_command=["sh", "-c", f"test -f {target}/{VIDEO_FILE} && echo yes || echo no"], args=args)
        if known.strip() == b"yes":
            print(f"{scene_name}: drawn already", flush=True)
            return True
        print(f"{scene_name}: drawing {timeline['duration']:.1f} s of video", flush=True)
        scene_dir = folder / scene_name
        scene_dir.mkdir()
        timeline_path = scene_dir / TIMELINE_FILE
        timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
        started = time.monotonic()
        outcome = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
        if not outcome["ok"]:
            print(f"{scene_name}: FAILED\n{outcome['error']}", flush=True)
            return False

        # 3. Its way back: whole under another name first, so the build never takes half a drawing
        new = f"{target}{NEW_DRAWING_ENDING}"
        _run_there(container_command=["sh", "-c", f"mkdir -p {new} && tar -xf - -C {new} && rm -rf {target} && mv {new} {target}"],
                   args=args,
                   sent_bytes=_pack_drawing(scene_dir=scene_dir, build_name=f"video-{args.video_number}"))
        print(f"{scene_name}: kept in {target.name} after {time.monotonic() - started:.0f} s", flush=True)

    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("machine", help="user@address, as given to build_in_container.sh")
    parser.add_argument("folder", help="the folder on the other machine, as given to build_in_container.sh")
    parser.add_argument("project_name", help="the project's folder name under output/")
    parser.add_argument("video_number", type=int)
    parser.add_argument("scenes", nargs="*", help="folder names under 05_scenes/; every scene that needs a graphics card when left out")
    args = parser.parse_args()

    there_dir = CONTAINER_ROOT / OUTPUT_FOLDER / args.project_name / "full" / f"video-{args.video_number}" / "05_scenes"
    listed = _run_there(container_command=["sh", "-c", f"ls -d {shlex.quote(str(there_dir))}/*/{scene_build_service.OPEN_TIMELINE_FILE}"], args=args)
    opened_list = [PurePosixPath(line).parent.name for line in listed.decode("utf-8").split()]
    for name in args.scenes:
        if name not in opened_list:
            print(f"{name}: not opened by the build, which has its drawing already or draws it without a page", flush=True)
    wanted_list = [name for name in args.scenes or opened_list if name in opened_list]
    failed_list = []
    for name in wanted_list:
        free_mb = shutil.disk_usage(tempfile.gettempdir()).free // (1024 * 1024)
        if free_mb < SPARE_ROOM_MB:
            print(f"{name}: left to the build, since this disk has only {free_mb} MB free", flush=True)
            failed_list.append(name)
        elif not _draw_scene(scene_name=name, there_dir=there_dir, args=args):
            failed_list.append(name)
    if failed_list:
        print(f"not drawn: {', '.join(failed_list)}")

    return 1 if failed_list else 0


if __name__ == "__main__":
    sys.exit(main())
