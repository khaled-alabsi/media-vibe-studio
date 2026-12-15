"""A Studio project's own voice settings: `voiceTake` is the take every line without a take of its own is spoken in, and
`voiceSpeed` the narrator's speed (1.1 is 10% faster), so one project can be built for one channel at 1.1 in take 42 and
its copy for another channel at 1.0 in take 43. A wrong value is refused by name. No model is loaded here."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from support import harness

import config
from services import narration_service
from services import studio_project_service
from services import tts_service

TEMPLATE = sorted(config.TEMPLATE_NAMES)[0]


def _build_project(**voice_settings) -> dict:
    animation_list = [{"words": "Its own take.", "mood": "calm", "events": [], "take": 7},
                      {"words": "No take of its own.", "mood": "calm", "events": []}]

    return {"name": "Voice settings", "kind": "short", **voice_settings,
            "scenes": [{"title": "Scene", "template": TEMPLATE, "animations": animation_list}]}


def _build_lines(project: dict) -> list[dict]:
    script = studio_project_service._build_script(project=project, slug_list=["s01-scene"])

    return script["scenes"][0]["animations"]


def test_a_line_with_no_take_of_its_own_is_spoken_in_the_projects_take():
    own, plain = _build_lines(_build_project(voiceTake=43))
    harness.check("a line's own take stays", own["take"] == 7, str(own))
    harness.check("a line with none gets the project's take", plain["take"] == 43, str(plain))
    _, unset = _build_lines(_build_project())
    harness.check("with no project take, a line with none has no take", "take" not in unset, str(unset))


def test_every_line_carries_the_projects_speed_and_none_at_the_voices_own_pace():
    line_list = _build_lines(_build_project(voiceSpeed=1.1))
    harness.check("every line is spoken at 1.1", [line.get("speed") for line in line_list] == [1.1, 1.1], str(line_list))
    plain_list = _build_lines(_build_project(voiceSpeed=1.0))
    harness.check("at 1.0 no line carries a speed", all("speed" not in line for line in plain_list), str(plain_list))


def test_a_wrong_take_or_speed_is_refused_by_name():
    for voice_settings, name in [({"voiceTake": 0}, "voiceTake"), ({"voiceTake": "43"}, "voiceTake"),
                                 ({"voiceSpeed": 3}, "voiceSpeed"), ({"voiceSpeed": True}, "voiceSpeed")]:
        try:
            _build_lines(_build_project(**voice_settings))
        except studio_project_service.BadTarget as refused:
            harness.check(f"{voice_settings} is refused naming {name}", name in str(refused), str(refused))
            continue
        harness.check(f"{voice_settings} is refused", False, "no error")


def test_the_narration_speaks_a_line_at_its_speed_and_speaks_it_again_faster_still():
    asked: list[tuple[float, int | None]] = []
    original = narration_service.tts_service.speak_animation
    folder = Path(tempfile.mkdtemp())

    def fake_speak(text, language, mood="calm", voice=None, speed_factor=1.0, personality="", seed=None):
        asked.append((speed_factor, seed))
        target = folder / f"said-{len(asked)}.wav"
        tts_service.soundfile.write(target, tts_service.np.zeros(2400, dtype=tts_service.np.float32), 24000)
        return target

    narration_service.tts_service.speak_animation = fake_speak
    try:
        animation = {"text": "Bikini Atoll.", "mood": "calm", "take": 42, "speed": 1.1}
        for speed_factor in (1.0, 0.9):
            narration_service._write_animation_audio(animation=animation, language="en", voice=None,
                                                     animation_path=folder / "out.wav", speed_factor=speed_factor)
    finally:
        narration_service.tts_service.speak_animation = original
        shutil.rmtree(folder, ignore_errors=True)
    rounded_list = [(round(speed, 3), seed) for speed, seed in asked]
    harness.check("the line is said at 1.1 in take 42, and a second saying multiplies its own pace with 1.1",
                  rounded_list == [(1.1, 42), (0.99, 42)], str(rounded_list))
