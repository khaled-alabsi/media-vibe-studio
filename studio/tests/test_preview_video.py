"""Feature: way B, the fast preview: Kokoro's voice, the scenes drawn small, no avatar, joined into one MP4 with the
real timing of the voice; unchanged scenes and sentences come from the cache."""

import io
import itertools
import json
import subprocess

import numpy as np
import pytest
import soundfile

import preview_video_service
import project_store
from studio_errors import StudioRequestError
from test_export import _make_two_scene_project

RATE = preview_video_service.OUTPUT_SAMPLE_RATE
GAPS = (0.5, 1.0, 0.25, 0.55)                                 # between animations, after a question, at the scene's end, between sentences


@pytest.fixture(autouse=True)
def _no_old_jobs():
    preview_video_service.JOB_DICT.clear()
    preview_video_service.THREAD_DICT.clear()


def _fake_speak(text: str,
                mood: str,
                speaker: str = "narrator") -> tuple[np.ndarray, int]:
    """One second of sound per word, at Kokoro's rate."""

    return np.full(len(text.split()) * RATE, 0.1, dtype=np.float32), RATE


class _BaseFakeSpeaker:
    """What a preview asks of its speaker besides the voice itself: made for a language, a voice and a personality, it has chosen
    each scene's moods (none here) and says whether a mood tag in the words speaks."""

    is_tag_written = True

    def __init__(self, language, voice, personality="", draft_engine="kokoro", voice_speed=None, speaker_name_list=()):
        pass

    @staticmethod
    def choose_scene_moods(scene_list):
        return scene_list


def test_a_host_of_the_scene_says_an_animation_in_a_voice_of_its_kind_defect(monkeypatch):
    # Defect: only a woman and a man were known, so a host's line was said by the narrator and no host's mouth moved.
    # Fix: the hosts are speakers too, in the draft and in the full video, each with a voice of its kind.
    scene_list = [{"animations": [{"words": "Hi.", "speaker": "milo"}, {"words": "Hello.", "speaker": "ada"}, {"words": "So."}]}]
    used_list = preview_video_service.studio_project_service.list_speakers_used(scene_list=scene_list)

    assert used_list == ["ada", "milo"]
    speaker = preview_video_service.Speaker(language="en", voice="", speaker_name_list=used_list)
    assert speaker.person_voices["ada"][1] == "f" and speaker.person_voices["milo"][1] == "m"      # Kokoro names a voice by its kind: af_, bm_


def test_each_animations_time_comes_from_its_sound_with_the_pauses_between():
    scene = {"id": "s", "animations": [{"words": "One two three."}, {"words": "Is it four?"}, {"words": "Five six."},
                                  {"words": ""}]}

    track, timing = preview_video_service.speak_scene(scene=scene, speak=_fake_speak, gap_seconds=GAPS)

    animation_list = timing["animations"]
    assert [(animation["start"], animation["end"]) for animation in animation_list] == [(0.0, 3.0), (3.5, 6.5), (7.5, 9.5), (10.0, 12.0)]
    assert timing["duration"] == 12.25 and len(track) == 12.25 * RATE        # the empty animation holds 2 s, then the tail


def test_a_silent_animation_with_its_own_seconds_is_silent_that_long_in_the_preview_defect():
    # Defect: an animation with no words was silent for 2 s in the preview whatever it held, so a game film of 4 s between two
    # spoken lines was cut short. Fix: the animation's own `seconds` is how long the preview stays silent there.
    scene = {"id": "s", "animations": [{"words": "One two three."}, {"words": "", "seconds": 4}, {"words": "Four."}]}

    track, timing = preview_video_service.speak_scene(scene=scene, speak=_fake_speak, gap_seconds=GAPS)

    assert [(animation["start"], animation["end"]) for animation in timing["animations"]] == [(0.0, 3.0), (3.5, 7.5), (8.0, 9.0)]
    assert not track[int(3.5 * RATE):int(7.5 * RATE)].any(), "the 4 s are silent"
    assert timing["duration"] == 9.25 and len(track) == 9.25 * RATE


def test_the_first_scene_starts_with_the_lead_in_silence_defect():
    # Defect: the preview's first word came at its first frame, and the owner heard the video "as if cut from a longer
    # video"; the full video already waited `narration.lead_in_s`. Fix: the preview's first scene waits it too.
    scene = {"id": "s", "animations": [{"words": "One two."}, {"words": "Three."}]}

    track, timing = preview_video_service.speak_scene(scene=scene, speak=_fake_speak, gap_seconds=GAPS, lead_in=2.0)

    assert [(animation["start"], animation["end"]) for animation in timing["animations"]] == [(2.0, 4.0), (4.5, 5.5)]
    assert not track[:int(2.0 * RATE)].any() and timing["duration"] == 5.75


def test_each_sentence_is_spoken_alone_with_a_pause_and_the_hold_is_kept_defect():
    # Defect: an animation's three sentences went to the voice at once and came out as one breath, and its hold was
    # dropped; the owner: "it's like the whole text is one sentence". Fix: one saying per sentence, a pause between,
    # then the hold.
    said_list = []

    def speak(text, mood, speaker="narrator"):
        said_list.append(text)
        return _fake_speak(text, mood, speaker)

    gap = GAPS[3]
    scene = {"id": "s", "animations": [{"words": "One two. Three, 3.5 GB.", "hold": 1.0}, {"words": "Four."}]}

    track, timing = preview_video_service.speak_scene(scene=scene, speak=speak, gap_seconds=GAPS)

    assert said_list == ["One two.", "Three, 3.5 GB.", "Four."]
    first_end = 2 + gap + 3
    assert timing["animations"][0]["end"] == pytest.approx(first_end)
    assert timing["animations"][1]["start"] == pytest.approx(first_end + 1.0 + 0.5)


def test_the_preview_takes_its_sentence_pause_from_the_narration_settings_like_the_full_video_defect():
    # Defect: the preview kept its own 0.55 s pause between sentences while the full video's narration had another, so
    # the two sounded different. Fix: both read `narration.sentence_gap_s`.
    speaker = preview_video_service.Speaker(language="en", voice="")

    assert speaker.read_gaps()[3] == speaker.config.settings.narration.sentence_gap_s == 0.55


OPENING_WORDS = ("Hi, and welcome. Today I test one model on my own PC. The model is Qwen3.8-Flash-Next. "
                 "My graphics card is an RTX 5060 Ti. I tried three quantizations of the model: Q2_0, IQ3_S and UD-IQ4_XS.")


def test_every_sentence_of_the_opening_gets_the_full_pause_after_it_defect():
    # Defect: in the fast preview's first scene the silences between the five sentences of animation 1 measured only
    # 0.17 to 0.38 s, where later scenes had about 0.6 s, so the opening ran its sentences together. Fix: the preview
    # splits the animation itself and puts `narration.sentence_gap_s` of exact silence after every sentence; the voice's
    # own splitting adds nothing more (checked in the next test).
    said_list = []

    def speak(text, mood, speaker="narrator"):
        said_list.append(text)
        return _fake_speak(text, mood, speaker)

    track, timing = preview_video_service.speak_scene(scene={"id": "s", "animations": [{"words": OPENING_WORDS}]},
                                                      speak=speak, gap_seconds=GAPS)

    assert len(said_list) == 5 and said_list[2] == "The model is Qwen3.8-Flash-Next."
    sound_position_array = np.flatnonzero(track)
    silent_run_array = np.diff(sound_position_array)[np.diff(sound_position_array) > 1] - 1
    assert list(silent_run_array) == [int(round(GAPS[3] * RATE))] * 4


def test_the_voice_splits_none_of_the_opening_sentences_a_second_time_defect():
    # Defect: the fast preview's voice could not be shown to give each opening sentence its own pause: the voice's own
    # sentence splitter runs over the text after the pronunciation respelling. Fix: this test runs the real respelling
    # and the real splitter over every opening sentence and requires one piece back, so only the preview's pause counts.
    speaker = preview_video_service.Speaker(language="en", voice="")

    for sentence in preview_video_service.split_sentences(OPENING_WORDS):
        spoken_text = speaker.tts_service.pronunciation_service.build_voice_text(text=sentence, language="en")

        assert len(speaker.tts_service.split_sentences(spoken_text)) == 1, spoken_text


def test_a_voice_at_another_rate_is_brought_to_the_output_rate():
    def piper_like(text, mood, speaker="narrator"):
        return np.full(22050, 0.1, dtype=np.float32), 22050                 # one second at 22.05 kHz

    track, timing = preview_video_service.speak_scene(scene={"id": "s", "animations": [{"words": "Hallo"}]},
                                                      speak=piper_like, gap_seconds=GAPS)

    assert timing["animations"][0]["end"] == pytest.approx(1.0, abs=0.001)
    assert abs(len(track) - 1.25 * RATE) < 3


def test_a_scene_d2vs_checks_refuse_stops_the_preview_with_the_reason(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    project["scenes"][1]["title"] = "x" * 60

    class FakeSpeaker(_BaseFakeSpeaker):
        speak = staticmethod(_fake_speak)
        read_gaps = staticmethod(lambda: GAPS)
        read_lead_in = staticmethod(lambda project: 0.0)
        read_check = staticmethod(lambda: None)

    monkeypatch.setattr(preview_video_service, "Speaker", FakeSpeaker)

    with pytest.raises(StudioRequestError) as error:
        preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    assert "Scene 2" in str(error.value) and "60 characters" in str(error.value)


def test_an_unchanged_scene_is_not_drawn_again(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    drawn_list = []

    class FakeSpeaker(_BaseFakeSpeaker):
        speak = staticmethod(_fake_speak)
        read_gaps = staticmethod(lambda: GAPS)
        read_lead_in = staticmethod(lambda project: 0.0)
        read_check = staticmethod(lambda: None)

    def fake_render(timeline, style, clip_path, work_dir):
        drawn_list.append(timeline["scene"])
        clip_path.write_bytes(b"clip")

    monkeypatch.setattr(preview_video_service, "Speaker", FakeSpeaker)
    monkeypatch.setattr(preview_video_service, "_render_clip", fake_render)
    monkeypatch.setattr(preview_video_service, "_join", lambda **kwargs: kwargs["video_path"].write_bytes(b"mp4"))

    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)
    assert sorted(drawn_list) == ["scene-1", "scene-2"]
    drawn_list.clear()
    project["scenes"][1]["animations"][0]["words"] = "A different first sentence for the pie."
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    assert drawn_list == ["scene-2"]               # scene 1 came from the cache; only the changed scene was drawn


def test_the_old_screen_filter_reaches_the_scenes_it_is_chosen_for_and_draws_them_again(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    timeline_list = []

    class FakeSpeaker(_BaseFakeSpeaker):
        speak = staticmethod(_fake_speak)
        read_gaps = staticmethod(lambda: GAPS)
        read_lead_in = staticmethod(lambda project: 0.0)
        read_check = staticmethod(lambda: None)

    def fake_render(timeline, style, clip_path, work_dir):
        timeline_list.append(timeline)
        clip_path.write_bytes(b"clip")

    monkeypatch.setattr(preview_video_service, "Speaker", FakeSpeaker)
    monkeypatch.setattr(preview_video_service, "_render_clip", fake_render)
    monkeypatch.setattr(preview_video_service, "_join", lambda **kwargs: kwargs["video_path"].write_bytes(b"mp4"))

    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)
    assert [timeline.get("screenFilter") for timeline in timeline_list] == [None, None]        # no filter chosen: nothing is added
    timeline_list.clear()
    project["screenFilter"] = "old_screen"
    project["scenes"][1]["screenFilter"] = "off"
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    assert [(timeline["scene"], timeline.get("screenFilter")) for timeline in timeline_list] == [("scene-1", "old_screen")], \
        "the project's filter draws the first scene again with it, and the scene set to off keeps its cached plain clip"


def test_a_scene_drawn_by_the_preview_runner_gets_the_filter_laid_over_its_clip(tmp_path, monkeypatch):
    filtered_list = []
    monkeypatch.setattr(preview_video_service.subprocess, "run",
                        lambda *args, **kwargs: ((tmp_path / "scene.partial.mp4").write_bytes(b"clip"),
                                                 subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr=""))[-1])
    monkeypatch.setattr(preview_video_service.screen_filter_service, "apply_filter",
                        lambda filter_name, video_path, quality: filtered_list.append((filter_name, video_path.name, quality)))

    preview_video_service._render_clip(timeline={"scene": "scene-1", "screenFilter": "old_screen"}, style={}, clip_path=tmp_path / "scene.mp4",
                                       work_dir=tmp_path / "work")

    assert filtered_list == [("old_screen", "scene.partial.mp4", "preview")]
    assert (tmp_path / "scene.mp4").is_file()


def test_a_one_scene_preview_keeps_the_whole_videos_preview_and_the_page_plays_the_newest_defect(tmp_path, monkeypatch):
    # Defect: previewing one scene wrote over the whole video's preview file, so a draft already sent was lost on disk.
    # Fix: a one-scene preview has its own file; the page is served whichever preview was made last.
    project = _make_two_scene_project(projects_dir=tmp_path)
    monkeypatch.setattr(preview_video_service, "make_preview",
                        lambda project, projects_dir, report, video_name, draft_engine: (
                            (projects_dir / project["folder"] / "preview").mkdir(parents=True, exist_ok=True),
                            (projects_dir / project["folder"] / "preview" / video_name).write_text(
                                ",".join(scene["id"] for scene in project["scenes"])), {})[-1])
    preview_video_service.start_preview(project=project, projects_dir=tmp_path)
    preview_video_service.wait_for_job(project_folder=project["folder"])
    whole = preview_video_service.find_video(project_folder=project["folder"], projects_dir=tmp_path)
    assert whole.name == preview_video_service.VIDEO_FILE_NAME
    preview_video_service.start_preview(project=project, projects_dir=tmp_path, scene_id="scene-2")
    preview_video_service.wait_for_job(project_folder=project["folder"])
    newest = preview_video_service.find_video(project_folder=project["folder"], projects_dir=tmp_path)

    assert whole.read_text() == "scene-1,scene-2", "the whole video's preview is still the whole video"
    assert newest.name == preview_video_service.SCENE_VIDEO_FILE_NAME and newest.read_text() == "scene-2"


def test_a_second_preview_of_an_unchanged_project_is_made_from_the_cached_clips_defect(tmp_path, monkeypatch):
    # Defect: making the fast preview of a project again with nothing changed stopped with "No such file or directory:
    # .../preview/work/clips.txt", because no scene was drawn and so the folder the clips are listed in was never made.
    # Fix: joining the clips makes that folder itself.
    project = _make_two_scene_project(projects_dir=tmp_path)

    class FakeSpeaker(_BaseFakeSpeaker):
        speak = staticmethod(_fake_speak)
        read_gaps = staticmethod(lambda: GAPS)
        read_lead_in = staticmethod(lambda project: 0.0)
        read_check = staticmethod(lambda: None)

    monkeypatch.setattr(preview_video_service, "Speaker", FakeSpeaker)
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)
    video = tmp_path / project["folder"] / "preview" / "preview.mp4"
    video.unlink()

    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    assert video.is_file() and video.stat().st_size > 0


def test_a_fix_to_a_tools_page_draws_its_cached_scene_again_defect(tmp_path, monkeypatch):
    # Defect: after a tool's page was fixed, making the preview again showed the old picture, because a scene drawn
    # before came from the cache whatever had changed in the page.
    # Fix: a clip is cached under a fingerprint of its tool's page and of the kit, so a changed page draws it again.
    project = _make_two_scene_project(projects_dir=tmp_path)
    page_dir = tmp_path / "templates"
    (tmp_path / "kit").mkdir()
    page_dir.mkdir()
    (page_dir / "pie.html").write_text("page one", encoding="utf-8")
    (tmp_path / "kit" / "page_kit.js").write_text("kit one", encoding="utf-8")
    drawn_list = []

    class FakeSpeaker(_BaseFakeSpeaker):
        speak = staticmethod(_fake_speak)
        read_gaps = staticmethod(lambda: GAPS)
        read_lead_in = staticmethod(lambda project: 0.0)
        read_check = staticmethod(lambda: None)

    def fake_render(timeline, style, clip_path, work_dir):
        drawn_list.append(timeline["scene"])
        clip_path.write_bytes(b"clip")

    monkeypatch.setattr(preview_video_service, "Speaker", FakeSpeaker)
    monkeypatch.setattr(preview_video_service, "_render_clip", fake_render)
    monkeypatch.setattr(preview_video_service, "_join", lambda **kwargs: kwargs["video_path"].write_bytes(b"mp4"))
    monkeypatch.setattr(preview_video_service.repo_paths, "TEMPLATES_DIR", page_dir)

    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)
    drawn_list.clear()
    (page_dir / "pie.html").write_text("page two", encoding="utf-8")
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)
    assert drawn_list == ["scene-2"]               # the pie's page changed, so only the pie scene is drawn again
    drawn_list.clear()
    (tmp_path / "kit" / "page_kit.js").write_text("kit two", encoding="utf-8")
    preview_video_service.make_preview(project=project, projects_dir=tmp_path, report=lambda *a: None)

    assert sorted(drawn_list) == ["scene-1", "scene-2"]                    # the kit changed, so every scene is drawn again


def test_a_real_preview_is_a_small_mp4_with_voice_and_picture_made_faster_than_it_plays(tmp_path, speech_host):
    project = project_store.create_project(projects_dir=tmp_path, project_name="Quick look", kind="short", owner="admin")
    project["scenes"][0]["animations"][0]["words"] = "This is the quick look at the video."
    steps = []

    outcome = preview_video_service.make_preview(project=project, projects_dir=tmp_path,
                                                 report=lambda phase, done, total, message: steps.append(phase))

    video = tmp_path / "quick-look" / "preview" / "preview.mp4"
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                                       "-of", "json", str(video)], capture_output=True, text=True).stdout)
    stream_dict = {stream["codec_type"]: stream for stream in probe["streams"]}
    assert (stream_dict["video"]["width"], stream_dict["video"]["height"]) == (540, 960)   # a quarter of 1080 x 1920
    assert "audio" in stream_dict
    assert steps[0] == "voice" and steps[-1] == "join"
    assert 1.5 < outcome["videoSeconds"] < 8
    assert outcome["workPerVideoSecond"] < 5


LINE = "The group averaged forty-nine and wrote fifty-one point six."
SKIPPED_CLAUSE = "The group averaged forty-nine."                      # what the voice said when it skipped the last clause


def _make_checked_speaker(monkeypatch, tmp_path, heard_by_speed):
    """A real Speaker whose voice and speech-to-text server are fakes: the voice writes a WAV whose loudness tells the pace
    it was asked for, and the server answers `heard_by_speed[pace]` for a WAV spoken at that pace. Give the speaker and the
    list of paces the voice was asked for."""

    from services import model_endpoint_client, transcription_wire_service, tts_service, voice_line_check_service

    pace_list = []
    # the fake server is asked for each saying anew: what it wrote down is kept in no store, the program's own one included
    unused_number = itertools.count()
    monkeypatch.setattr(voice_line_check_service, "_build_heard_file", lambda **_: tmp_path / f"heard-{next(unused_number)}.txt")

    def fake_speak(engine, voice, text, language, mood="calm", speed_factor=1.0):
        pace_list.append(speed_factor)
        path = tmp_path / f"say-{len(pace_list)}.wav"
        soundfile.write(path, np.full(RATE, speed_factor / 10, dtype=np.float32), RATE, subtype="FLOAT")

        return path

    def fake_transcribe(endpoint, audio_bytes, language):
        samples, _ = soundfile.read(io.BytesIO(audio_bytes), dtype="float32")

        return heard_by_speed[round(float(samples[0]) * 10, 2)]

    monkeypatch.setattr(tts_service, "find_speaker_voices", lambda **kwargs: {})
    monkeypatch.setattr(tts_service, "speak_with_engine", fake_speak)
    monkeypatch.setattr(model_endpoint_client, "find_endpoints", lambda kind: ["http://fake-transcription"])
    monkeypatch.setattr(transcription_wire_service, "get_transcription", fake_transcribe)

    return preview_video_service.Speaker(language="en", voice="af_heart", draft_engine="kokoro"), pace_list


def test_a_line_whose_words_were_skipped_is_spoken_again_and_the_preview_names_it_when_it_stays_wrong_defect(tmp_path, monkeypatch):
    # Defect: the fast preview let a voice skip "and wrote fifty-one point six" and played the line as if it was whole.
    # Fix: the preview writes each line down like the full video does, speaks it again at another pace, and names a line that stays wrong.
    heard_by_speed = {1.0: SKIPPED_CLAUSE, 0.95: SKIPPED_CLAUSE, 1.05: LINE}
    speaker, pace_list = _make_checked_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, heard_by_speed=heard_by_speed)

    samples, rate = speaker.speak(LINE, "calm")

    assert pace_list == [1.0, 0.95, 1.05]                                  # spoken again until the words were all heard
    assert samples[0] == pytest.approx(0.105, abs=0.001)                  # the saying that matched is the sound kept
    assert speaker.read_check()["state"] == "passed" and speaker.read_check()["attempts"] == 3

    heard_by_speed[1.05] = SKIPPED_CLAUSE                                  # now no saying is right
    pace_list.clear()
    _, timing = preview_video_service.speak_scene(scene={"id": "s", "animations": [{"words": LINE}]}, speak=speaker.speak,
                                                  gap_seconds=GAPS, read_check=speaker.read_check)
    note_list = preview_video_service.build_voice_notes(scene_list=[{"title": "The averages"}], timing_list=[timing])

    assert pace_list == [1.0, 0.95, 1.05]
    assert len(note_list) == 1 and note_list[0].startswith("Scene 1 \"The averages\", animation 1: words not heard:")
    assert "wrote" in note_list[0] and "said 3 times" in note_list[0]


def test_a_voice_check_with_no_transcription_server_is_one_plain_line_and_the_preview_goes_on_defect(tmp_path, monkeypatch):
    # Defect: the preview had no voice check at all, so it could not say when it could not hear the words.
    # Fix: with no speech-to-text server named, the preview speaks each line once and says in one line that it was not checked.
    from services import model_endpoint_client

    speaker, pace_list = _make_checked_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, heard_by_speed={})
    monkeypatch.setattr(model_endpoint_client, "find_endpoints", lambda kind: [])
    scene = {"id": "s", "animations": [{"words": LINE}, {"words": "Second line here."}]}

    _, timing = preview_video_service.speak_scene(scene=scene, speak=speaker.speak, gap_seconds=GAPS,
                                                  read_check=speaker.read_check)
    note_list = preview_video_service.build_voice_notes(scene_list=[{"title": "The averages"}], timing_list=[timing])

    assert pace_list == [1.0, 1.0]                                          # each line spoken once, never again
    assert len(note_list) == 1 and note_list[0].startswith("The spoken words were not checked:")


def _make_pace_speaker(monkeypatch, tmp_path, final_voice, measured_pace=1.109):
    """A real Speaker for `final_voice` whose voice is a fake that writes one second of sound: give the speaker and the list of
    (voice, speed) pairs the voice was asked for. No speech-to-text server is named, so each sentence is spoken once. The file of
    draft paces is one in the test's folder that holds the owner's copied voice (`chatterbox-copy`, Chatterbox, measured at 1.25)
    at `measured_pace`, or no entry when that is None."""

    from models.draft_voice import DraftVoiceSpec
    from services import draft_voice_file_service, model_endpoint_client, tts_service

    pace_file = tmp_path / "draft-paces.json"
    monkeypatch.setattr(draft_voice_file_service, "DRAFT_PACE_FILE", pace_file)
    if measured_pace is not None:
        draft_voice_file_service.save_entry(entry=DraftVoiceSpec(voice="chatterbox-copy", engine="chatterbox",
                                                                 kokoro_voice="bf_isabella", pace=measured_pace,
                                                                 measured_speed=1.25, line_count=40, source_run="a finished run"))
    asked_list = []

    def fake_speak(engine, voice, text, language, mood="calm", speed_factor=1.0):
        asked_list.append((voice, speed_factor))
        path = tmp_path / f"say-{len(asked_list)}.wav"
        soundfile.write(path, np.full(RATE, 0.1, dtype=np.float32), RATE, subtype="FLOAT")

        return path

    monkeypatch.setattr(tts_service, "speak_with_engine", fake_speak)
    monkeypatch.setattr(model_endpoint_client, "find_endpoints", lambda kind: [])

    return preview_video_service.Speaker(language="en", voice=final_voice, draft_engine="kokoro"), asked_list


def test_the_draft_speaks_kokoro_at_the_pace_of_the_voice_the_full_video_gets(tmp_path, monkeypatch):
    # The full video's copied voice lasts 1.109 times as long as Kokoro Isabella at 1.0 (the file of draft paces holds it, as
    # measured on 40 lines of a finished video). The draft speaks Isabella at 1 / 1.109, so it lasts as long as the final video.
    speaker, asked_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, final_voice="chatterbox-copy")

    speaker.speak("Hello there.", "calm")

    assert [voice for voice, _ in asked_list] == ["bf_isabella"]
    assert asked_list[0][1] == pytest.approx(1 / 1.109, abs=1e-6)


def test_the_draft_follows_the_pace_the_file_holds_and_a_voice_with_no_entry_is_not_changed(tmp_path, monkeypatch):
    # The pace is read from the file, not from the code: 1.25 in the file is a draft at speed 0.8; with no entry the project's voice stays.
    measured, measured_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, final_voice="chatterbox-copy",
                                                 measured_pace=1.25)
    measured.speak("Hello there.", "calm")
    (tmp_path / "no-entry").mkdir()
    unmeasured, unmeasured_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path / "no-entry",
                                                     final_voice="chatterbox-copy", measured_pace=None)

    unmeasured.speak("Hello there.", "calm")

    assert measured_list[0][1] == pytest.approx(0.8, abs=1e-6)
    assert unmeasured_list == [("chatterbox-copy", 1.0)]


def test_the_draft_pace_follows_the_final_voices_own_speed(tmp_path, monkeypatch):
    # chatterbox-copy@1.15 speaks 1.25 / 1.15 times as long as the measured chatterbox-copy.
    speaker, asked_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, final_voice="chatterbox-copy@1.15")

    speaker.speak("Hello there.", "calm")

    assert asked_list[0][1] == pytest.approx(1 / (1.109 * 1.25 / 1.15), abs=1e-6)


def test_a_kokoro_project_voice_is_its_own_draft_at_normal_pace(tmp_path, monkeypatch):
    speaker, asked_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, final_voice="af_heart")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("af_heart", 1.0)]


def test_a_draft_pace_that_kokoro_cannot_speak_is_held_at_its_limit(tmp_path, monkeypatch):
    # kokoro_onnx raises on a speed outside 0.5 to 2.0: a final voice 3 times as slow is drafted at 0.5, not refused.
    from services import tts_service

    monkeypatch.setattr(tts_service, "find_draft_voice", lambda final_voice, language: ("bf_isabella", 3.0))
    speaker, asked_list = _make_pace_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, final_voice="slow-voice")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("bf_isabella", 0.5)]


def _make_draft_engine_speaker(monkeypatch, tmp_path, project_voice, draft_engine):
    """A real Speaker for the project voice `project_voice` and the draft engine `draft_engine`, whose voice is a fake that
    writes one second of sound: give the speaker and the list of (engine, voice, speed) triples the voice was asked for. The file
    of draft paces holds the owner's copied voice (`chatterbox-copy`) at pace 1.109, so a Kokoro stand-in can be told from none."""

    from models.draft_voice import DraftVoiceSpec
    from services import draft_voice_file_service, model_endpoint_client, tts_service

    monkeypatch.setattr(draft_voice_file_service, "DRAFT_PACE_FILE", tmp_path / "draft-paces.json")
    draft_voice_file_service.save_entry(entry=DraftVoiceSpec(voice="chatterbox-copy", engine="chatterbox", kokoro_voice="bf_isabella",
                                                             pace=1.109, measured_speed=1.25, line_count=40, source_run="a finished run"))
    asked_list = []

    def fake_speak(engine, voice, text, language, mood="calm", speed_factor=1.0):
        asked_list.append((engine, voice, speed_factor))
        path = tmp_path / f"say-{len(asked_list)}.wav"
        soundfile.write(path, np.full(RATE, 0.1, dtype=np.float32), RATE, subtype="FLOAT")

        return path

    monkeypatch.setattr(tts_service, "speak_with_engine", fake_speak)
    monkeypatch.setattr(model_endpoint_client, "find_endpoints", lambda kind: [])

    return preview_video_service.Speaker(language="en", voice=project_voice, draft_engine=draft_engine), asked_list


def test_a_draft_in_velvetvoice_speaks_the_narrator_in_the_projects_velvetvoice_voice_at_its_own_pace(tmp_path, monkeypatch):
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="velvet:alba",
                                                     draft_engine="velvet")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("velvet", "alba", 1.0)]


def test_a_draft_in_velvetvoice_of_a_voice_made_from_words_is_spoken_in_that_voice(tmp_path, monkeypatch):
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path,
                                                     project_voice="velvet:clone:calm man", draft_engine="velvet")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("velvet", "clone:calm man", 1.0)]


def test_a_draft_in_velvetvoice_for_another_final_voice_speaks_jane_at_her_own_pace_while_hers_is_not_measured(tmp_path, monkeypatch):
    # The file of draft paces holds chatterbox-copy at 1.109 against Kokoro, and nothing for Jane: the two cannot be compared.
    # The owner chose Jane: "Make the velvet jane default for drafting for any video".
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="chatterbox-copy",
                                                     draft_engine="velvet")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("velvet", "jane", 1.0)]


def test_a_draft_in_velvetvoice_lasts_as_long_as_the_final_voice_defect(tmp_path, monkeypatch):
    # Defect: a long video's pre-video, spoken by Jane, timed a script at 13:47 that Savannah spoke in 19 minutes, since Jane
    # always spoke at her own pace.
    # Fix: with both paces measured against Kokoro, Jane speaks at her pace over the final voice's, so the draft lasts as long.
    from models.draft_voice import DraftVoiceSpec
    from services import draft_voice_file_service

    speaker_list = []
    for folder_name, is_jane_measured in (("measured", True), ("unmeasured", False)):
        (tmp_path / folder_name).mkdir()
        speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path / folder_name,
                                                         project_voice="chatterbox-copy", draft_engine="velvet")
        if is_jane_measured:
            draft_voice_file_service.save_entry(entry=DraftVoiceSpec(voice="velvet:jane", engine="velvet", kokoro_voice="bf_isabella",
                                                                     pace=1.02, measured_speed=1.0, line_count=32,
                                                                     source_run="a finished run"))
            speaker, asked_list = preview_video_service.Speaker(language="en", voice="chatterbox-copy", draft_engine="velvet"), asked_list
        speaker.speak("Hello there.", "calm")
        speaker_list.append(asked_list[-1])

    assert speaker_list[0][:2] == ("velvet", "jane")
    assert speaker_list[0][2] == pytest.approx(1.02 / 1.109, abs=1e-6)
    assert speaker_list[1] == ("velvet", "jane", 1.0)


def test_a_draft_in_velvetvoice_speaks_only_the_narrator_and_the_other_people_stay_in_kokoro(tmp_path, monkeypatch):
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="velvet:alba",
                                                     draft_engine="velvet")

    speaker.speak("Hello there.", "calm", "woman")
    speaker.speak("Hello there.", "calm", "narrator")

    assert [engine for engine, _, _ in asked_list] == ["kokoro", "velvet"]
    assert asked_list[0][1] != "alba", "the woman speaks one of Kokoro's voices"


def test_the_kokoro_draft_is_the_default_and_a_velvetvoice_project_is_drafted_in_kokoros_usual_voice_defect(tmp_path, monkeypatch):
    # Defect: a project whose voice is a VelvetVoice voice was drafted by VelvetVoice (the draft kept the final voice as it
    # was, and the server speaks the engine a voice names), so choosing Kokoro as the draft voice changed nothing.
    # Fix: with Kokoro chosen, the draft of a VelvetVoice voice is Kokoro's usual voice at normal pace.
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="velvet:alba",
                                                     draft_engine="kokoro")

    speaker.speak("Hello there.", "calm")

    assert asked_list == [("kokoro", speaker.tts_service.find_voice("en")[1], 1.0)]


def test_the_default_draft_is_velvetvoices_jane_and_a_kokoro_project_drafted_with_kokoro_chosen_is_as_before(tmp_path, monkeypatch):
    speaker, asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="af_heart",
                                                     draft_engine=preview_video_service.DEFAULT_DRAFT_ENGINE)
    speaker.speak("Hello there.", "calm")
    kokoro_speaker, kokoro_asked_list = _make_draft_engine_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, project_voice="af_heart",
                                                                   draft_engine="kokoro")
    kokoro_speaker.speak("Hello there.", "calm")

    assert preview_video_service.DEFAULT_DRAFT_ENGINE == "velvet"
    assert asked_list == [("velvet", "jane", 1.0)]
    assert kokoro_asked_list == [("kokoro", "af_heart", 1.0)]


def test_the_preview_is_started_with_the_draft_voice_the_page_chose_and_velvetvoice_when_it_chose_none(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    seen_list = []

    def fake_make_preview(project, projects_dir, report, video_name, draft_engine):
        seen_list.append(draft_engine)

        return {}

    monkeypatch.setattr(preview_video_service, "make_preview", fake_make_preview)

    preview_video_service.start_preview(project=project, projects_dir=tmp_path)
    preview_video_service.wait_for_job(project_folder=project["folder"])
    preview_video_service.start_preview(project=project, projects_dir=tmp_path, draft_engine="kokoro")
    preview_video_service.wait_for_job(project_folder=project["folder"])
    preview_video_service.start_preview(project={**project, "language": "de"}, projects_dir=tmp_path)
    preview_video_service.wait_for_job(project_folder=project["folder"])

    assert seen_list == ["velvet", "kokoro", "kokoro"], "no choice: VelvetVoice in English, Kokoro in another language"


def test_a_draft_voice_the_studio_does_not_know_and_velvetvoice_for_another_language_are_refused_before_a_preview_starts(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    monkeypatch.setattr(preview_video_service, "make_preview", lambda **_: pytest.fail("no preview may start"))

    with pytest.raises(StudioRequestError, match="no draft voice 'piper'.*Kokoro or VelvetVoice"):
        preview_video_service.start_preview(project=project, projects_dir=tmp_path, draft_engine="piper")
    with pytest.raises(StudioRequestError, match="VelvetVoice speaks English only"):
        preview_video_service.start_preview(project={**project, "language": "de"}, projects_dir=tmp_path, draft_engine="velvet")
    assert preview_video_service.JOB_DICT == {}
