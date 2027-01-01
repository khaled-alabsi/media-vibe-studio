"""The person's own recordings as a video's background music (`musicRecordings` in a project): one recording goes on quietly
from the word where its own scene stopped playing it, and two or more are the music of the whole video.

The cases lay short made-up sounds with the service's own function and check the project's refusals and how the choice reaches
the build; no case starts FFmpeg."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from support import harness

from services import recording_music_service
from services import studio_project_service
from services import video_assembly_service

RATE = 100                                                    # samples a second: enough to read a level at a second
VIDEO_SECONDS = 60.0


def _make_ramp(seconds: float) -> np.ndarray:
    """A sound whose every sample says its own second, so a reader sees which part of it plays."""

    return (np.arange(int(seconds * RATE)) / RATE).astype(np.float32)


def _make_level(seconds: float,
                level: float) -> np.ndarray:
    return np.full(int(seconds * RATE), level, dtype=np.float32)


def _make_project(recording_list: list,
                  line_recording: str = "") -> dict:
    animation = {"words": "He sings.", "recording": line_recording} if line_recording else {"words": "He sings."}

    return {"music": "", "musicRecordings": recording_list, "scenes": [{"title": "The song", "animations": [animation]}]}


def test_one_recording_goes_on_from_the_second_its_scene_stopped_playing_it():
    # the scene plays the file's seconds 100 to 112 from second 20 of the video on
    laid = recording_music_service.build_going_on_music(recording=_make_ramp(200.0), library=_make_level(30.0, 0.5),
                                                     first_play=(20.0, 100.0, 112.0), seconds=VIDEO_SECONDS, rate=RATE)
    harness.check("the track is as long as the video", len(laid) == int(VIDEO_SECONDS * RATE), str(len(laid)))
    harness.check("the library's music plays before the song", abs(laid[10 * RATE] - 0.5) < 0.01, str(laid[10 * RATE]))
    harness.check("the track is silent while the song plays in its scene", float(np.abs(laid[21 * RATE:32 * RATE]).max()) == 0.0,
                  str(laid[21 * RATE:32 * RATE].max()))
    harness.check("8 s after the song's scene part the file is at its second 120", abs(laid[40 * RATE] - 120.0) < 0.05, str(laid[40 * RATE]))
    harness.check("it does not start at full level", laid[32 * RATE + 10] < 20.0, str(laid[32 * RATE + 10]))


def test_one_recording_shorter_than_the_rest_of_the_video_starts_again():
    laid = recording_music_service.build_going_on_music(recording=_make_level(20.0, 0.8), library=None,
                                                     first_play=(5.0, 2.0, 10.0), seconds=VIDEO_SECONDS, rate=RATE)
    harness.check("before the song there is no music", float(np.abs(laid[:5 * RATE]).max()) == 0.0, str(laid[:5 * RATE].max()))
    harness.check("the last seconds hold the song too", float(laid[17 * RATE:].min()) > 0.5, str(laid[17 * RATE:].min()))


def test_two_recordings_are_the_music_of_the_whole_video():
    laid = recording_music_service.build_whole_video_music(recording_list=[_make_level(20.0, 0.3), _make_level(25.0, 0.6)],
                                                          seconds=VIDEO_SECONDS, rate=RATE)
    harness.check("the track is as long as the video", len(laid) == int(VIDEO_SECONDS * RATE), str(len(laid)))
    harness.check("the first song opens it, then the second, then the first again",
                  [round(float(laid[second * RATE]), 2) for second in (5, 30, 50)] == [0.3, 0.6, 0.3], str(laid[::500]))
    harness.check("no moment is silent", float(laid.min()) > 0.25, str(laid.min()))


def test_the_first_play_is_found_in_the_videos_seconds():
    scene_list = [{"start": 0.0, "animations": [{"start": 0.5, "text": "The narrator."}]},
                  {"start": 30.0, "animations": [{"start": 0.0, "text": "He sang."},
                                                 {"start": 4.0, "text": "Rachel.", "recording": "resource:song.mp3@117.9-129.9"}]}]
    found = recording_music_service.find_first_play(file_name="song.mp3", scene_list=scene_list)
    harness.check("scene start and line start are added, the file's seconds are read", found == (34.0, 117.9, 129.9), str(found))
    harness.check("a file no line plays has none", recording_music_service.find_first_play(file_name="other.mp3", scene_list=scene_list) is None, "")


def test_the_songs_of_the_whole_video_are_silent_while_a_line_plays_a_recording_defect():
    # Defect: with two songs as the music of the whole video, a line that played a third recording was heard over a song that went on under it.
    # Fix: the music is turned off for the seconds in which a line plays a recording.
    scene_list = [{"start": 0.0, "animations": [{"start": 0.5, "text": "The narrator."}]},
                  {"start": 30.0, "animations": [{"start": 4.0, "text": "She sang.", "recording": "resource:film.webm@43-53"}]}]
    window_list = recording_music_service.find_line_window_list(scene_list=scene_list)
    harness.check("the line's own seconds are the only silent ones", window_list == ((34.0, 44.0),), str(window_list))
    source = Path(video_assembly_service.__file__).read_text(encoding="utf-8")
    harness.check("the build hands them to the music", "recording_music_service.find_line_window_list(scene_list=placed_scene_list)" in source, "")


def test_a_project_is_refused_when_its_one_recording_is_played_nowhere():
    refused = recording_music_service.list_refusals(_make_project(["resource:song.mp3"]))
    harness.check("one recording needs a line that plays it", len(refused) == 1 and "song.mp3" in refused[0], str(refused))
    harness.check("a line that plays it is enough",
                  recording_music_service.list_refusals(_make_project(["resource:song.mp3"], "resource:song.mp3@1-9")) == [], "")
    harness.check("two recordings need no line", recording_music_service.list_refusals(_make_project(["resource:a.mp3", "resource:b.mp3"])) == [], "")
    harness.check("a library id is no recording", len(recording_music_service.list_refusals(_make_project(["calm-piano", "resource:b.mp3"]))) == 1, "")
    harness.check("a project without the setting passes", recording_music_service.list_refusals({"scenes": []}) == [], "")


def test_two_recordings_count_as_the_music_a_playbook_asks_for():
    def list_music_refusals(recording_list: list[str]) -> list[str]:
        project = {"playbook": "who-is", "videoStyle": "quotation", "music": "", "musicRecordings": recording_list, "scenes": []}

        return [refusal for refusal in studio_project_service.list_playbook_design_refusals(project) if "no background music" in refusal]

    harness.check("one recording needs music before it", len(list_music_refusals(["resource:a.mp3"])) == 1, "")
    harness.check("two recordings are the music", list_music_refusals(["resource:a.mp3", "resource:b.mp3"]) == [], "")


def test_the_projects_choice_reaches_the_build():
    project = {"style": "dark", "music": "", "musicRecordings": ["resource:a.mp3", "resource:b.mp3"], "scenes": []}
    direction = studio_project_service._build_direction(project, [])
    harness.check("the direction names the files", direction.get("musicRecordings") == ["a.mp3", "b.mp3"], str(direction))
