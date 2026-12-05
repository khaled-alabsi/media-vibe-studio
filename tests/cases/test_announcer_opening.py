"""The announcer opening: each line is spoken by the voice server with its kind's numbers and seed, each typed name is checked
by the speech reader and a line not heard right is spoken again with the next seed, the finished sound is kept and used again
while the lines and the style are unchanged, and the scene gets its timing. The voice server and the speech reader are real
servers on this machine with stand-ins behind them; the pitch and loudness steps (FFmpeg) are replaced in the unit cases and
run for real in the last one."""

from __future__ import annotations

import tempfile
from pathlib import Path

import soundfile

from support import announcer_fakes
from support import harness

from models.announcer_scene_target import AnnouncerSceneTargetSpec
from models.announcer_style_errors import AnnouncerOpeningRefused
from models.controlled_line_spec import ControlledLineSpec
from models.announcer_style_errors import AnnouncerStyleUnknown
from models.voice_line_check_result import VoiceCheckRunState
from services import announcer_mix_service
from services import announcer_opening_service
from services import announcer_style_service
from services import tts_service

STYLE_ID = "arena-model-showdown"
LINE_TEXT_LIST = ["Tonight, in the oldest hall in town.", "Two models enter. Only one leaves with the title.",
                  "Who is ready for the fight?", "In this corner, with thirty-five billion parameters!",
                  "Qwen three point six!"]
KIND_LIST = ["hush", "rising", "louder", "corner", "name"]
LEAD_IN_S = 0.5
RATE = 22050


def _serving(answer_list: list[str] | None, is_cycling: bool = False):
    return announcer_fakes.serving_announcer_voice(answer_list=answer_list, rate=RATE, is_cycling=is_cycling)


def _build_scene(**change: dict) -> dict:
    animation_list = [{"text": text, "cue": "", "announcerKind": kind} for text, kind in zip(LINE_TEXT_LIST, KIND_LIST)]
    animation_list[4].update({"announcerName": "Qwen", "announcerSpelling": "Qwhen"})
    scene = {"id": "open", "announcer": STYLE_ID, "animations": animation_list}
    scene.update(change)

    return scene


def _narrate(scene: dict, output_root: Path, lead_in_s: float = LEAD_IN_S) -> dict:
    target = AnnouncerSceneTargetSpec(scene_path=output_root / "03_audio" / scene["id"] / "scene.wav", rate=RATE, lead_in_s=lead_in_s)

    return announcer_opening_service.narrate_opening(scene=scene, language="en", output_root=output_root, target=target,
                                                     run_state=VoiceCheckRunState())


def test_each_line_is_spoken_with_its_kinds_numbers_and_seed_and_the_name_has_its_spelling_and_its_own_numbers():
    style = announcer_style_service.load_style(STYLE_ID)
    with _serving(answer_list=LINE_TEXT_LIST) as (request_list, _):
        _narrate(scene=_build_scene(), output_root=Path(tempfile.mkdtemp()))
    harness.check("the voice was asked once for each of the 5 lines", len(request_list) == 5, str(len(request_list)))
    for request, kind_id in zip(request_list, KIND_LIST):
        kind = announcer_style_service.find_kind(style, kind_id)
        harness.check(f"the {kind_id} line is asked with the kind's numbers and seed",
                      request.controls == kind.controls and request.seed == kind.seed and request.engine == "zonos3"
                      and request.voice == "Thaddeus", f"{request.controls} {request.seed}")
    name_request = request_list[4]
    harness.check("the name line is given the spelling the person typed, not the name", "Qwhen" in name_request.text and "Qwen" not in name_request.text,
                  name_request.text)
    span_list = name_request.control_spans or []
    harness.check("the name's word has the kind's own numbers and no other word does",
                  len(span_list) == 1 and span_list[0]["controls"] == announcer_style_service.find_kind(style, "name").span_controls
                  and name_request.text[span_list[0]["start"]:span_list[0]["end"]] == "Qwhen", str(span_list))
    harness.check("a line with no name has no word numbers", all(request.control_spans is None for request in request_list[:4]))


def test_one_line_is_asked_with_the_numbers_it_is_given_and_a_voice_that_is_not_zonos3_is_refused_by_name():
    numbers = ControlledLineSpec(controls={"delivery.loud": 4.0}, seed=52, control_spans=[{"start": 0, "end": 4, "controls": {"delivery.loud": 6.0}}])
    with _serving(answer_list=None) as (request_list, _):
        tts_service.speak_controlled_line(text="Qwhen!", voice="Thaddeus", language="en", numbers=numbers)
        try:
            tts_service.speak_controlled_line(text="Qwhen!", voice="kokoro:af_heart", language="en", numbers=numbers)
            refused_message = ""
        except tts_service.NarrationUnavailable as refused:
            refused_message = str(refused)
    harness.check("the voice was asked once, with the controls, the seed and the word numbers",
                  len(request_list) == 1 and request_list[0].controls == numbers.controls and request_list[0].seed == 52
                  and request_list[0].control_spans == numbers.control_spans, str(request_list))
    harness.check("another voice engine is refused and the refusal names ZONOS3-Mini", "ZONOS3-Mini" in refused_message, refused_message)


def test_a_name_heard_wrong_is_spoken_again_with_the_next_seed_and_the_saying_that_was_heard_right_is_kept():
    style = announcer_style_service.load_style(STYLE_ID)
    base_seed = announcer_style_service.find_kind(style, "name").seed
    with _serving(answer_list=LINE_TEXT_LIST[:4] + ["Queen three point six!", "Quen three point six!"]) as (request_list, _):
        timing = _narrate(scene=_build_scene(), output_root=Path(tempfile.mkdtemp()))
    seed_list = [request.seed for request in request_list[4:]]
    harness.check("the name line was spoken twice, the second time with another seed", len(seed_list) == 2 and seed_list[0] == base_seed
                  and seed_list[1] != base_seed, str(seed_list))
    name_line = timing["animations"][4]
    harness.check("the record says it took 2 sayings and the name was heard right", name_line["nameCheck"]["state"] == "passed"
                  and name_line["voiceCheck"]["attempts"] == 2, str(name_line["nameCheck"]))
    harness.check("the record keeps what was heard and the seed that was kept", name_line["nameCheck"]["heard"].startswith("Quen")
                  and name_line["announcerSeed"] == seed_list[1], str(name_line))
    harness.check("the lines heard right the first time were spoken once", len(request_list) == 6, str(len(request_list)))


def test_a_name_never_heard_right_keeps_the_closest_saying_and_the_record_says_failed():
    answer_list = LINE_TEXT_LIST[:4] + ["Queen three point six!", "Quinn three point six!", "Kim three point six!"]
    with _serving(answer_list=answer_list) as (request_list, _):
        timing = _narrate(scene=_build_scene(), output_root=Path(tempfile.mkdtemp()))
    name_line = timing["animations"][4]
    harness.check("the name line was said 3 times: the first and the 2 more the setting allows",
                  len(request_list[4:]) == 3 == name_line["voiceCheck"]["attempts"], str(len(request_list)))
    harness.check("the record says failed", name_line["nameCheck"]["state"] == "failed", str(name_line["nameCheck"]))
    harness.check("the closest saying (Queen, the first) is the one kept", name_line["nameCheck"]["heard"].startswith("Queen")
                  and name_line["announcerSeed"] == request_list[4].seed, str(name_line))
    harness.check("the opening was still made", timing["duration"] > 0 and len(timing["animations"]) == 5)


def test_the_finished_sound_is_kept_and_a_changed_line_is_made_again():
    output_root = Path(tempfile.mkdtemp())
    with _serving(answer_list=LINE_TEXT_LIST, is_cycling=True) as (request_list, transcriber):
        first = _narrate(scene=_build_scene(), output_root=output_root)
        calls_after_first = (len(request_list), transcriber.call_count)
        second = _narrate(scene=_build_scene(), output_root=output_root)
        harness.check("the same opening again asks the voice and the reader nothing",
                      (len(request_list), transcriber.call_count) == calls_after_first, str((len(request_list), transcriber.call_count)))
        harness.check("the record says the sound was kept from before", second["announcer"]["fromCache"] and not first["announcer"]["fromCache"],
                      str(second["announcer"]))
        harness.check("the kept opening has the same timing and files", second["animations"] == first["animations"]
                      and second["duration"] == first["duration"] and (output_root / second["audio"]).is_file())
        changed = _build_scene()
        changed["animations"][2]["announcerKind"] = "rising"
        third = _narrate(scene=changed, output_root=output_root)
        harness.check("a changed kind makes the opening again and says so", not third["announcer"]["fromCache"], str(third["announcer"]))
        harness.check("only the changed line was spoken again", len(request_list) == calls_after_first[0] + 1, str(len(request_list)))
        renamed = _build_scene()
        renamed["animations"][4]["announcerName"] = "Qwen3"
        renamed["animations"][4]["text"] = "Qwen3 three point six!"
        fourth = _narrate(scene=renamed, output_root=output_root)
        harness.check("a changed name or text makes it again", not fourth["announcer"]["fromCache"], str(fourth["announcer"]))


def test_the_scenes_timing_gives_each_lines_place_the_scene_its_length_and_every_file_it_names():
    style = announcer_style_service.load_style(STYLE_ID)
    output_root = Path(tempfile.mkdtemp())
    with _serving(answer_list=LINE_TEXT_LIST):
        timing = _narrate(scene=_build_scene(), output_root=output_root)
    animation_list = timing["animations"]
    harness.check("the scene is named and at the asked rate", timing["slug"] == "open" and timing["sampleRate"] == RATE, str(timing["slug"]))
    harness.check("the first line starts after the lead-in and the style's quiet",
                  abs(animation_list[0]["start"] - (LEAD_IN_S + style.first_line_at_s)) < 0.01, str(animation_list[0]["start"]))
    harness.check("every line starts after the one before ended, in the order given",
                  all(later["start"] > earlier["end"] for earlier, later in zip(animation_list, animation_list[1:])), str(animation_list))
    harness.check("the scene lasts the last line's end plus the style's tail",
                  abs(timing["duration"] - (animation_list[-1]["end"] + style.tail_after_last_line_s)) < 0.02, str(timing["duration"]))
    scene_info = soundfile.info(output_root / timing["audio"])
    harness.check("the scene's file is that long and at that rate", scene_info.samplerate == RATE
                  and abs(scene_info.duration - timing["duration"]) < 0.02, str((scene_info.samplerate, scene_info.duration)))
    harness.check("every line has its own file", all((output_root / animation["audio"]).is_file() for animation in animation_list))
    harness.check("each line carries its words, its speaker and the fields the other phases read",
                  all({"index", "start", "end", "speechStart", "speechEnd", "seconds", "words", "text", "cue", "speaker", "audio"} <= set(animation)
                      for animation in animation_list))
    harness.check("the left-out cues are in the record (no second name, so no deep slam)",
                  "announcer-slam-deep at name#2.start" in timing["announcer"]["skippedCues"], str(timing["announcer"]["skippedCues"]))


def test_a_line_with_no_kind_a_name_not_in_its_words_and_a_style_that_does_not_exist_are_refused_by_name():
    no_kind = _build_scene()
    del no_kind["animations"][1]["announcerKind"]
    wrong_name = _build_scene()
    wrong_name["animations"][4]["announcerName"] = "Haiku"
    for scene, expected, error in ((no_kind, "animation 2", AnnouncerOpeningRefused), (wrong_name, "Haiku", AnnouncerOpeningRefused),
                                   (_build_scene(announcer="no-such-style"), "no-such-style", AnnouncerStyleUnknown)):
        with _serving(answer_list=LINE_TEXT_LIST) as (request_list, _):
            try:
                _narrate(scene=scene, output_root=Path(tempfile.mkdtemp()))
                harness.check(f"{expected} is refused", False, "it was spoken")
            except error as refused:
                harness.check(f"{expected} is refused and named", expected in str(refused), str(refused))
            harness.check(f"nothing was spoken for {expected} before the refusal", request_list == [], str(len(request_list)))


def test_without_a_speech_reader_the_lines_are_spoken_once_and_the_record_says_they_were_not_checked():
    with _serving(answer_list=None) as (request_list, _):
        timing = _narrate(scene=_build_scene(), output_root=Path(tempfile.mkdtemp()))
    harness.check("each line was spoken once", len(request_list) == 5, str(len(request_list)))
    name_line = timing["animations"][4]
    harness.check("the line's check and the name's check say not_run", name_line["voiceCheck"]["state"] == "not_run"
                  and name_line["nameCheck"]["state"] == "not_run", str(name_line["nameCheck"]))


def test_the_name_is_matched_by_how_close_its_letters_are_to_what_the_reader_wrote():
    for heard, name, expected in (("Quen three point six", "Qwen", True), ("Queen three point six", "Qwen", False),
                                  ("Quinn three point six", "Qwen", False), ("claude haiku four five", "Claude Haiku", True),
                                  ("glad hike you", "Claude Haiku", False), ("cloud haiku four five", "Claude Haiku", True), ("", "Qwen", False)):
        similarity = announcer_opening_service.measure_name_similarity(name=name, heard_text=heard)
        harness.check(f"{name!r} in {heard!r} is {'heard' if expected else 'not heard'} ({similarity:.2f})",
                      (similarity >= announcer_opening_service.NAME_MATCH_MIN) == expected, str(similarity))


def test_the_real_pitch_and_loudness_steps_make_the_opening_at_the_scenes_rate():
    output_root = Path(tempfile.mkdtemp())
    with _serving(answer_list=LINE_TEXT_LIST):
        announcer_mix_service.apply_pitch_and_tempo, announcer_mix_service.set_loudness = (
            _real_apply_pitch_and_tempo, _real_set_loudness)
        timing = _narrate(scene=_build_scene(), output_root=output_root)
    scene_info = soundfile.info(output_root / timing["audio"])
    harness.check("the finished opening is one channel at the scene's rate", (scene_info.channels, scene_info.samplerate) == (1, RATE),
                  str(scene_info))
    harness.check("its loudness before it was set was measured", timing["announcer"]["loudnessBeforeLufs"] is not None,
                  str(timing["announcer"]))


_real_apply_pitch_and_tempo = announcer_mix_service.apply_pitch_and_tempo
_real_set_loudness = announcer_mix_service.set_loudness
