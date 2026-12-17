"""Feature: the fast preview plays a game scene's own sound like the full video: a `screen_recording` scene with
`film_sound` gets its recording's sound laid into the preview's voice, and the project's background music is off while the
scene lasts. A project with no such scene is made exactly as before."""

import copy
import json
import subprocess
import sys

import numpy as np
import pytest

import preview_video_service
import project_store
import repo_paths
from test_preview_video import GAPS, RATE, _BaseFakeSpeaker, _fake_speak

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from models.film_sound_plan import FilmSoundPlanSpec  # noqa: E402
from models.film_sound_plan import FilmSoundSegmentSpec  # noqa: E402
from services import film_sound_service  # noqa: E402
from services import music_bed_service  # noqa: E402


@pytest.fixture(autouse=True)
def _no_old_jobs():
    preview_video_service.JOB_DICT.clear()
    preview_video_service.THREAD_DICT.clear()


def _make_game_project(projects_dir, is_film_sound_on: bool) -> dict:
    """The opening card, and a screen recording scene of the tool's own example, one animation of words per event group."""

    project = project_store.create_project(projects_dir=projects_dir, project_name="A game played", kind="long", owner="admin")
    project["scenes"][0]["animations"] = [{"words": "Here is the game.", "mood": "happy", "events": [{"action": "show", "targets": []}]}]
    contract = json.loads((repo_paths.TEMPLATES_DIR / "screen_recording.contract.json").read_text(encoding="utf-8"))
    data = {**copy.deepcopy(contract["example"]["data"]), "film_sound": is_film_sound_on}
    animation_count = max(event["animation"] for event in contract["example"]["events"])
    animation_list = [{"words": f"Part {number} of the play.", "mood": "happy", "events": []} for number in range(1, animation_count + 1)]
    for event in contract["example"]["events"]:
        animation_list[event["animation"] - 1]["events"].append({key: value for key, value in event.items() if key != "animation"})
    project["scenes"].append({"id": "scene-2", "title": "The play", "template": "screen_recording", "data": data,
                              "animations": animation_list})

    return project


class _FakeSpeaker(_BaseFakeSpeaker):
    speak = staticmethod(_fake_speak)
    read_gaps = staticmethod(lambda: GAPS)
    read_lead_in = staticmethod(lambda project: 0.0)
    read_check = staticmethod(lambda: None)


def _make_preview_with_fakes(tmp_path, monkeypatch, is_film_sound_on: bool) -> dict:
    """Make the game project's preview with the voice, the drawing and the join replaced; give me what `_join` was handed."""

    project = _make_game_project(projects_dir=tmp_path, is_film_sound_on=is_film_sound_on)
    joined: dict = {}

    def fake_join(**kwargs):
        joined.update(kwargs)
        kwargs["video_path"].write_bytes(b"mp4")

    monkeypatch.setattr(preview_video_service, "Speaker", _FakeSpeaker)
    monkeypatch.setattr(preview_video_service, "_render_clip", lambda timeline, style, clip_path, work_dir: clip_path.write_bytes(b"clip"))
    monkeypatch.setattr(preview_video_service, "_join", fake_join)
    monkeypatch.setattr(film_sound_service, "has_audio_track", lambda film_file: True)
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    return joined


def test_a_scene_with_the_recordings_sound_gives_the_join_a_plan_with_the_scenes_whole_length_off_the_music(tmp_path, monkeypatch):
    joined = _make_preview_with_fakes(tmp_path=tmp_path, monkeypatch=monkeypatch, is_film_sound_on=True)

    plan = joined["film_sound_plan"]
    total_seconds = len(joined["track"]) / RATE
    assert plan is not None and len(plan.segment_list) >= 1
    window_start, window_end = plan.quiet_window_list[0]
    assert window_end == pytest.approx(total_seconds, abs=0.01), "the scene is the last one, so its window ends where the video does"
    assert 0.0 < window_start < window_end, "the opening card before it keeps the music"
    assert plan.segment_list[0].film_file.name == "screen-recording.mp4", str(plan.segment_list[0].film_file)
    assert len(joined["voice_samples"]) == len(joined["track"]), "the recording ducks under the narration alone, as long as the sound"


def test_a_project_with_no_recording_sound_is_joined_with_no_plan(tmp_path, monkeypatch):
    joined = _make_preview_with_fakes(tmp_path=tmp_path, monkeypatch=monkeypatch, is_film_sound_on=False)

    assert joined["film_sound_plan"] is None


def _join_with_fakes(tmp_path, monkeypatch, plan) -> dict:
    """Run `_join` with FFmpeg and the sound steps replaced; give me what each was handed."""

    asked: dict = {"ffmpeg": []}
    work_dir = tmp_path / "work"
    track = np.zeros(RATE * 2, dtype=np.float32)

    def fake_music_bed(request):
        asked["music_request"] = request
        request.output_file.write_bytes(b"music")

        return request.output_file

    def fake_lay(mix_file, output_file, plan, voice_samples, voice_rate):
        asked["lay"] = {"mix_file": mix_file, "plan": plan, "voice_rate": voice_rate, "voice_length": len(voice_samples)}
        output_file.write_bytes(b"film")

        return output_file

    def fake_run(command, **kwargs):
        asked["ffmpeg"].append(command)
        with open(command[-1], "wb") as partial_file:
            partial_file.write(b"mp4")

        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(music_bed_service, "find_music_track", lambda track_id: tmp_path / "music.wav")
    monkeypatch.setattr(music_bed_service, "build_music_bed", fake_music_bed)
    monkeypatch.setattr(film_sound_service, "add_film_sound", fake_lay)
    monkeypatch.setattr(preview_video_service.subprocess, "run", fake_run)
    preview_video_service._join(clip_list=[tmp_path / "clip.mp4"], track=track, video_path=tmp_path / "preview.mp4", work_dir=work_dir,
                                music="calm-ambient-pad-loop", film_sound_plan=plan, voice_samples=track)

    return asked


def _build_plan() -> FilmSoundPlanSpec:
    segment = FilmSoundSegmentSpec(video_start_s=0.5, video_end_s=1.5, film_file=repo_paths.D2V_DIR / "assets" / "samples" / "screen-recording.mp4",
                                   film_start_s=0.0, speed=1.0, level_db=0.0)

    return FilmSoundPlanSpec(segment_list=(segment,), quiet_window_list=((0.5, 1.5),))


def test_the_join_turns_the_music_off_in_the_plans_window_and_lays_the_recordings_sound_into_the_video(tmp_path, monkeypatch):
    plan = _build_plan()

    asked = _join_with_fakes(tmp_path=tmp_path, monkeypatch=monkeypatch, plan=plan)

    assert asked["music_request"].quiet_window_list == ((0.5, 1.5),), "the music mix is asked to be off in the window"
    assert asked["lay"]["plan"] is plan and asked["lay"]["mix_file"].name == "voice-music.wav", "the film sound goes into the music mix"
    assert asked["lay"]["voice_rate"] == RATE and asked["lay"]["voice_length"] == RATE * 2
    joined_command = " ".join(str(part) for part in asked["ffmpeg"][-1])
    assert "voice-film.wav" in joined_command, "the video's sound is the mix with the recording's sound in it"


def test_the_join_with_no_plan_is_the_same_as_before(tmp_path, monkeypatch):
    asked = _join_with_fakes(tmp_path=tmp_path, monkeypatch=monkeypatch, plan=None)

    assert asked["music_request"].quiet_window_list == (), "the music is on the whole video"
    assert "lay" not in asked, "nothing is laid when no scene asks for it"
    assert "voice-music.wav" in " ".join(str(part) for part in asked["ffmpeg"][-1])
