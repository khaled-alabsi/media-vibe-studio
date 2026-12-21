"""Rendering a music clip: the spec is checked and its paths made whole before the renderer starts, and the renderer (Node and
Chromium, the music clip page, FFmpeg) draws every frame and lays the song under the picture. The first group needs no render; the
last case renders for real a clip of 3 seconds at 270 x 480, so it is an integration case and runs with `--integration`."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image

from support import harness

import config

from models.music_clip_errors import MusicClipRenderError
from models.music_clip_errors import MusicClipSpecError
from services import media_probe_service
from services import music_clip_render_service
from services import music_clip_spec_service

RATE = 22050
SONG_SECONDS = 4.0
CLIP_SECONDS = 3.0


def _build_beats() -> dict:
    beat_list = [round(beat * 0.5, 3) for beat in range(int(SONG_SECONDS * 2))]

    return {"seconds": SONG_SECONDS, "tempo": 120.0, "beats": beat_list, "strong_beats": beat_list[::4],
            "loudness_step_seconds": 0.1, "loudness": [0.5] * int(SONG_SECONDS * 10)}


def _build_folder() -> Path:
    """A folder with a song (a click track of 120 a minute), its beats, a face clip and a spec that names them by their names."""

    folder = Path(tempfile.mkdtemp())
    samples = np.zeros(int(RATE * SONG_SECONDS), dtype=np.float32)
    click = (0.6 * np.sin(2 * np.pi * 800 * np.arange(int(RATE * 0.05)) / RATE)).astype(np.float32)
    for beat in range(int(SONG_SECONDS * 2)):
        start = int(beat * 0.5 * RATE)
        samples[start:start + len(click)] += click
    soundfile.write(folder / "song.wav", samples, RATE)
    (folder / "song-beats.json").write_text(json.dumps(_build_beats()), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=256x256:r=25:d=4", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(folder / "face.mp4")], check=True)
    spec = {"song": "song.wav", "beats_file": "song-beats.json", "start": 0, "duration": CLIP_SECONDS, "fps": 10,
            "resolution": [270, 480],
            "scenes": [{"kind": "show", "start": 0, "face": 0}, {"kind": "space", "start": 1.5, "face": 1}],
            "faces": [{"video": "face.mp4", "bottle": "flask", "tint": "#ff2d95"},
                      {"video": "face.mp4", "bottle": "tall", "tint": "#00e5ff"}],
            "drops": [{"at": 1.0, "effect": "lightning"}, {"at": 2.0, "effect": "fire", "seconds": 0.8}]}
    (folder / "spec.json").write_text(json.dumps(spec), encoding="utf-8")

    return folder


def test_the_render_spec_has_whole_paths_the_beats_read_in_and_the_sound_fading_only_under_a_cut_of_the_song():
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    cut = music_clip_render_service.build_render_spec(spec=spec, spec_dir=folder)
    harness.check("the song and the face clips are whole paths", cut["song"] == str((folder / "song.wav").resolve())
                  and [face["video"] for face in cut["faces"]] == [str((folder / "face.mp4").resolve())] * 2, str(cut["faces"]))
    harness.check("the beats are read into the spec and the beats file is no longer named",
                  cut["beats"]["strong_beats"] == [0.0, 2.0] and "beats_file" not in cut, str(cut["beats"]["strong_beats"]))
    harness.check("a clip of 3 s of a 4 s song is a cut: its sound fades", cut["audio_fades"] is True, str(cut["audio_fades"]))
    whole = copy.deepcopy(spec)
    whole["duration"] = SONG_SECONDS
    whole["scenes"][1]["start"] = 1.5
    # the click track clicks at its first moment: a whole song that starts loud would start hard, so it fades
    loud = music_clip_render_service.build_render_spec(spec=whole, spec_dir=folder)
    harness.check("a clip of the whole song that starts loud fades its sound", loud["audio_fades"] is True, "loud")
    harness.check("the render spec can be written as JSON, as the renderer reads it",
                  json.loads(json.dumps(loud))["audio_fades"] is True, "json")
    # Defect: a song the music model cut off at 180 s while it still played was laid under a whole clip unchanged, so the
    # sound started and stopped at full level while the picture faded. Fix: a whole song fades only where its first or
    # last half second is loud; a song that starts and ends quietly is kept as it is.
    samples, _ = soundfile.read(folder / "song.wav")
    quiet_edges = np.concatenate([np.zeros(int(RATE * 0.6), dtype=np.float32), samples[int(RATE * 0.6):-int(RATE * 0.6)],
                                  np.zeros(int(RATE * 0.6), dtype=np.float32)])
    soundfile.write(folder / "song.wav", quiet_edges, RATE)
    harness.check("a clip of the whole song that starts and ends quietly leaves its sound as it is",
                  music_clip_render_service.build_render_spec(spec=whole, spec_dir=folder)["audio_fades"] is False, "whole")
    from_middle = copy.deepcopy(spec)
    from_middle["start"] = 1.0
    harness.check("a clip that starts inside the song fades it too",
                  music_clip_render_service.build_render_spec(spec=from_middle, spec_dir=folder)["audio_fades"] is True, "middle")
    said = copy.deepcopy(whole)
    said["audio_fades"] = True
    harness.check("what the spec says about the fades is kept",
                  music_clip_render_service.build_render_spec(spec=said, spec_dir=folder)["audio_fades"] is True, "said")


NEON_SCENE_KIND_SET = {"billboard", "drive", "booth", "grid", "tvwall", "train", "arcade", "rooftop",  # the neon city's scenes
                       "tunnel", "hologram", "highway", "club"}
STORM_KIND_PART_LIST = [("lighthouse", "heart", "rose", "ship", "coils", "plain"),      # the storm world's scenes, in two
                        ("tornado", "eclipse", "wings", "stones", "dawn")]              # parts that can run side by side
STORM_SCENE_KIND_SET = {kind for part in STORM_KIND_PART_LIST for kind in part}
PAGE_PATH = config.PLAYBOOK_ROOT / "renderer_web" / "music_clip" / "music_clip.html"  # the page that draws every scene


def _list_page_builder_kinds() -> set[str]:
    """The scene kinds the page's own builder table holds, read from that table alone (not from the whole page, whose
    comments name the kinds too)."""

    page_text = PAGE_PATH.read_text(encoding="utf-8")
    table_text = page_text.split("const SCENE_BUILDER_DICT = {", 1)[1].split("};", 1)[0]

    return set(re.findall(r"(\w+):", table_text))


def test_every_scene_kind_the_contract_offers_has_a_builder_in_the_page_the_neon_city_ones_too():
    contract = json.loads(music_clip_spec_service.CONTRACT_PATH.read_text(encoding="utf-8"))
    offered_set = set(contract["scene_kinds"])
    enum_set = set(contract["data_schema"]["properties"]["scenes"]["items"]["properties"]["kind"]["enum"])
    harness.check("the contract offers the neon city's scenes", NEON_SCENE_KIND_SET <= offered_set,
                  str(sorted(NEON_SCENE_KIND_SET - offered_set)))
    harness.check("the contract offers the storm world's scenes", STORM_SCENE_KIND_SET <= offered_set,
                  str(sorted(STORM_SCENE_KIND_SET - offered_set)))
    harness.check("a spec may name every offered kind, and `ghost` as the old name of `space`",
                  enum_set == offered_set | {"ghost"}, str(sorted(enum_set ^ (offered_set | {"ghost"}))))
    builder_set = _list_page_builder_kinds()
    harness.check("the page draws every kind a spec may name", enum_set <= builder_set, str(sorted(enum_set - builder_set)))


def test_a_face_mask_is_made_a_whole_path_and_a_mask_that_is_not_there_is_refused():
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=64x64", "-frames:v", "1",
                    str(folder / "mask.png")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["faces"][1]["mask"] = "mask.png"
    cut = music_clip_render_service.build_render_spec(spec=spec, spec_dir=folder)
    harness.check("the mask is a whole path, and a face with none has none", cut["faces"][1]["mask"]
                  == str((folder / "mask.png").resolve()) and "mask" not in cut["faces"][0], str(cut["faces"]))
    (folder / "mask.png").unlink()
    try:
        music_clip_render_service.build_render_spec(spec=spec, spec_dir=folder)
        harness.check("a missing mask raises", False, "a render spec was made")
    except MusicClipSpecError as refused:
        harness.check("the refusal names the mask that is not there", "mask.png" in str(refused), str(refused))


def test_a_spec_that_is_wrong_or_names_a_file_that_is_not_there_is_refused_before_the_renderer_starts():
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    broken = copy.deepcopy(spec)
    broken["scenes"][0]["kind"] = "disco"
    try:
        music_clip_render_service.build_render_spec(spec=broken, spec_dir=folder)
        harness.check("a wrong spec raises", False, "a render spec was made")
    except MusicClipSpecError as refused:
        harness.check("the refusal lists the problem", "disco" in str(refused), str(refused))
    (folder / "face.mp4").unlink()
    try:
        music_clip_render_service.build_render_spec(spec=spec, spec_dir=folder)
        harness.check("a missing face clip raises", False, "a render spec was made")
    except MusicClipSpecError as refused:
        harness.check("the refusal names the file that is not there", "face.mp4" in str(refused), str(refused))


def test_a_clip_is_rendered_tall_with_the_song_under_it_unchanged_and_a_picture_of_a_second_on_request():
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS                          # the whole song: its sound is laid under the picture as it is
    spec["audio_fades"] = False                              # the click track starts loud, which would fade it by itself
    output_path = folder / "clip.mp4"
    record = music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path,
                                                   work_dir=folder / "work", still_second_list=[1.2])
    facts = media_probe_service.probe_media(path=output_path)
    harness.check("the clip has the spec's size and as many frames as the song lasts at 10 a second",
                  facts["ok"] and (facts["video"]["width"], facts["video"]["height"]) == (270, 480)
                  and record["frames"] == 40, str((facts, record)))
    harness.check("the clip has the song under it, as long as the song", len(facts["audioStreams"]) == 1
                  and abs(facts["duration"] - SONG_SECONDS) < 0.2, str(facts))
    original, _ = soundfile.read(folder / "song.wav")
    decoded_bytes = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output_path), "-f", "f32le", "-ac", "1", "-ar", str(RATE),
                                    "-"], capture_output=True, check=True).stdout
    decoded = np.frombuffer(decoded_bytes, dtype=np.float32)
    length = min(len(original), len(decoded)) - 2000
    # an AAC copy starts a few hundred samples late: the best match inside 2000 samples is the same sound
    best = max(float(np.corrcoef(original[:length], decoded[shift:shift + length])[0, 1]) for shift in range(0, 2000, 50))
    harness.check("the sound is the song's, not changed", best > 0.9, str(best))
    still_list = sorted((folder / "work").glob("clip-t*.png"))
    harness.check("the picture of second 1.2 was written", len(still_list) == 1, str(still_list))
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.2", "-i", str(output_path), "-frames:v", "1", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8)
    harness.check("the frame at 1.2 s is not black", float(frame.mean()) > 3.0, str(float(frame.mean())))


def test_a_check_render_draws_only_its_windows_one_after_another_each_with_its_own_seconds_of_the_song():
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["windows"] = [{"at": 0.2, "seconds": 0.5, "about": "scene 1 (show) start"},
                       {"at": 2.0, "seconds": 0.8, "about": "scene 2 (space) end"}]
    output_path = folder / "check.mp4"
    record = music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    facts = media_probe_service.probe_media(path=output_path)
    harness.check("only the windows' frames were drawn: 5 and 8 at 10 a second", record["frames"] == 13, str(record))
    harness.check("the check lasts the windows' 1.3 s, with sound as long", facts["ok"] and abs(facts["duration"] - 1.3) < 0.15
                  and len(facts["audioStreams"]) == 1, str(facts))
    original, _ = soundfile.read(folder / "song.wav")
    decoded_bytes = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output_path), "-f", "f32le", "-ac", "1", "-ar", str(RATE),
                                    "-"], capture_output=True, check=True).stdout
    decoded = np.frombuffer(decoded_bytes, dtype=np.float32)
    second_window = decoded[int(0.5 * RATE):int(1.3 * RATE)]
    # the click track clicks every half second: the second window's sound is the song from 2.0 s, so it clicks 0.5 s into
    # the window (the click at its very start is faded in) and is quiet between; an AAC copy starts a few hundred samples late
    click_at = int(0.5 * RATE)
    click_level = float(np.abs(second_window[click_at - 200:click_at + 1500]).max())
    quiet_level = float(np.abs(second_window[int(0.2 * RATE):int(0.4 * RATE)]).max())
    harness.check("the second window plays the song's own seconds from 2.0 s: clicks where the song clicks",
                  click_level > 0.1 and quiet_level < click_level / 4, str((click_level, quiet_level)))


def test_a_second_render_of_the_same_face_clips_reuses_their_webm_copies_defect():
    # Defect: every render into a new work folder turned each whole-song face and mask clip into WebM again (about 8 min for
    # five clips), so a 6 s check render ran past its time limit and was stopped. The WebM copies now live in a shared
    # folder, named by the clip's path, size and change time, and a later render reuses them.
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    cache_dir = folder / "webm-cache"
    old_cache_dir = os.environ.get(music_clip_render_service.WEBM_CACHE_ENV)
    os.environ[music_clip_render_service.WEBM_CACHE_ENV] = str(cache_dir)
    try:
        first_record = music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=folder / "first.mp4",
                                                             work_dir=folder / "work-first")
        second_record = music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=folder / "second.mp4",
                                                              work_dir=folder / "work-second")
    finally:
        if old_cache_dir is None:
            del os.environ[music_clip_render_service.WEBM_CACHE_ENV]
        else:
            os.environ[music_clip_render_service.WEBM_CACHE_ENV] = old_cache_dir
    harness.check("the first render made the face clip's WebM once, for both faces that name it",
                  first_record.get("face_clips_made") == 1 and first_record.get("face_clips_reused") == 1, str(first_record))
    harness.check("the second render, in another work folder, made none and reused both",
                  second_record.get("face_clips_made") == 0 and second_record.get("face_clips_reused") == 2, str(second_record))
    harness.check("the WebM copy sits in the shared folder", len(list(cache_dir.glob("*.webm"))) == 1,
                  str(list(cache_dir.glob("*"))))


def test_a_clip_opens_from_black_and_never_on_a_full_bright_frame_defect():
    # Defect: a whole song's clip opened at full brightness on its first frame, a flash before the scene settled, while
    # its sound faded in: the picture started hard.
    # Fix: the picture fades in from black with the sound, over a share of the clip's length.
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["drops"] = []
    output_path = folder / "opening.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    brightness_list = []
    for second in (0.0, 0.8):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        brightness_list.append(float(np.frombuffer(frame_bytes, dtype=np.uint8).mean()))
    harness.check("the first frame is far darker than the scene once it has faded in",
                  brightness_list[0] < 0.2 * brightness_list[1], str(brightness_list))


def test_the_neon_city_scenes_render_her_face_half_and_full_body_with_a_mask_and_a_crack_hides_her():
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=64x112", "-frames:v", "1",
                    str(folder / "mask.png")], check=True)
    base_spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    all_kind_list = sorted(NEON_SCENE_KIND_SET)
    # six scenes to a clip, so each lasts about two thirds of a second and its frame at 0.25 s is past the fade between
    # scenes (twelve in one 4 s clip put that frame inside the fade)
    half = (len(all_kind_list) + 1) // 2
    for part, kind_list in enumerate([all_kind_list[:half], all_kind_list[half:]]):
        spec = copy.deepcopy(base_spec)
        spec["duration"] = SONG_SECONDS
        spec["scenes"] = [{"kind": kind, "start": round(index * SONG_SECONDS / len(kind_list), 3), "face": index % 2}
                          for index, kind in enumerate(kind_list)]
        spec["faces"][1]["mask"] = "mask.png"
        spec["drops"] = [{"at": 3.6, "effect": "crack"}]
        output_path = folder / f"neon-{part}.mp4"
        second_list = [scene["start"] + 0.25 for scene in spec["scenes"]]
        record = music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path,
                                                       work_dir=folder / f"work-{part}", still_second_list=second_list)
        harness.check("every frame of the song was drawn", record["frames"] == 40, str(record))
        _check_scenes_draw(output_path=output_path, second_list=second_list, kind_list=kind_list)


def test_the_train_window_behind_her_shows_a_lit_carriage_never_a_dark_box_defect():
    # defect: her train window was a plain dark pane, so a dark box showed round her half body inside the lit window
    # fix: her window shows the same lit empty carriage as every other window, and her masked clip stands in front of it
    # her mask here is black everywhere, so only the window behind her shows; the dark pane was #2a1a1a, a dark red
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=64x112", "-frames:v", "1",
                    str(folder / "mask.png")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["scenes"] = [{"kind": "train", "start": 0, "face": 1}]
    spec["faces"][1]["mask"] = "mask.png"
    spec["drops"] = []
    output_path = folder / "train.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(480, 270, 3).astype(int)
    # her window sits at about x 80 to 179 and y 162 to 252 of this 270 x 480 frame; its inside, away from the frame
    window_inside = frame[180:235, 100:160]
    harness.check("her window is lit, never a dark pane", float(window_inside.mean()) > 50.0, str(float(window_inside.mean())))


def test_the_arcade_fills_the_frame_and_is_never_mostly_black_defect():
    # defect: the arcade's cabinets took a narrow band, and the frame above and below them was plain black, 61% of it
    # fix: a wall of glowing game tiles behind the cabinets and neon strips on a glossy floor fill the frame
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["scenes"] = [{"kind": "arcade", "start": 0, "face": 0}]
    spec["drops"] = []
    output_path = folder / "arcade.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    for second in (0.5, 2.5):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
        black_share = float((frame.max(axis=1) < 14).mean())
        harness.check(f"at {second} s under a third of the arcade frame is plain black", black_share < 0.33, str(black_share))


def test_the_highway_road_and_the_space_sky_are_never_mostly_plain_black_defect():
    # defect: the highway's road was plain black over more than half the frame, and the space scene's sky over nine
    # tenths of it (pixels under 8 of 255 in a whole video: 57% and 92%)
    # fix: a wet road with the trails' glow, rails and street light pools; a sky with clouds of colour and far stars
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["scenes"] = [{"kind": "highway", "start": 0, "face": 0}, {"kind": "space", "start": 2.0, "face": 0}]
    spec["drops"] = []
    output_path = folder / "dark.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    for second, kind in ((1.0, "highway"), (2.8, "space")):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
        black_share = float((frame.max(axis=1) < 8).mean())
        harness.check(f"under a third of the {kind} frame is plain black", black_share < 0.33, f"{kind}: {black_share}")


MOSTLY_BLACK_SHARE = 0.45     # the style refuses a frame that is mostly plain black; kept under half with a margin
PLAIN_BLACK_LEVEL = 16        # a pixel whose every colour is under 16 of 255, as the final critic measures plain black
BLACK_BAND_SHARE = 0.08       # a plain black band across the bottom: the final critic refused bands of 11 to 16% (rule 4)


def _read_frame(output_path: Path, second: float) -> np.ndarray:
    """One frame of a rendered clip as rows of pixels, each red, green and blue."""

    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout

    return np.frombuffer(frame_bytes, dtype=np.uint8).reshape(480, 270, 3).astype(int)


def _build_green_face_folder() -> Path:
    """The test folder with a plain green face clip and a white mask, so every pixel of her is pure green."""

    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "green.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=64x112", "-frames:v", "1",
                    str(folder / "mask.png")], check=True)

    return folder


def _measure_show_through(frame: np.ndarray) -> tuple[float, int]:
    """The share of the inner part of her green picture where another colour shows (coloured light over 40 of 255), and
    how many of her pixels were found."""

    is_green = frame[:, :, 1] > 2 * (frame[:, :, 0] + frame[:, :, 2]) + 40
    row_array, column_array = np.nonzero(is_green)
    if len(row_array) == 0:
        return 0.0, 0
    top, bottom = np.percentile(row_array, [10, 90]).astype(int)
    left, right = np.percentile(column_array, [10, 90]).astype(int)
    inner = frame[top:bottom + 1, left:right + 1]
    red, blue = inner[:, :, 0], inner[:, :, 2]
    # her own glitch adds grey sparkle (red and blue equal, at most about 38 of 255), which is no other colour; a rain
    # streak, a window or a beam adds red and blue unequally, or both past the sparkle (a magenta stage beam at its
    # beat peak adds about 66 red and 56 blue)
    is_other = (np.maximum(red, blue) > 40) & ((np.abs(red - blue) > 25) | (np.minimum(red, blue) > 48))
    other_share = float(is_other.mean())

    return other_share, len(row_array)


def test_every_neon_scene_keeps_its_frame_from_being_mostly_plain_black_defect():
    # defect: the billboard opening was 60% plain black (a dark tower and street), and the club had a black band over the
    # bottom 28% of the frame below its stage; the hologram and the booth were over half black too
    # fix: lit tower faces, a lit haze and glossy floors catching the neon, and a floor in front of the club's stage
    _check_never_mostly_black(kind_list=sorted(NEON_SCENE_KIND_SET))


def test_the_storm_scenes_part_1_draw_and_are_never_mostly_plain_black():
    _check_never_mostly_black(kind_list=STORM_KIND_PART_LIST[0])


def test_the_storm_scenes_part_2_draw_and_are_never_mostly_plain_black():
    _check_never_mostly_black(kind_list=STORM_KIND_PART_LIST[1])


def test_nothing_of_the_storm_lies_over_her_part_1():
    _check_nothing_lies_over_her(kind_list=("ship", "coils", "plain", "tornado"))        # she is cut out by a mask in these


def test_nothing_of_the_storm_lies_over_her_part_2():
    _check_nothing_lies_over_her(kind_list=("eclipse", "wings", "stones", "dawn"))


def _check_nothing_lies_over_her(kind_list: tuple[str, ...]) -> None:
    """The style: nothing crosses the singer. Her picture is plain green here, so any other colour inside it is a thing in
    front of her: a beam, a bolt, a raindrop, an ember."""

    folder = _build_green_face_folder()
    base_spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    for kind in kind_list:
        spec = copy.deepcopy(base_spec)
        spec["duration"] = SONG_SECONDS
        spec["scenes"] = [{"kind": kind, "start": 0, "face": 0}]
        spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff", "mask": "mask.png"}]
        spec["drops"] = []
        spec["windows"] = [{"at": 1.0, "seconds": 0.3, "about": "early"}, {"at": 2.0, "seconds": 0.4, "about": "on a strong beat"},
                           {"at": 3.0, "seconds": 0.3, "about": "late"}]
        output_path = folder / f"{kind}.mp4"
        music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / f"w-{kind}")
        # from 0.1 s: a clip opens from black, so its first frame shows nothing
        measure_list = [_measure_show_through(_read_frame(output_path, tenth / 10)) for tenth in range(1, 10)]
        harness.check(f"{kind}: her picture is found in every frame", min(count for _, count in measure_list) > 200, str(measure_list))
        harness.check(f"{kind}: nothing lies over her picture", max(share for share, _ in measure_list) < 0.02,
                      f"{kind}: {[round(share, 3) for share, _ in measure_list]}")


def _check_never_mostly_black(kind_list: tuple[str, ...] | list[str]) -> None:
    """Each scene kind drawn on its own: at its start, middle and end no frame is mostly plain black, and none has a
    plain black band across it."""

    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x404040:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "dim.mp4")], check=True)
    base_spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    for kind in kind_list:
        spec = copy.deepcopy(base_spec)
        # 3 s, so its last check (2.5 s) sees the camera's end view and stays clear of the clip's own closing fade
        spec["duration"] = 3.0
        spec["scenes"] = [{"kind": kind, "start": 0, "face": 0}]
        spec["faces"] = [{"video": "dim.mp4", "tint": "#ffffff"}]
        spec["drops"] = []
        output_path = folder / f"{kind}.mp4"
        music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / f"w-{kind}")
        # the scene's start, middle and last moment: a camera move ends on a new view (the car seen head-on, its dark front
        # a black band), which the first two never show
        for second in (0.6, 1.4, 2.5):
            frame = _read_frame(output_path, second)
            black_share = float((frame.max(axis=2) < PLAIN_BLACK_LEVEL).mean())
            harness.check(f"at {second} s the {kind} frame is not mostly plain black", black_share < MOSTLY_BLACK_SHARE,
                          f"{kind} at {second} s: {black_share:.2f}")
            # an empty band across the frame (the constitution's rule 4): the longest run of rows almost wholly plain
            # black, at the bottom or across the middle (a rooftop's dark slab)
            is_black_row = (frame.max(axis=2) < PLAIN_BLACK_LEVEL).mean(axis=1) > 0.9
            longest_run = run = 0
            for is_black in is_black_row:
                run = run + 1 if is_black else 0
                longest_run = max(longest_run, run)
            band_share = longest_run / len(is_black_row)
            harness.check(f"at {second} s the {kind} frame has no plain black band across it",
                          band_share < BLACK_BAND_SHARE, f"{kind} at {second} s: band {band_share:.2f}")


def test_no_line_pattern_runs_across_her_face_on_a_screen_defect():
    # defect: screens holding her face (the TV wall, the arcade, the tunnel, the hologram) drew dark scan lines every 4
    # pixels across her face, and a reviewer refused them as lines over her face
    # fix: the screens hide her face's details with fine moving grain instead, which draws no line
    folder = _build_green_face_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["scenes"] = [{"kind": "tunnel", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff"}]
    spec["drops"] = []
    output_path = folder / "tunnel.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    frame = _read_frame(output_path, 2.2)
    is_green = frame[:, :, 1] > 2 * (frame[:, :, 0] + frame[:, :, 2]) + 40
    green_row_list = [frame[row, is_green[row], 1].mean() for row in range(frame.shape[0]) if is_green[row].sum() >= 20]
    harness.check("her face is on the tunnel's screen", len(green_row_list) >= 20, str(len(green_row_list)))
    step_array = np.abs(np.diff(green_row_list)) / np.mean(green_row_list)
    harness.check("no row of her face is darker than the row beside it by a line's step", float(np.median(step_array)) < 0.08,
                  f"median step between rows: {float(np.median(step_array)):.3f}")


def test_the_scene_behind_her_never_shows_through_her_when_she_flickers_or_is_lit_defect():
    # defect: the hologram flickered by turning her see-through on strong beats, so the city's windows and the rain
    # showed through her face; in the club a stage light's beam stood in front of her and lay over her body
    # fix: she flickers by brightness and a glitch only, never by turning see-through, and the club's lights stand behind
    # her, with a desk in front of her that hides where her half body ends
    # 1. a see-through flicker over a dark street only darkens her in a test frame, so the page's own code is read: her
    # picture's opacity is set nowhere but on the mirror image the TV wall shows of her
    page_text = PAGE_PATH.read_text(encoding="utf-8")
    opacity_line_list = re.findall(r"(\w+)\.material\.uniforms\.opacity\.value = [^;]+;", page_text)
    harness.check("her picture is never made see-through by a flicker or a beat, only the mirror image is",
                  opacity_line_list == ["reflection"], str(opacity_line_list))

    # 2. in the club, the booth and the hologram, nothing lies over her picture at any moment around a strong beat
    # (2.0 s), when the lights flare: a stage beam lay over her body in the club, and a rain streak ran down her face in
    # the booth
    folder = _build_green_face_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff", "mask": "mask.png"}]
    spec["drops"] = []
    for kind in ("club", "booth", "hologram"):
        spec["scenes"] = [{"kind": kind, "start": 0, "face": 0}]
        output_path = folder / f"{kind}.mp4"
        music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / f"w-{kind}")
        share_list = []
        for tenth in range(15, 26):
            other_share, green_count = _measure_show_through(_read_frame(output_path, tenth / 10))
            harness.check(f"{kind} at {tenth / 10} s: her picture is found", green_count > 200, str(green_count))
            share_list.append(round(other_share, 3))
        harness.check(f"in the {kind} nothing lies over her picture around a strong beat", max(share_list) < 0.02,
                      f"{kind}: {share_list}")


def _check_scenes_draw(output_path: Path,
                       second_list: list[float],
                       kind_list: list[str]) -> None:
    for second, kind in zip(second_list, kind_list):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frame = np.frombuffer(frame_bytes, dtype=np.uint8)
        harness.check(f"the {kind} scene draws something", float(frame.mean()) > 3.0, f"{kind}: {float(frame.mean())}")


def test_the_arcade_shows_her_face_from_its_first_second_to_its_last_defect():
    # Defect: the arcade drew her face on one cabinet the camera reached only in the scene's last seconds, and colour
    # bars on the other six, so most of a 15 s arcade scene showed no singer.
    # Fix: every cabinet screen plays her face, each lightly tinted, so she is on screen for the whole scene.
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "green.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "arcade", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff"}]
    spec["drops"] = []
    output_path = folder / "arcade.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    # seconds clear of the clip's fade in and fade out, at the scene's start, middle and end
    for second in (0.8, SONG_SECONDS / 2, SONG_SECONDS - 0.8):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
        green_share = float((frame[:, 1] > 2 * (frame[:, 0] + frame[:, 2]) + 40).mean())
        harness.check(f"her face is on screen at {second} s of the arcade", green_share > 0.01, f"{second}: {green_share}")


def test_the_grid_floor_never_covers_her_legs_defect():
    # Defect: on the glowing grid her legs vanished below the floor's far line for part of the scene, then her feet came
    # back: the see-through floor was sometimes drawn after her picture, which writes no depth, and painted over it.
    # Fix: every see-through thing lying flat is drawn before the rest of the scene.
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "green.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "grid", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff"}]
    spec["drops"] = []
    output_path = folder / "grid.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    # her square green stand-in shows whole, as tall as it is wide, at the scene's start, middle and end
    for second in (0.8, SONG_SECONDS / 2, SONG_SECONDS - 0.8):
        frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output_path), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(480, 270, 3).astype(int)
        is_green = frame[:, :, 1] > 2 * (frame[:, :, 0] + frame[:, :, 2]) + 40
        row_list, column_list = np.nonzero(is_green)
        height = int(row_list.max() - row_list.min() + 1) if len(row_list) else 0
        width = int(column_list.max() - column_list.min() + 1) if len(column_list) else 1
        harness.check(f"her stand-in shows whole on the grid at {second} s", height >= 0.85 * width,
                      f"{second}: {height} high, {width} wide")


def test_a_still_drawn_after_a_crack_does_not_hide_her_face_before_the_crack_defect():
    # Defect: a crack hid her face for the rest of its scene and never showed it again, so a still taken after the
    # crack, drawn before the video, left a whole TV wall scene of the video with no face before the crack too.
    # Fix: every frame decides again whether the crack has carried her away, from that frame's own time.
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "green.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "tvwall", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff"}]
    spec["drops"] = [{"at": 2.0, "effect": "crack"}]
    output_path = folder / "tvwall.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work",
                                          still_second_list=[3.7])
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.0", "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
    green_share = float((frame[:, 1] > 2 * (frame[:, 0] + frame[:, 2]) + 40).mean())
    harness.check("her face is on the TV wall before the crack", green_share > 0.01, str(green_share))


def test_the_falling_pieces_of_a_crack_carry_her_face_defect():
    # Defect: the pieces of a broken screen showed the scene with her face already hidden, so they fell as dark glass
    # and she was gone before the pieces fell.
    # Fix: the picture the pieces show is taken with her face shown, and only the scene behind them hides her.
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=4", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(folder / "green.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "tvwall", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "green.mp4", "tint": "#ffffff"}]
    spec["drops"] = [{"at": 0.8, "effect": "crack"}]
    output_path = folder / "tvwall.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    # the crack holds 1.4 s, so its pieces fall from 2.2 s on
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2.5", "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
    green_share = float((frame[:, 1] > 2 * (frame[:, 0] + frame[:, 2]) + 40).mean())
    harness.check("the falling pieces show her face", green_share > 0.005, str(green_share))


def test_a_video_model_shot_fills_the_frame_and_plays_from_its_scene_start():
    # a shot clip green for its first 2 s and red after; its scene starts at 2 s of the song, so a shot that played at
    # the song's time would show red there
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x448:r=25:d=2", "-f", "lavfi",
                    "-i", "color=0xff0000:s=256x448:r=25:d=2", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map",
                    "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(folder / "shot.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "show", "start": 0, "face": 0}, {"kind": "shot", "start": 2.0, "face": 2}]
    spec["faces"].append({"video": "shot.mp4", "tint": "#ffffff"})   # every face entry has a tint; a shot shows none
    spec["drops"] = []
    output_path = folder / "shot-clip.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2.8", "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
    green_share = float((frame[:, 1] > 2 * (frame[:, 0] + frame[:, 2]) + 40).mean())
    harness.check("the shot fills the frame with its own first seconds 0.8 s into its scene", green_share > 0.8,
                  str(green_share))


def test_a_looped_face_clip_plays_back_and_forth_instead_of_jumping_to_its_start_defect():
    # defect: a face clip shorter than the song jumped back to its first frame at its end, so her pose jumped
    # fix: `loop_faces` plays the clip forward, then backward, then forward again, with no jump
    # the face clip is green for 1 s, then red for 1 s; at 2.5 s a back-and-forth loop is in its red second again,
    # while a jump to the start would be in its green second
    folder = _build_folder()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x00ff00:s=256x256:r=25:d=1", "-f", "lavfi",
                    "-i", "color=0xff0000:s=256x256:r=25:d=1", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map",
                    "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(folder / "loop.mp4")], check=True)
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["loop_faces"] = True
    spec["scenes"] = [{"kind": "space", "start": 0, "face": 0}]
    spec["faces"] = [{"video": "loop.mp4", "tint": "#ffffff"}]
    spec["drops"] = []
    output_path = folder / "loop-clip.mp4"
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=output_path, work_dir=folder / "work")
    frame_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2.5", "-i", str(output_path), "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(frame_bytes, dtype=np.uint8).reshape(-1, 3).astype(int)
    green_count = int((frame[:, 1] > 2 * (frame[:, 0] + frame[:, 2]) + 40).sum())
    red_count = int((frame[:, 0] > 2 * (frame[:, 1] + frame[:, 2]) + 40).sum())
    harness.check("2.5 s into the clip the face shows its red second, played backward", red_count > 50 and green_count < 10,
                  f"red {red_count}, green {green_count}")


def test_each_lightning_drop_draws_its_own_bolts_defect():
    # Defect: a song's lightning drops all drew the same two bolts at the same places, so the strikes looked like one
    # picture shown again and again. Each lightning drop now gets a pair of bolts of its own.
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["duration"] = SONG_SECONDS
    spec["scenes"] = [{"kind": "space", "start": 0, "face": 0}]
    spec["drops"] = [{"at": 0.66, "effect": "lightning"}, {"at": 2.46, "effect": "lightning"}]
    spec["windows"] = [{"at": 0.6, "seconds": 0.2, "about": "the first strike"}]    # the stills show the strikes; few frames are drawn
    music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=folder / "bolts.mp4",
                                          work_dir=folder / "work", still_second_list=[0.7, 2.5])
    still_path_list = sorted((folder / "work").glob("bolts-t*.png"))
    harness.check("a picture of each strike was written", len(still_path_list) == 2, str(still_path_list))
    bolt_mask_list = []
    for still_path in still_path_list:
        frame = np.asarray(Image.open(still_path).convert("L"), dtype=float)
        sky = frame[:int(frame.shape[0] * 0.28)]                 # a bolt runs from the frame's top to 22% above its middle
        bolt_mask_list.append(sky > np.median(sky) + 60)
    pixel_count_list = [int(mask.sum()) for mask in bolt_mask_list]
    shared = int((bolt_mask_list[0] & bolt_mask_list[1]).sum())
    harness.check("both strikes show bolts", min(pixel_count_list) > 50, str(pixel_count_list))
    harness.check("the two strikes share less than half of their bolts' pixels", shared < 0.5 * min(pixel_count_list),
                  str((pixel_count_list, shared)))


def test_a_renderer_that_fails_is_a_render_error_with_its_last_words():
    folder = _build_folder()
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    spec["faces"][0]["video"] = "not-a-video.mp4"
    (folder / "not-a-video.mp4").write_bytes(b"this is no video")
    try:
        music_clip_render_service.render_clip(spec=spec, spec_dir=folder, output_path=folder / "clip.mp4", work_dir=folder / "work")
        harness.check("a face clip that is no video raises", False, "a clip was made")
    except MusicClipRenderError as refused:
        harness.check("the refusal says the renderer failed and holds its words", "the renderer failed" in str(refused), str(refused))
