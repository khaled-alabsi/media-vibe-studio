"""The pre-video: a project shown as cards before any video is built. Each scene is a card with its words, its pictures
and each line spoken in the project's own voice, in a page a person opens on a phone, plays line by line, scene by
scene or whole, and writes notes into. It costs only the voice: nothing is drawn or rendered."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import soundfile

import preview_video_service
import project_store
import repo_paths

PRE_VIDEO_DIR_NAME = "pre-video"                          # under the project's folder: the page, its sounds and its pictures
PAGE_TEMPLATE = repo_paths.REPO_ROOT / "studio" / "pre_video" / "index.html"   # the page itself, the same for every project
DATA_FILE = "data.json"                                   # what the page shows, read by the page with fetch()
AUDIO_DIR = "audio"                                       # one MP3 per spoken line
PICTURE_DIR = "pictures"                                  # one small JPEG per picture or clip the scenes name
RESOURCE_PREFIX = "resource:"                             # how a project names a picture of its own media folder
MEDIA_DIR = "media"                                       # the project's own pictures and clips
PICTURE_WIDTH = 1280                                      # wide enough for a phone and a laptop, small enough to load fast
CLIP_FRAME_SECOND = 1.0                                   # the second of a clip shown as its still
MP3_BITRATE = "64k"                                       # speech only, one channel: small files for a phone
CLIP_SUFFIXES = (".mp4", ".webm", ".mov", ".ogg", ".ogv")  # files shown by one still frame
SPEAKER_FACTORY = preview_video_service.Speaker            # the voice; a test puts a stand-in here and gives the old one back


@dataclass
class PictureUse:
    """One picture a scene names, and the line (counted from 1) it first shows on."""

    name: str
    from_line: int


def _collect_picture_uses(value: object,
                          from_line: int = 1) -> list[PictureUse]:
    """Every `resource:` picture a scene's data names, in the order met, each with the line it shows from: its own
    `from_animation` when the item holding it has one, else the line of the item around it, else the first."""

    if isinstance(value, str):
        return [PictureUse(name=value[len(RESOURCE_PREFIX):], from_line=from_line)] if value.startswith(RESOURCE_PREFIX) else []
    if isinstance(value, dict):
        item_line = value.get("from_animation", from_line)
        item_line = item_line if isinstance(item_line, int) and item_line >= 1 else from_line

        return [use for item in value.values() for use in _collect_picture_uses(value=item, from_line=item_line)]
    if isinstance(value, list):
        return [use for item in value for use in _collect_picture_uses(value=item, from_line=from_line)]

    return []


def find_line_pictures(use_list: list[PictureUse],
                       line_number: int) -> list[str]:
    """Give me the pictures on screen during a line: those that came in last at or before it."""

    shown_list = [use for use in use_list if use.from_line <= line_number]
    if not shown_list:
        return []
    newest_line = max(use.from_line for use in shown_list)
    name_list = [use.name for use in shown_list if use.from_line == newest_line]

    return list(dict.fromkeys(name_list))


def _make_picture(source: Path,
                  target: Path) -> None:
    """A small JPEG of a picture, or of one still of a clip."""

    seek_list = ["-ss", str(CLIP_FRAME_SECOND)] if source.suffix.lower() in CLIP_SUFFIXES else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", *seek_list, "-i", str(source), "-frames:v", "1",
                    "-vf", f"scale='min({PICTURE_WIDTH},iw)':-2", "-q:v", "4", str(target)], check=True)


def _write_mp3(samples,
               rate: int,
               target: Path) -> None:
    """The line's sound as a small MP3, which every phone browser plays."""

    with tempfile.TemporaryDirectory() as temp_dir:
        wav_path = Path(temp_dir) / "line.wav"
        soundfile.write(file=str(wav_path), data=samples, samplerate=rate)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav_path), "-ac", "1", "-b:a", MP3_BITRATE, str(target)],
                       check=True)


def build_pre_video(project_dir: Path,
                    limit_seconds: float) -> Path:
    """Give me the pre-video page of a project, written into its `pre-video` folder: every line spoken, every picture
    made small, and the page that shows them; `limit_seconds` is the length the page counts the video against."""

    project = json.loads((project_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))
    out_dir = project_dir / PRE_VIDEO_DIR_NAME
    (out_dir / AUDIO_DIR).mkdir(parents=True, exist_ok=True)
    (out_dir / PICTURE_DIR).mkdir(parents=True, exist_ok=True)
    speaker = SPEAKER_FACTORY(language=project.get("language", "en"), voice=project.get("voice", ""))
    made_picture_set: set[str] = set()
    scene_list = []

    for scene_number, scene in enumerate(project["scenes"], start=1):
        # 1. The pictures the scene names, each with the line it shows from
        use_list = _collect_picture_uses(value=scene.get("data", {}))
        for use in use_list:
            source = project_dir / MEDIA_DIR / use.name
            if use.name in made_picture_set or not source.is_file():
                continue
            _make_picture(source=source, target=out_dir / PICTURE_DIR / f"{Path(use.name).stem}.jpg")
            made_picture_set.add(use.name)

        # 2. Each line spoken in the project's voice, with its length and the pictures on screen during it
        line_list = []
        spoken_list = [animation for animation in scene.get("animations", []) if animation.get("words", "").strip()]
        for line_number, animation in enumerate(spoken_list, start=1):
            samples, rate = speaker.speak(text=animation["words"], mood=animation.get("mood", ""))
            audio_name = f"{AUDIO_DIR}/{scene_number:02d}-{line_number:02d}.mp3"
            _write_mp3(samples=samples, rate=rate, target=out_dir / audio_name)
            picture_list = [f"{PICTURE_DIR}/{Path(name).stem}.jpg"
                            for name in find_line_pictures(use_list=use_list, line_number=line_number)
                            if name in made_picture_set]
            line_list.append({"words": animation["words"], "subtitle": animation.get("subtitle", ""),
                              "audio": audio_name, "seconds": round(len(samples) / rate, 2), "pictures": picture_list})

        scene_list.append({"id": scene.get("id", f"scene-{scene_number}"), "title": scene.get("title", ""),
                           "context": scene.get("context", ""), "tool": scene.get("template", ""), "lines": line_list})

    # 3. The page and what it shows
    data = {"title": project.get("name", project_dir.name), "voice": project.get("voice", ""),
            "limitSeconds": limit_seconds, "scenes": scene_list}
    (out_dir / DATA_FILE).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copyfile(PAGE_TEMPLATE, out_dir / "index.html")

    return out_dir / "index.html"


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a project's pre-video page: its scenes as cards, every line "
                                                 "spoken in the project's voice, its pictures made small.")
    parser.add_argument("project_dir", type=Path, help="the project's folder, the one that holds project.json")
    parser.add_argument("--limit-seconds", type=float, default=900.0,
                        help="the length the page counts the video against (900: the long place style's 15 minutes)")
    arguments = parser.parse_args()
    print(build_pre_video(project_dir=arguments.project_dir, limit_seconds=arguments.limit_seconds))


if __name__ == "__main__":
    main()
