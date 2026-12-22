"""Make a sample project again in another language and print the new project's folder.

    .venv/bin/python scripts/start_language_version.py --sample who-is-place-lake-nyos --language ar \
        --voice higgs:arabic-thaddeus --lines <lines.json> --texts <texts.json> [--subtitles <subtitles.json>] [--drop <drop.json>] \
        --name "<the new project's name>"

`lines.json` is `{"<scene id>": ["<the words of its first spoken animation>", ...], ...}`; a silent animation (a pause, a rise)
keeps its place and takes no line. `texts.json` is `{"<an on-screen text of the sample>": "<its words in the new language>"}`.
The project is made in the Studio's projects folder (`output/`), owned by `admin` as the Studio's own projects are.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOSITORY_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_DIR / "studio" / "server"))

import repo_paths  # noqa: E402  (the studio server's folder is on the path first)
import sample_store  # noqa: E402

OWNER_NAME = "admin"                                          # the owner's projects in the Studio are made under this name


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
    print(f"made the project {project['name']!r} in {repo_paths.DEFAULT_PROJECTS_DIR / project['folder']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
