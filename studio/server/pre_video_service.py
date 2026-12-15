"""The pre-video: a project shown as cards before any video is built. Each scene is a card with its words, its pictures
and each line spoken in the project's own voice, in a page a person opens on a phone, plays line by line, scene by
scene or whole, and writes notes into. It costs only the voice: nothing is drawn or rendered."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

import soundfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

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
SHOW_ACTIONS = ("show", "insert", "roll")                 # the actions that bring a named picture on screen at their line: footage_mix's show and insert, film_reel's roll
SHOWN_ITEM_LISTS = ("footage", "frames")                  # the scene data lists whose items those actions name by id
SPEAKER_FACTORY = preview_video_service.Speaker            # the voice; a test puts a stand-in here and gives the old one back
MP4_FILE = "pre-video.mp4"                                # the same pre-video as one video file, sent where no page opens
MP4_SHORT_SIDE = 720                                      # the video's short side in pixels: small enough to send to a phone
MP4_FRAME_RATE = 10                                       # still pictures need few frames a second
MP4_WORDS_SHARE = 0.042                                   # the spoken words' letter size, a share of the frame's short side
MP4_SUBTITLE_SHARE = 0.034                                # the subtitle's letter size, under the words
MP4_TEXT_WIDTH_SHARE = 0.9                                # the widest row of words, a share of the frame's width
MP4_BAND_ALPHA = 170                                      # how dark the band behind the words is, of 255
MP4_FONT_FILE = repo_paths.REPO_ROOT / "assets" / "downloaded" / "fonts" / "Inter-SemiBold.ttf"  # the finished videos' subtitle font; `mvs fetch-assets` brings it
DEFAULT_LIMIT_SECONDS = 900.0                             # the length a pre-video counts against when its style sets none: the long place style's 15 minutes
DEFAULT_RESOLUTION = [1920, 1080]                         # the shape of a project that names none
JOB_LOCK = threading.Lock()                               # guards JOB_DICT
JOB_DICT: dict[str, dict] = {}                            # project folder -> its newest pre-video job, as the page reads it
THREAD_DICT: dict[str, threading.Thread] = {}             # project folder -> the thread of its newest job


@dataclass
class PictureUse:
    """One picture a scene names, and the line (counted from 1) it first shows on."""

    name: str
    from_line: int


@dataclass
class PreVideoMp4Frame:
    """One spoken line in the pre-video's MP4: the picture on screen, how long, and the words written over it."""

    picture: str
    seconds: float
    words: str
    subtitle: str


@dataclass
class PreVideoMp4Plan:
    """What the pre-video's MP4 shows: one frame per spoken line, and the line sounds in order."""

    frame_list: list[PreVideoMp4Frame]
    audio_list: list[str]


def _load_mp4_font(size: int) -> ImageFont.FreeTypeFont:
    """Give me the MP4's font at `size` pixels."""

    return ImageFont.truetype(font=str(MP4_FONT_FILE), size=size)


def _wrap_words(text: str,
                font: ImageFont.FreeTypeFont,
                max_width: int) -> list[str]:
    """Give me the text broken into rows no wider than `max_width` pixels in this font."""

    row_list: list[str] = []
    for word in text.split():
        candidate = f"{row_list[-1]} {word}" if row_list else word
        if row_list and font.getlength(candidate) <= max_width:
            row_list[-1] = candidate
        else:
            row_list.append(word)

    return row_list


def _draw_line_frame(frame: PreVideoMp4Frame,
                     out_dir: Path,
                     size: tuple[int, int],
                     target: Path) -> None:
    """One frame of the MP4: the line's picture whole on black, its words at the bottom on a dark band, its subtitle under
    them in grey."""

    width, height = size
    canvas = Image.new(mode="RGB", size=size, color="black")
    with Image.open(out_dir / frame.picture) as picture:
        fitted = ImageOps.contain(image=picture.convert("RGB"), size=size)
    canvas.paste(im=fitted, box=((width - fitted.width) // 2, (height - fitted.height) // 2))

    # The words and the subtitle as rows, bottom up, on a band dark enough to read over any picture
    words_font = _load_mp4_font(size=round(min(size) * MP4_WORDS_SHARE))
    subtitle_font = _load_mp4_font(size=round(min(size) * MP4_SUBTITLE_SHARE))
    max_width = round(width * MP4_TEXT_WIDTH_SHARE)
    words_rows = [(row, words_font, "white") for row in _wrap_words(text=frame.words, font=words_font, max_width=max_width)]
    subtitle_rows = [(row, subtitle_font, "#bbbbbb")
                     for row in _wrap_words(text=frame.subtitle, font=subtitle_font, max_width=max_width)]
    row_list = words_rows + subtitle_rows
    row_height_list = [round(font.size * 1.3) for _, font, _ in row_list]
    margin = round(min(size) * 0.03)
    band_top = height - margin * 2 - sum(row_height_list)
    shade = Image.new(mode="RGBA", size=(width, height - band_top), color=(0, 0, 0, MP4_BAND_ALPHA))
    canvas.paste(im=shade, box=(0, band_top), mask=shade)
    draw = ImageDraw.Draw(im=canvas)
    row_top = band_top + margin
    for (row, font, colour), row_height in zip(row_list, row_height_list):
        draw.text(xy=(width // 2, row_top), text=row, font=font, fill=colour, anchor="mt")
        row_top += row_height
    canvas.save(fp=target, quality=88)


def _run_ffmpeg(argument_list: list[str],
                folder: Path) -> None:
    """Run ffmpeg in `folder`, stopping on its failure; a test puts a stand-in here."""

    subprocess.run(["ffmpeg", *argument_list], check=True, cwd=folder)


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


def _find_shown_lines(scene: dict) -> dict[str, int]:
    """Give me, for each item a scene brings on screen by name (a footage item, a reel frame), the first spoken line
    (counted from 1) whose `show`, `insert` or `roll` names it."""

    shown_line_dict: dict[str, int] = {}
    spoken_list = [animation for animation in scene.get("animations", []) if animation.get("words", "").strip()]
    for line_number, animation in enumerate(spoken_list, start=1):
        for event in animation.get("events", []):
            if event.get("action") not in SHOW_ACTIONS:
                continue
            for target in event.get("targets", []):
                shown_line_dict.setdefault(target, line_number)

    return shown_line_dict


def _collect_scene_picture_uses(scene: dict) -> list[PictureUse]:
    """Every picture a scene shows, each with the line it shows from: a footage item or a reel frame from the line that
    shows or rolls it."""

    shown_line_dict = _find_shown_lines(scene=scene)
    timed_data = dict(scene.get("data", {}))
    for list_name in SHOWN_ITEM_LISTS:
        timed_list = []
        for item in timed_data.get(list_name, []):
            is_shown = isinstance(item, dict) and item.get("id") in shown_line_dict
            timed_list.append({**item, "from_animation": shown_line_dict[item["id"]]} if is_shown else item)
        if timed_list:
            timed_data[list_name] = timed_list

    return _collect_picture_uses(value=timed_data)


def _find_footage_items(scene: dict) -> dict[str, dict]:
    """Give me each footage item of a scene (its `crop`, its `clip_start`), by its picture's file name."""

    item_dict = {}
    for item in scene.get("data", {}).get("footage", []):
        source = item.get("src", "") if isinstance(item, dict) else ""
        if source.startswith(RESOURCE_PREFIX):
            item_dict[source[len(RESOURCE_PREFIX):]] = item

    return item_dict


def build_crop_filter(crop: dict | None) -> str:
    """Give me the ffmpeg filter that keeps the share of the picture a `crop` names, ending in a comma, or nothing."""

    if not crop:
        return ""

    return f"crop=iw*{crop['width']}:ih*{crop['height']}:iw*{crop['x']}:ih*{crop['y']},"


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
                  target: Path,
                  crop: dict | None,
                  start_second: float) -> None:
    """A small JPEG of a picture, or of one still of a clip from the second it plays from, cut by its `crop`."""

    seek_second = start_second + CLIP_FRAME_SECOND
    seek_list = ["-ss", str(seek_second)] if source.suffix.lower() in CLIP_SUFFIXES else []
    filter_text = f"{build_crop_filter(crop=crop)}scale='min({PICTURE_WIDTH},iw)':-2"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *seek_list, "-i", str(source), "-frames:v", "1",
                    "-vf", filter_text, "-q:v", "4", str(target)], check=True)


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
                    limit_seconds: float,
                    draft_engine: str = "") -> Path:
    """Give me the pre-video page of a project, written into its `pre-video` folder: every line spoken, every picture
    made small, and the page that shows them; `limit_seconds` is the length the page counts the video against, and
    `draft_engine` the stand-in voice the narrator drafts in (Kokoro or VelvetVoice; empty for the language's default)."""

    project = json.loads((project_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))
    out_dir = project_dir / PRE_VIDEO_DIR_NAME
    (out_dir / AUDIO_DIR).mkdir(parents=True, exist_ok=True)
    (out_dir / PICTURE_DIR).mkdir(parents=True, exist_ok=True)
    language = project.get("language", "en")
    if not draft_engine:
        draft_engine = preview_video_service.find_default_draft_engine(language=language)
    speaker = SPEAKER_FACTORY(language=language,
                              voice=project.get("voice", ""),
                              draft_engine=draft_engine,
                              voice_speed=project.get("voiceSpeed"))
    made_picture_set: set[str] = set()
    scene_list = []

    for scene_number, scene in enumerate(project["scenes"], start=1):
        # 1. The pictures the scene names, each with the line it shows from
        use_list = _collect_scene_picture_uses(scene=scene)
        item_dict = _find_footage_items(scene=scene)
        for use in use_list:
            source = project_dir / MEDIA_DIR / use.name
            if use.name in made_picture_set or not source.is_file():
                continue
            item = item_dict.get(use.name, {})
            _make_picture(source=source, target=out_dir / PICTURE_DIR / f"{Path(use.name).stem}.jpg",
                          crop=item.get("crop"), start_second=float(item.get("clip_start", 0)))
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


def plan_pre_video_mp4(data: dict) -> PreVideoMp4Plan:
    """Give me what the pre-video's MP4 shows, from the page's data: one frame per spoken line, with the line's first
    picture (a line with none keeps the picture before it, and lines before any picture show the video's first picture)
    and its words and subtitle, and the line sounds in order."""

    line_list = [line for scene in data["scenes"] for line in scene["lines"]]
    current_picture = next((line["pictures"][0] for line in line_list if line["pictures"]), "")
    frame_list = []
    for line in line_list:
        if line["pictures"]:
            current_picture = line["pictures"][0]
        frame_list.append(PreVideoMp4Frame(picture=current_picture, seconds=line["seconds"], words=line["words"],
                                           subtitle=line["subtitle"]))
    audio_list = [line["audio"] for line in line_list]

    return PreVideoMp4Plan(frame_list=frame_list, audio_list=audio_list)


def write_pre_video_mp4(out_dir: Path,
                        resolution: list[int]) -> Path:
    """Give me the pre-video as one MP4 in `out_dir`, made from the page's data, pictures and sounds already there, in the
    project's shape (`resolution`, wide or tall) with its short side at `MP4_SHORT_SIDE` pixels."""

    data = json.loads((out_dir / DATA_FILE).read_text(encoding="utf-8"))
    plan = plan_pre_video_mp4(data=data)
    scale = MP4_SHORT_SIDE / min(resolution)
    width, height = (round(side * scale / 2) * 2 for side in resolution)
    target = (out_dir / MP4_FILE).resolve()                # ffmpeg runs in the temporary folder below
    with tempfile.TemporaryDirectory() as temp_dir:
        folder = Path(temp_dir)
        # 1. One finished frame per line, its words drawn on its picture (no ffmpeg filter is needed for the words, so an
        #    ffmpeg built without the subtitles filter makes it too)
        frame_text = ""
        for frame_number, frame in enumerate(plan.frame_list, start=1):
            frame_name = f"frame-{frame_number:04d}.jpg"
            _draw_line_frame(frame=frame, out_dir=out_dir, size=(width, height), target=folder / frame_name)
            frame_text += f"file '{frame_name}'\nduration {frame.seconds}\n"

        # 2. The lists ffmpeg joins: the frames with their seconds (the last one named twice, as ffmpeg's join needs) and
        #    the line sounds
        (folder / "frames.txt").write_text(f"{frame_text}file 'frame-{len(plan.frame_list):04d}.jpg'\n", encoding="utf-8")
        audio_text = "".join(f"file '{(out_dir / name).resolve()}'\n" for name in plan.audio_list)
        (folder / "sounds.txt").write_text(audio_text, encoding="utf-8")

        # 3. One video of the frames with the sounds under them
        _run_ffmpeg(argument_list=["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "frames.txt",
                                   "-f", "concat", "-safe", "0", "-i", "sounds.txt", "-r", str(MP4_FRAME_RATE),
                                   "-c:v", "libx264", "-crf", "30", "-pix_fmt", "yuv420p", "-c:a", "aac",
                                   "-b:a", MP3_BITRATE, "-shortest", str(target)],
                    folder=folder)

    return target


def _run_job(job: dict,
             project: dict,
             projects_dir: Path,
             limit_seconds: float) -> None:
    """Make the project's pre-video page and its MP4, writing how far it is into `job`."""

    project_dir = projects_dir / project["folder"]
    try:
        page = build_pre_video(project_dir=project_dir, limit_seconds=limit_seconds)
        with JOB_LOCK:
            job.update({"phase": "mp4", "message": "Joining the lines into one video"})
        write_pre_video_mp4(out_dir=page.parent, resolution=project.get("resolution") or DEFAULT_RESOLUTION)
        data = json.loads((page.parent / DATA_FILE).read_text(encoding="utf-8"))
        line_list = [line for scene in data["scenes"] for line in scene["lines"]]
        spoken_seconds = round(sum(line["seconds"] for line in line_list), 1)
        with JOB_LOCK:
            job.update({"status": "done", "phase": "done", "lineCount": len(line_list), "seconds": spoken_seconds,
                        "message": f"{len(line_list)} lines, {spoken_seconds} s of speech"})
    except Exception as error:                            # the page shows why it stopped; the server goes on
        with JOB_LOCK:
            job.update({"status": "failed", "phase": "failed", "message": str(error)})


def start_pre_video(project: dict,
                    projects_dir: Path,
                    limit_seconds: float) -> dict:
    """Start the project's pre-video in the background and give back its job; `limit_seconds` is the longest its style
    lets the video last (0 for none: then 15 minutes). One still running is handed back as it is, never started twice."""

    with JOB_LOCK:
        running = JOB_DICT.get(project["folder"])
        if running and running["status"] == "running":
            return dict(running)
        job = {"status": "running", "phase": "voice", "message": "Speaking every line",
               "sceneCount": len(project["scenes"])}
        JOB_DICT[project["folder"]] = job
    thread = threading.Thread(target=_run_job,
                              args=(job, project, projects_dir, limit_seconds or DEFAULT_LIMIT_SECONDS),
                              daemon=True)
    THREAD_DICT[project["folder"]] = thread
    thread.start()

    return dict(job)


def wait_for_job(project_folder: str) -> None:
    """Return when the project's newest pre-video job has ended; for the tests (the page polls instead)."""

    thread = THREAD_DICT.get(project_folder)
    if thread is not None:
        thread.join()


def find_video(project_folder: str,
               projects_dir: Path) -> Path | None:
    """Give me the project's pre-video MP4, or None when none was made."""

    video = projects_dir / project_folder / PRE_VIDEO_DIR_NAME / MP4_FILE

    return video if video.is_file() else None


def read_job(project_folder: str,
             projects_dir: Path) -> dict:
    """Give me the project's newest pre-video job; with none since the server started, the MP4 made earlier if one is on
    disk, else an idle job."""

    with JOB_LOCK:
        job = JOB_DICT.get(project_folder)
        if job:
            return dict(job)
    if find_video(project_folder=project_folder, projects_dir=projects_dir) is not None:
        return {"status": "done", "phase": "done", "message": "The last pre-video"}

    return {"status": "idle", "phase": "", "message": ""}


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a project's pre-video page: its scenes as cards, every line "
                                                 "spoken in the project's voice, its pictures made small.")
    parser.add_argument("project_dir", type=Path, help="the project's folder, the one that holds project.json")
    parser.add_argument("--limit-seconds", type=float, default=900.0,
                        help="the length the page counts the video against (900: the long place style's 15 minutes)")
    parser.add_argument("--mp4", action="store_true",
                        help="also write the pre-video as one MP4 (pre-video.mp4) to send where the page cannot be opened")
    parser.add_argument("--draft-voice", choices=preview_video_service.DRAFT_ENGINES, default="",
                        help="the stand-in voice the narrator drafts in; without it the language's default, which the "
                             "voice server must hold")
    arguments = parser.parse_args()
    page = build_pre_video(project_dir=arguments.project_dir,
                           limit_seconds=arguments.limit_seconds,
                           draft_engine=arguments.draft_voice)
    print(page)
    if arguments.mp4:
        project = json.loads((arguments.project_dir / project_store.PROJECT_FILE).read_text(encoding="utf-8"))
        print(write_pre_video_mp4(out_dir=page.parent, resolution=project.get("resolution", [1920, 1080])))


if __name__ == "__main__":
    main()
