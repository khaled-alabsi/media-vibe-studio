"""Rendering a music clip: the spec is checked and its paths made whole before the renderer starts, and the renderer (Node and
Chromium, the music clip page, FFmpeg) draws every frame and lays the song under the picture. The first group needs no render; the
last case renders for real a clip of 3 seconds at 270 x 480, so it is an integration case and runs with `--integration`."""

from __future__ import annotations

import copy
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models.music_clip_errors import MusicClipRenderError
from models.music_clip_errors import MusicClipSpecError
from services import media_probe_service
from services import music_clip_render_service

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
    harness.check("a clip of the whole song leaves its sound as it is",
                  music_clip_render_service.build_render_spec(spec=whole, spec_dir=folder)["audio_fades"] is False, "whole")
    from_middle = copy.deepcopy(spec)
    from_middle["start"] = 1.0
    harness.check("a clip that starts inside the song fades it too",
                  music_clip_render_service.build_render_spec(spec=from_middle, spec_dir=folder)["audio_fades"] is True, "middle")
    said = copy.deepcopy(whole)
    said["audio_fades"] = True
    harness.check("what the spec says about the fades is kept",
                  music_clip_render_service.build_render_spec(spec=said, spec_dir=folder)["audio_fades"] is True, "said")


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
