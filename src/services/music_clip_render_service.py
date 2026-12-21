"""Render a music clip: check its spec, write a copy of it with every path made whole, and run
`renderer_web/render_music_clip.mjs` (Node and Chromium) on it, which draws every frame of the music clip page and lays the
song under them, unchanged but for a fade in and out where the clip would otherwise start or stop the sound hard. The clip
is tall, 1080 x 1920, unless the spec says another size."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile

import config
from models.music_clip_errors import MusicClipRenderError
from models.music_clip_errors import MusicClipSpecError
from services import media_probe_service
from services import music_clip_spec_service

__all__ = ["RENDERER_PATH", "build_render_spec", "render_clip"]

RENDERER_PATH = config.PLAYBOOK_ROOT / "renderer_web" / "render_music_clip.mjs"
RENDER_SECONDS_PER_FRAME_LIMIT = 4.0                          # measured on the owner's Mac: 0.12 to 0.2 s a frame at 1080 x 1920
FRAMES_TIMEOUT_MIN_S = 600
FACE_CLIP_WEBM_SECONDS_LIMIT = 300                            # turning one whole-song face or mask clip to WebM: about 1.5 min measured, on a busy Mac more
SONG_END_TOLERANCE_SECONDS = 0.5                              # a clip that ends this close to the song's end holds the whole song
FACE_FILE_FIELDS = ("video", "mask")                          # a face's fields that name a file, relative to the spec's folder
EDGE_SECONDS = 0.5                                            # how much of the song's start and end is measured for loudness
LOUD_EDGE_DB = -45.0                                          # a start or end louder than this is a hard cut: the music model can stop a song while it still plays
WEBM_CACHE_ENV = "MVS_MUSIC_CLIP_WEBM_CACHE"                  # the folder the renderer keeps its WebM copies of face clips in (read by render_music_clip.mjs)


def _find_song_seconds(song_path: Path) -> float:
    facts = media_probe_service.probe_media(path=song_path)
    if not facts["ok"]:
        raise MusicClipSpecError(f"the song {song_path} cannot be read: {facts['error']}")

    return facts["duration"]


def _has_loud_edge(song_path: Path) -> bool:
    """Tell me whether the song's first or last half second is louder than -45 dB, so playing it whole would start or stop
    hard."""

    sample_array, sample_rate = soundfile.read(song_path, always_2d=True)
    mono_array = sample_array.mean(axis=1)
    edge_samples = max(1, int(sample_rate * EDGE_SECONDS))
    level_list = [20 * np.log10(np.sqrt((part ** 2).mean()) + 1e-9)
                  for part in (mono_array[:edge_samples], mono_array[-edge_samples:])]

    return bool(max(level_list) > LOUD_EDGE_DB)              # a plain bool: the render spec is written as JSON


def build_render_spec(spec: dict,
                      spec_dir: Path) -> dict:
    """Give me the spec with its song, beats file, face clips, their masks and pictures as whole paths (they are relative to the spec's
    folder), its beats read in and `audio_fades` set when the clip is a cut of the song, or the whole of a song that starts
    or ends loud, and the spec says nothing; MusicClipSpecError
    listing every problem, or the file that is missing."""

    problem_list = music_clip_spec_service.list_spec_problems(spec=spec)
    if problem_list:
        raise MusicClipSpecError("the clip's spec is wrong:\n" + "\n".join(f"- {problem}" for problem in problem_list))
    song_path = (spec_dir / spec["song"]).resolve()
    face_list = []
    for face in spec["faces"]:
        whole_face = {**face, "video": (spec_dir / face["video"]).resolve()}
        if "mask" in face:
            whole_face["mask"] = (spec_dir / face["mask"]).resolve()
        face_list.append(whole_face)
    face_path_list = [face[name] for face in face_list for name in FACE_FILE_FIELDS if name in face]
    picture_path_dict = {name: (spec_dir / path).resolve() for name, path in spec.get("pictures", {}).items()}
    beats_path = (spec_dir / spec["beats_file"]).resolve() if "beats_file" in spec else None
    missing_list = [str(path) for path in [song_path, *face_path_list, *picture_path_dict.values(),
                                           *([beats_path] if beats_path else [])] if not path.is_file()]
    if missing_list:
        raise MusicClipSpecError("the clip's files are not there: " + ", ".join(missing_list))
    render_spec = {**spec, "song": str(song_path),
                   "faces": [{**face, **{name: str(face[name]) for name in FACE_FILE_FIELDS if name in face}}
                             for face in face_list]}
    if picture_path_dict:
        render_spec["pictures"] = {name: str(path) for name, path in picture_path_dict.items()}
    if beats_path is not None:
        render_spec["beats"] = music_clip_spec_service.read_beats_file(path=beats_path)
        del render_spec["beats_file"]
    if "audio_fades" not in render_spec:
        song_seconds = _find_song_seconds(song_path=song_path)
        is_whole_song = spec.get("start", 0) == 0 and spec["duration"] >= song_seconds - SONG_END_TOLERANCE_SECONDS
        render_spec["audio_fades"] = not is_whole_song or _has_loud_edge(song_path=song_path)

    return render_spec


def render_clip(spec: dict,
                spec_dir: Path,
                output_path: Path,
                work_dir: Path,
                still_second_list: list[float] | None = None) -> dict:
    """Render the clip of `spec` (its paths relative to `spec_dir`) into `output_path`, keeping the work in `work_dir`, and
    give me what the renderer recorded: its frames, seconds and time. `still_second_list` also writes a picture of each of
    those seconds into `work_dir`. MusicClipSpecError for a spec that is wrong, MusicClipRenderError with the renderer's last
    words when it fails."""

    render_spec = build_render_spec(spec=spec, spec_dir=spec_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    spec_path = work_dir / "render-spec.json"
    spec_path.write_text(json.dumps(render_spec, indent=1), encoding="utf-8")
    command = ["node", str(RENDERER_PATH), "--spec", str(spec_path), "--output", str(output_path), "--work-dir", str(work_dir)]
    if still_second_list:
        command.extend(["--stills", ",".join(f"{second:g}" for second in still_second_list)])
    frame_count = round(render_spec["duration"] * render_spec["fps"])
    face_clip_count = sum(1 for face in render_spec["faces"] for name in FACE_FILE_FIELDS if name in face)
    # a face clip not yet turned to WebM takes minutes before the first frame: five whole-song clips took about 8 min,
    # and a 6 s check render was stopped at 600 s while still turning them
    timeout = (max(FRAMES_TIMEOUT_MIN_S, frame_count * RENDER_SECONDS_PER_FRAME_LIMIT)
               + face_clip_count * FACE_CLIP_WEBM_SECONDS_LIMIT)
    try:
        finished = subprocess.run(command, cwd=config.PLAYBOOK_ROOT, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired as late:
        raise MusicClipRenderError(f"the renderer ran for more than {timeout:.0f} s and was stopped") from late
    if finished.returncode != 0 or not output_path.is_file():
        raise MusicClipRenderError(f"the renderer failed: {(finished.stderr or finished.stdout).strip()[-600:]}")
    record_path = work_dir / f"{output_path.stem}-record.json"

    return json.loads(record_path.read_text(encoding="utf-8"))
