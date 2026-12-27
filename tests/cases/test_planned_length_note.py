"""A Short whose words are planned close to the Shorts limit is named before its voice is made."""

from support import harness

from services import studio_project_service

LINE = "He played for them for decades, nearly always for free."   # 55 characters


def _build_project(line_count: int,
                   hold_s: float = 0.0,
                   voice_speed: float = 1.0,
                   resolution: tuple[int, int] = (1080, 1920)) -> dict:
    """Give me a project of 10 scenes with `line_count` lines in each, every scene's last line held for `hold_s`."""

    animation_list = [{"words": LINE} for _ in range(line_count - 1)] + [{"words": LINE, "hold": hold_s}]

    return {"language": "en", "resolution": list(resolution), "voiceSpeed": voice_speed,
            "scenes": [{"id": f"s{number:02d}", "animations": animation_list} for number in range(1, 11)]}


def test_a_short_planned_past_the_limit_is_named_before_the_voice_defect():
    # Defect: a Short of 24 lines passed every check, and only after each line was spoken did the build refuse it at 187.4 s.
    # Fix: the planned length is worked out from the words, pauses and holds before the voice, and a Short close to the limit is named.
    # 10 scenes of 3 lines: 1,650 characters at 15.5 a second (106.5 s), 20 pauses of 0.9 s, 10 closing pauses of 1.8 s
    harness.check("142 s planned pass", studio_project_service.list_planned_length_notes(_build_project(line_count=3)) == [])
    note_list = studio_project_service.list_planned_length_notes(_build_project(line_count=3, hold_s=4.0))
    harness.check("40 s of holds more bring it to about 182 s, and it is named", len(note_list) == 1 and "about 182 s" in note_list[0], str(note_list))


def test_a_short_planned_past_the_limit_is_refused_before_the_voice_defect():
    # Defect: a Short planned at 182 s was only named in the build's log, its 32 lines were spoken, and then it was refused at 187.2 s.
    # Fix: the build refuses a Short whose plan alone passes the limit, before a line is spoken.
    refusal_list = studio_project_service.list_planned_length_refusals(_build_project(line_count=3, hold_s=4.0))
    harness.check("182 s planned is refused", len(refusal_list) == 1 and "about 182 s" in refusal_list[0] and "178.5 s" in refusal_list[0], str(refusal_list))
    harness.check("175 s planned is not", studio_project_service.list_planned_length_refusals(_build_project(line_count=3, hold_s=3.3)) == [])
    wide_project = _build_project(line_count=5, hold_s=4.0, resolution=(1920, 1080))
    harness.check("a wide video is not", studio_project_service.list_planned_length_refusals(wide_project) == [])


def test_a_voice_sped_up_counts_with_its_speed():
    # 33 s of holds more plan 175 s at the voice's own speed; at 1.1 the 106.5 s of words take 96.8 s, so 166 s
    is_plain_named = bool(studio_project_service.list_planned_length_notes(_build_project(line_count=3, hold_s=3.3)))
    is_fast_named = bool(studio_project_service.list_planned_length_notes(_build_project(line_count=3, hold_s=3.3, voice_speed=1.1)))
    harness.check("the plain voice is named", is_plain_named)
    harness.check("the faster voice passes", not is_fast_named)


def test_a_wide_video_has_no_shorts_limit():
    wide_project = _build_project(line_count=5, hold_s=4.0, resolution=(1920, 1080))
    harness.check("a wide video passes", studio_project_service.list_planned_length_notes(wide_project) == [])
