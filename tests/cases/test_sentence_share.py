"""Two videos of one person never say the same sentence: the script check names each line another finished video already says."""

import json
import tempfile
from pathlib import Path

from support import harness

from services import sentence_share_service

FIRST_VIDEO = ["\"I never wanted a boat.\"", "Mary Hill, the star of The Lighthouse, said these words to a newspaper in Leeds.",
               "Her father had sold the family's boat after one bad winter."]
NEW_VIDEO = ["\"Nobody taught me to sing.\"", "Mary Hill, the star of The Lighthouse, spoke of it on the radio in nineteen ninety.",
             "Her music teacher had sent every other child home that day."]


def _find_shared(line_list: list[str],
                 sample_name: str = "Mary Hill: the boat (quotation)",
                 sample_line_list: list[str] | None = None) -> list[str]:
    """Give me what the check says of the script beside one finished video."""

    with tempfile.TemporaryDirectory() as folder:
        sample_dir = Path(folder) / "finished"
        sample_dir.mkdir()
        animation_list = [{"words": line} for line in sample_line_list or FIRST_VIDEO]
        (sample_dir / "project.json").write_text(json.dumps({"name": sample_name, "scenes": [{"animations": animation_list}]}), encoding="utf-8")

        return sentence_share_service.find_shared_sentences(line_list=line_list, sample_folder=Path(folder))


def test_a_sentence_of_another_video_of_the_person_is_named_defect():
    # Defect: seven of nine videos about one actor called him the star of the same film, and the owner heard it in each of them.
    # Fix: `mvs check-script` names the line, the words and the videos that say them, before any voice is made.
    fault_list = _find_shared(NEW_VIDEO)
    harness.check("one line is named", len(fault_list) == 1, str(fault_list))
    harness.check("with the whole shared part and the video", "\"mary hill the star of the lighthouse\"" in fault_list[0]
                  and "Mary Hill: the boat (quotation)" in fault_list[0] and "line 2" in fault_list[0], str(fault_list))
    other_words = [NEW_VIDEO[0], "Mary Hill, who had cleaned hotel rooms until then, spoke of it on the radio.", NEW_VIDEO[2]]
    harness.check("other words pass", _find_shared(other_words) == [], str(_find_shared(other_words)))


def test_a_works_full_title_is_a_name_and_no_repeated_sentence_defect():
    # Defect: a style asks every video to say its series' full title the first time, and the check refused that title in the
    # second video of an actor as words another finished video says.
    # Fix: words that stand wholly inside one name (capitalized words, with "of", "the", "and" or a colon between them) are free.
    said = ["\"I never wanted a boat.\"", "Her best part was in Tales of the Sea: The Long Way Home, a series about a ferry.",
            FIRST_VIDEO[2]]
    title_only = [NEW_VIDEO[0], "Mary Hill played a cook on Tales of the Sea: The Long Way Home.", NEW_VIDEO[2]]
    harness.check("the title alone passes", _find_shared(title_only, sample_line_list=said) == [],
                  str(_find_shared(title_only, sample_line_list=said)))
    more = [*NEW_VIDEO, "Her best part was in Tales of the Sea: The Long Way Home."]
    harness.check("the sentence round the title is still named", len(_find_shared(more, sample_line_list=said)) == 1,
                  str(_find_shared(more, sample_line_list=said)))


def test_the_narrators_lines_of_a_json_script_are_read_without_silence_and_recordings():
    script = {"scenes": [{"lines": [{"words": "", "seconds": 4}, {"words": NEW_VIDEO[1], "photo": 1}]},
                         {"lines": [{"words": "I sang for them.", "recording": "talk.mp4@1-3"}, {"words": NEW_VIDEO[2], "photo": 2}]}]}
    harness.check("only what the narrator speaks", sentence_share_service.list_narrator_lines(script) == NEW_VIDEO[1:])


def test_another_person_a_quotation_and_a_version_of_the_video_are_left_alone():
    harness.check("a video of another person", _find_shared(NEW_VIDEO, sample_name="Who was Ann Miller") == [])
    harness.check("a name after 'Who was' is the person", len(_find_shared(NEW_VIDEO, sample_name="Who was Mary Hill (film set)")) == 1)
    quoted = [NEW_VIDEO[0], "Mary Hill told the radio, \"I never wanted a boat in my life.\"", NEW_VIDEO[2]]
    quoted_sample = ["Mary Hill told a friend, \"I never wanted a boat in my life.\"", FIRST_VIDEO[2]]
    harness.check("a quotation is said as it was said", _find_shared(quoted, sample_line_list=quoted_sample) == [])
    harness.check("a version of the same video", _find_shared(FIRST_VIDEO) == [])
