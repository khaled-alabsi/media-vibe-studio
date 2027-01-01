"""A new voice laid over a finished video speaks each sentence near its place in the picture, and no two sentences run into each other."""

import importlib.util
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "mix_new_voice.py"


def _load_script():
    """Give me the script as a module."""

    spec = importlib.util.spec_from_file_location("mix_new_voice_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


def _build_sentences(start_list: list[float], end_second: float) -> list[dict]:
    """Give me sentences that start at these seconds, each with the next one's start."""

    next_list = [*start_list[1:], end_second]

    return [{"start": start, "end": start + 1, "next_start": next_start} for start, next_start in zip(start_list, next_list)]


def _count_overlaps(start_list: list[float], speed_list: list[float], seconds_list: list[float]) -> int:
    """Give me how many sentences begin before the one before them has ended."""

    end_list = [start + seconds / speed for start, speed, seconds in zip(start_list, speed_list, seconds_list)]

    return sum(next_start < end for end, next_start in zip(end_list, start_list[1:]))


def test_a_slow_voice_spoke_two_sentences_at_the_same_time_defect():
    # Defect: a sentence longer than its place at the largest speed ran on into the next one, so the slow Arabic voice spoke two sentences at once,
    # although the picture had seconds of quiet beside them.
    # Fix: a sentence may begin a little earlier or later than the first voice did, where its neighbours leave room.
    script = _load_script()
    sentence_list = _build_sentences(start_list=[1.0, 5.0, 7.0, 12.0], end_second=16.0)
    seconds_list = [2.0, 3.0, 2.0, 2.0]               # the second one has 2 seconds of room and needs 2.4 at the largest speed

    placing = script.place_lines(sentence_list=sentence_list, seconds_list=seconds_list, largest_speed=1.25)

    overlap_count = _count_overlaps(start_list=placing.start_list, speed_list=placing.speed_list, seconds_list=seconds_list)
    harness.check("no sentence runs into the next one", overlap_count == 0, f"{overlap_count} do")
    harness.check("none of them is too late", placing.late_list == [], str(placing.late_list))
    harness.check("the long one begins earlier", 4.5 <= placing.start_list[1] < 5.0, str(placing.start_list[1]))
    harness.check("a sentence with room stays at its place", placing.start_list[0] == 1.0 and placing.start_list[3] == 12.0, str(placing.start_list))


def test_a_video_is_spoken_only_as_fast_as_it_needs():
    script = _load_script()
    roomy_list = _build_sentences(start_list=[0.0, 5.0], end_second=10.0)
    tight_list = _build_sentences(start_list=[0.0, 2.0, 4.0, 6.0], end_second=8.0)

    roomy = script.place_lines(sentence_list=roomy_list, seconds_list=[3.0, 3.0], largest_speed=1.5)
    tight = script.place_lines(sentence_list=tight_list, seconds_list=[2.7, 2.7, 2.7, 2.7], largest_speed=1.5)

    harness.check("with room the voice keeps its own pace", roomy.speed_list == [1.0, 1.0], str(roomy.speed_list))
    harness.check("without room it goes past the first limit", 1.25 < max(tight.speed_list) <= 1.5, str(tight.speed_list))
    harness.check("and then all sentences fit", tight.late_list == [], str(tight.late_list))


def test_sentences_that_cannot_fit_are_named():
    script = _load_script()
    sentence_list = _build_sentences(start_list=[0.0, 1.0, 2.0], end_second=12.0)

    placing = script.place_lines(sentence_list=sentence_list, seconds_list=[4.0, 4.0, 2.0], largest_speed=1.25)

    overlap_count = _count_overlaps(start_list=placing.start_list, speed_list=placing.speed_list, seconds_list=[4.0, 4.0, 2.0])
    harness.check("the two sentences pushed too far are named", placing.late_list == [1, 2], str(placing.late_list))
    harness.check("they still do not run into each other", overlap_count == 0, f"{overlap_count} do")


def test_the_painted_place_of_the_first_words_stood_bare_after_a_short_sentence_defect():
    # Defect: a Turkish sentence was spoken 1.8 seconds faster than the English one, its subtitle left with the voice, and the smeared foot of a post
    # that had been painted behind the English words was seen.
    # Fix: a sentence's last subtitle stays until the first language's one ends, and never into the next sentence.
    script = _load_script()
    subtitle_line = "Dialogue: 0,0:00:05.00,0:00:06.00,Speech,,0,0,0,,Text"
    sentence_list = [{"start": 1.0, "end": 6.0, "next_start": 6.2, "subtitles": [{"line": 0, "letters": 4}, {"line": 1, "letters": 4}]},
                     {"start": 6.2, "end": 9.0, "next_start": 12.0, "subtitles": [{"line": 2, "letters": 4}]}]
    with tempfile.TemporaryDirectory() as folder:
        subtitle_file = Path(folder) / "turkish.ass"
        subtitle_file.write_text("\n".join([subtitle_line] * 3) + "\n", encoding="utf-8")
        script.time_subtitles(subtitle_file=subtitle_file, sentence_list=sentence_list, start_list=[1.0, 5.8], spoken_seconds_list=[1.75, 1.0])
        written_list = [line.split(",")[1:3] for line in subtitle_file.read_text(encoding="utf-8").splitlines()]

    harness.check("the first subtitle still changes with the voice", written_list[0] == ["0:00:01.00", "0:00:02.00"], str(written_list[0]))
    harness.check("the last one stays until the next sentence begins", written_list[1] == ["0:00:02.00", "0:00:05.80"], str(written_list[1]))
    harness.check("with nothing after it, it stays as long as the first language's", written_list[2] == ["0:00:05.80", "0:00:09.00"], str(written_list[2]))


def test_a_late_subtitle_stood_on_a_sign_that_came_at_its_place_defect():
    # Defect: the slow Arabic "Listen." stayed on the picture while the sign "Acrylic lands" came at the same place, and the two lay over each other.
    # Fix: a sentence's last subtitle leaves when a sign that nobody speaks comes at its place. A sign at another place changes nothing.
    script = _load_script()
    line_list = [r"Dialogue: 0,0:00:03.00,0:00:03.30,Top,,0,0,0,,{\pos(520,222)}Listen.",
                 r"Dialogue: 0,0:00:03.20,0:00:08.00,Tube,,0,0,0,,{\pos(357,339)}COPPER",
                 r"Dialogue: 0,0:00:03.40,0:00:04.20,Landing,,0,0,0,,{\pos(520,222)\fad(0,170)}Acrylic lands"]
    sentence = {"start": 3.0, "end": 3.3, "next_start": 8.0, "subtitles": [{"line": 0, "letters": 7}]}
    with tempfile.TemporaryDirectory() as folder:
        subtitle_file = Path(folder) / "arabic.ass"
        subtitle_file.write_text("\n".join(line_list) + "\n", encoding="utf-8")
        script.time_subtitles(subtitle_file=subtitle_file, sentence_list=[sentence], start_list=[3.0], spoken_seconds_list=[1.0])
        written_list = subtitle_file.read_text(encoding="utf-8").splitlines()

    harness.check("the subtitle leaves when the sign comes", written_list[0].startswith("Dialogue: 0,0:00:03.00,0:00:03.40,"), written_list[0])
    harness.check("the signs keep their times", written_list[1:] == line_list[1:], str(written_list[1:]))


def test_subtitles_follow_a_sentence_that_begins_earlier():
    script = _load_script()
    subtitle_line = "Dialogue: 0,0:00:05.00,0:00:06.00,Speech,,0,0,0,,Text"
    sentence = {"start": 5.0, "end": 6.0, "next_start": 9.0, "subtitles": [{"line": 0, "letters": 4}]}
    with tempfile.TemporaryDirectory() as folder:
        subtitle_file = Path(folder) / "arabic.ass"
        subtitle_file.write_text(subtitle_line + "\n", encoding="utf-8")
        script.time_subtitles(subtitle_file=subtitle_file, sentence_list=[sentence], start_list=[4.6], spoken_seconds_list=[2.0])
        written = subtitle_file.read_text(encoding="utf-8")

    harness.check("the subtitle begins with the voice", written.startswith("Dialogue: 0,0:00:04.60,0:00:06.85,"), written)
