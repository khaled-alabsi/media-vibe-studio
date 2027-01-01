"""Make a sample project again in another language and print the new project's folder.

    .venv/bin/python scripts/start_language_version.py --sample who-is-place-lake-nyos --language ar \
        --voice higgs:arabic-thaddeus --lines <lines.json> --texts <texts.json> [--subtitles <subtitles.json>] [--drop <drop.json>] \
        --name "<the new project's name>"

`lines.json` is `{"<scene id>": ["<the words of its first spoken animation>", ...], ...}`; a silent animation (a pause, a rise)
keeps its place and takes no line. `texts.json` is `{"<an on-screen text of the sample>": "<its words in the new language>"}`.
The project is made in the Studio's projects folder (`output/`), owned by `admin` as the Studio's own projects are. Camera
moves that the new language's shorter sentences bring under 3 seconds of each other are set apart, a clip that is too short for
its longer sentences is slowed, and each change is printed. So is each stretch in which the new words would keep one picture on
screen too long: shorten or leave out a sentence there before the voice is made.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPOSITORY_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_DIR / "studio" / "server"))

import project_store  # noqa: E402  (the studio server's folder is on the path first)
import repo_paths  # noqa: E402
import sample_store  # noqa: E402

sys.path.insert(0, str(REPOSITORY_DIR / "src"))

from services import step_file_service  # noqa: E402  (the program's own folder, on the path after the studio server's)
from services import studio_project_service  # noqa: E402

OWNER_NAME = "admin"                                          # the owner's projects in the Studio are made under this name
BUILD_NAME_PATTERN = re.compile(r"video-(\d+)\.mp4")          # a build itself, never a copy made from it (`video-1-watermark.mp4`)


def write_version_of_file(projects_dir: Path,
                          sample_folder: str,
                          project_folder: str,
                          samples_dir: Path | None = None) -> str:
    """Give me what I wrote into the new project's `flow/version-of.md`: the newest finished video of the sample's own folder, seen
    from the new project, or the sample itself when its video is uploaded and its file is gone, so the build knows this project is
    a new version of a finished video; empty when there is none."""

    build_list = [video for video in (projects_dir / sample_folder / "full").glob("video-*.mp4") if BUILD_NAME_PATTERN.fullmatch(video.name)]
    finished_list = sorted(build_list, key=lambda video: int(BUILD_NAME_PATTERN.fullmatch(video.name).group(1)))
    sample_file = samples_dir / sample_folder / sample_store.SAMPLE_FILE if samples_dir else None
    if finished_list:
        version_text = f"../{sample_folder}/full/{finished_list[-1].name}"
    elif sample_file and step_file_service.is_uploaded_sample(sample_file):
        version_text = Path(os.path.relpath(sample_file, projects_dir / project_folder)).as_posix()
    else:
        return ""
    flow_dir = projects_dir / project_folder / "flow"
    flow_dir.mkdir(exist_ok=True)
    (flow_dir / "version-of.md").write_text(version_text + "\n", encoding="utf-8")

    return version_text


def main() -> int:
    parser = argparse.ArgumentParser(description="Make a sample project again in another language.")
    parser.add_argument("--sample", required=True, help="the sample's folder name under studio/samples/")
    parser.add_argument("--language", required=True, help="the new language, such as ar")
    parser.add_argument("--voice", required=True, help="the narrator voice, such as higgs:arabic-thaddeus")
    parser.add_argument("--lines", required=True, help="a JSON file of the new words, by scene id")
    parser.add_argument("--texts", required=True, help="a JSON file of the on-screen texts and their translations")
    parser.add_argument("--subtitles", help="a JSON file of the subtitle lines, by scene id, when they differ from the spoken words")
    parser.add_argument("--validation", help="a JSON file {thread, turns by scene id, links by scene id: one {kind, picksUp} or null "
                                             "for each spoken sentence} that the script check asks for, written for the new words")
    parser.add_argument("--voice-speed",type=float, help="the narrator's speed, when the new language needs a faster one to fit")
    parser.add_argument("--drop",help="a JSON file {scene id: [places, from 0, among its spoken animations]} of the sentences "
                                       "left out because the new language needs longer to say them, their events with them")
    parser.add_argument("--name", required=True, help="the new project's name")
    arguments = parser.parse_args()
    line_dict = json.loads(Path(arguments.lines).read_text(encoding="utf-8"))
    text_dict = json.loads(Path(arguments.texts).read_text(encoding="utf-8"))
    language_version = {"language": arguments.language, "voice": arguments.voice, "line_dict": line_dict,
                        "text_dict": text_dict, "name": arguments.name}
    if arguments.subtitles:
        language_version["subtitle_dict"] = json.loads(Path(arguments.subtitles).read_text(encoding="utf-8"))
    if arguments.validation:
        language_version["validation"] = json.loads(Path(arguments.validation).read_text(encoding="utf-8"))
    if arguments.voice_speed is not None:
        language_version["voice_speed"] = arguments.voice_speed
    if arguments.drop:
        language_version["drop_dict"] = json.loads(Path(arguments.drop).read_text(encoding="utf-8"))
    project = sample_store.start_from_sample(projects_dir=repo_paths.DEFAULT_PROJECTS_DIR,
                                             samples_dir=repo_paths.DEFAULT_SAMPLES_DIR, folder_name=arguments.sample,
                                             user_name=OWNER_NAME, language_version=language_version)
    spaced_project, move_note_list = studio_project_service.space_camera_moves(project)
    fitted_project, clip_note_list = studio_project_service.slow_short_clips(spaced_project)
    note_list = move_note_list + clip_note_list
    if note_list:
        project = project_store.save_project(projects_dir=repo_paths.DEFAULT_PROJECTS_DIR, folder_name=project["folder"],
                                             project=fitted_project, user_name=OWNER_NAME)
    print(f"made the project {project['name']!r} in {repo_paths.DEFAULT_PROJECTS_DIR / project['folder']}")
    for note in note_list:
        print(f"  {note}")
    for held_line in studio_project_service.list_held_pictures(fitted_project):
        print(f"  planned,{held_line}")
    version_of = write_version_of_file(projects_dir=repo_paths.DEFAULT_PROJECTS_DIR, sample_folder=arguments.sample,
                                       project_folder=project["folder"], samples_dir=repo_paths.DEFAULT_SAMPLES_DIR)
    print(f"a new version of the finished video {version_of}" if version_of else "no finished video of the sample found: do the flow steps")

    return 0


if __name__ == "__main__":
    sys.exit(main())
