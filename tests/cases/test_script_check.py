"""`mvs check-script`: the faults of a who-is script a program can count are named before a checker reads it."""

import argparse
import contextlib
import io
import tempfile
from pathlib import Path

from support import harness

from cli import script_check_command
from services import script_check_service

SCRIPT = """# Script draft 1

THREAD: she wanted to fly, only men flew there, and it cost her a leg.
PEAK: E2
CHOICE: "He caught me every time"

## Scene 1: the circus (1960)

1. She joined a circus to fly. (E1, E2)
2. But only men flew there. (E1, E2, BBC) · contrast: "to fly"

TURN: from a wish, to a closed door.
LEFT OPEN: what does she do now?

## Scene 2: the night (1962)

3. So she trained at night with Paul. (E2) · cause: "only men flew there" · because: she lost her chance, since "only men flew there"
4. "He caught me every time, and I never once thought of what would happen if one day he did not catch me." (E2) · goes_on: "with Paul"

TURN: from a closed door, to a partner.
LEFT OPEN: does he go on catching her?

## Scene 3: the question

5. (after a pause) Whom would you trust to catch you? (playbook's ending)
"""


def _find_faults(old: str = "",
                 new: str = "",
                 narration_seconds: float = 170) -> list[str]:
    """Give me the faults of the script with one part of it changed."""

    return script_check_service.find_script_faults(script_text=SCRIPT.replace(old, new) if old else SCRIPT,
                                                   narration_seconds=narration_seconds)


def _check_one_fault(name: str,
                     fault_list: list[str],
                     words: str) -> None:
    harness.check(name, len(fault_list) == 1 and words in fault_list[0], str(fault_list))


def test_a_whole_script_has_no_fault_and_a_long_quotation_is_left_alone():
    harness.check("nothing is found", _find_faults() == [], str(_find_faults()))


def test_faults_a_checker_found_by_reading_are_counted_by_the_program_defect():
    # Defect: of the 67 broken rules that 13 rounds of a paid checker found in two scripts, 11 could be counted by a program.
    # Fix: `mvs check-script` names them before any checker reads the script.
    _check_one_fault("a scene with nothing left open", _find_faults("LEFT OPEN: what does she do now?\n", ""), "LEFT OPEN")
    _check_one_fault("a scene with no turn", _find_faults("TURN: from a wish, to a closed door.\n", ""), "`turn`")
    _check_one_fault("no thread", _find_faults("THREAD: she", "She"), "`thread`")
    _check_one_fault("a link to words the line before does not say", _find_faults('contrast: "to fly"', 'contrast: "to swim"'), "to swim")
    _check_one_fault("a line with no source", _find_faults(" (playbook's ending)", ""), "names no event")
    _check_one_fault("a sentence over 15 words",
                     _find_faults("So she trained at night with Paul.", "So she trained at night with Paul, who had come to the circus from a "
                                  "small town in the north."), "20 words")
    _check_one_fault("more words than the time holds", _find_faults(narration_seconds=10), "more than the 22")


def test_the_best_event_is_told_in_at_least_four_lines():
    _check_one_fault("no peak named", _find_faults("PEAK: E2\n", ""), "`PEAK:")
    _check_one_fault("a peak told in two lines", _find_faults("PEAK: E2", "PEAK: E1"), "2 lines")
    _check_one_fault("E1 is not E12", _find_faults("PEAK: E2", "PEAK: E"), "0 lines")


def test_the_choice_line_stands_in_the_spoken_words_or_says_the_note_holds_none():
    _check_one_fault("no choice line", _find_faults('CHOICE: "He caught me every time"\n', ""), "`CHOICE:")
    _check_one_fault("words no line says", _find_faults('CHOICE: "He caught me every time"', 'CHOICE: "she could lose a leg"'),
                     "she could lose a leg")
    none_list = _find_faults('CHOICE: "He caught me every time"', "CHOICE: none in the note")
    harness.check("a note with no choice passes", none_list == [], str(none_list))


def test_three_lines_in_a_row_that_only_go_on_are_named():
    fourth_line = 'catch me." (E2) · goes_on: "with Paul"\n'
    two_lines = f'{fourth_line}5. She trusted him. (E2) · goes_on: "caught me every time"\n'
    two_list = _find_faults(fourth_line, two_lines)
    harness.check("two in a row are no fault", two_list == [], str(two_list))
    _check_one_fault("the third is named", _find_faults(fourth_line, f'{two_lines}6. She flew higher. (E2) · goes_on: "trusted him"\n'),
                     "Scene 2: the night (1962), line 4")


def test_a_new_scene_that_only_goes_on_is_named_defect():
    # Defect: "It haunted Johnny all his life." was followed, in a new scene, by "Johnny joined the Air Force": the link `goes_on` picked up
    # his name, every check passed, and the owner heard "No natural smooth transition".
    # Fix: the first line of a scene answers, causes or contrasts; `goes_on` stands only inside a scene.
    _check_one_fault("the first line of a scene", _find_faults('cause: "only men flew there"', 'goes_on: "only men flew there"'),
                     "opens a new scene with a `goes_on` link")


def test_a_contrast_that_no_word_says_is_named_defect():
    # Defect: "In two thousand two, he recorded the song Hurt" stood as a contrast to a sentence on prisoners thirty years earlier.
    # Fix: a line called a contrast holds a word a listener hears it by.
    fourth_line = 'catch me." (E2) · goes_on: "with Paul"\n'
    _check_one_fault("a contrast only the script file knows",
                     _find_faults(fourth_line, f'{fourth_line}5. She recorded a song. (E2) · contrast: "caught me every time"\n'),
                     "has no word that says one")
    for sentence in ("Still, men flew there.", "Women didn't fly there.", "Nobody asked her."):
        fault_list = [fault for fault in _find_faults("But only men flew there.", sentence) if "no word that says one" in fault]
        harness.check(f"{sentence!r} says its contrast", fault_list == [], str(fault_list))


def test_a_short_that_tells_too_many_events_is_named_defect():
    # Defect: a Short told 17 events in 25 lines, so no words were left to lead from one to the next; the owner: "No logical sequence of
    # sentences".
    # Fix: a Short tells at most 12 events; a long video is not counted.
    limit = script_check_service.MAX_SHORT_EVENTS
    most_events = ", ".join(f"E{number}" for number in range(1, limit + 1))
    fault_list = _find_faults("(E1, E2)", f"({most_events})")
    harness.check("the most a Short tells passes", fault_list == [], str(fault_list))
    too_many = f"({most_events}, E{limit + 1})"
    _check_one_fault("one more is named", _find_faults("(E1, E2)", too_many), f"tells {limit + 1} events")
    long_list = _find_faults("(E1, E2)", too_many, narration_seconds=900)
    harness.check("a long video may tell them", long_list == [], str(long_list))


def test_a_cause_with_no_spoken_reason_is_named_defect():
    # Defect: "The boy's parents went to the police. So his mother suggested America." passed as a cause, and the viewer never heard
    # what the police had to do with America.
    # Fix: a line with a `cause` link quotes, after `because:`, the spoken words that say what somebody wanted, feared, got or lost.
    reason = ' · because: she lost her chance, since "only men flew there"'
    _check_one_fault("a cause with no reason", _find_faults(reason, ""), "has no `because:`")
    _check_one_fault("a reason nobody says", _find_faults(reason, ' · because: she wanted "to be paid"'), "'to be paid'")
    _check_one_fault("a reason with no person", _find_faults(reason, ' · because: "only men flew there"'), "has no `because:`")
    _check_one_fault("a reason said only two lines before", _find_faults(reason, ' · because: she wanted "joined a circus"'),
                     "'joined a circus'")


def test_two_lines_in_a_row_that_open_on_a_time_are_named():
    both_list = _find_faults("1. She joined", "1. In nineteen sixty, she joined")
    harness.check("one time alone is no fault", both_list == [], str(both_list))
    changed = SCRIPT.replace("1. She joined", "1. In nineteen sixty, she joined").replace("2. But only", "2. But that summer, only")
    _check_one_fault("the second time is named", script_check_service.find_script_faults(script_text=changed), "opens on a time")
    for opening in ("Early the next morning, she", "Five years later, she", "On the first of April, she", "Then she"):
        harness.check(f"{opening!r} opens on a time", bool(script_check_service.TIME_OPENING.match(opening)))
    for opening in ("In their tent, she", "But she stayed", "After Paul, she"):
        harness.check(f"{opening!r} does not", not script_check_service.TIME_OPENING.match(opening))


def test_a_name_followed_by_too_is_heard_as_a_king_defect():
    # Defect: "His agents called the name Keanu too ethnic." was spoken three times and heard each time as "Keanu II ethnic".
    # Fix: the check names a name with "too" right after it, before the voice is made.
    _check_one_fault("the line is named", _find_faults("But only men flew there.", "But they called Ann too small, and only men flew there."),
                     "Ann the second")
    year_list = _find_faults("But only men flew there.", "In two thousand five, only men flew there.")
    harness.check("a year after 'In' is none", year_list == [], str(year_list))


def test_a_marriage_with_nobody_named_is_named_defect():
    # Defect: "When she married at eighteen, her studio used the wedding to advertise a film." passed, and the viewer asked: married to whom?
    # Fix: a sentence that speaks of a marriage, a husband or a wife names that person itself, not the sentence after it.
    title = ("# Script draft 1", "# Script: Ann Example (style `who-is-actor`), draft 1")
    for sentence in ("When she married at eighteen, only men flew there.", "Both were married to others.", "Ann had a husband.",
                     "Only men flew there. Her last wedding came."):
        changed = SCRIPT.replace(*title).replace("But only men flew there.", f"{sentence} But only men flew there.")
        _check_one_fault(f"{sentence!r} is refused", script_check_service.find_script_faults(script_text=changed), "does not say with whom")
    for sentence in ("At eighteen, she married Paul.", "Paul's wife left.", "Their marriage ended.", 'She said "I had a husband."'):
        changed = SCRIPT.replace(*title).replace("But only men flew there.", f"{sentence} But only men flew there.")
        fault_list = script_check_service.find_script_faults(script_text=changed)
        harness.check(f"{sentence!r} passes", fault_list == [], str(fault_list))


def test_the_dots_of_a_cut_quotation_are_no_word_defect():
    # Defect: a script of 374 spoken words, the most that fit, was refused for 375, since the "..." of its quotation was counted.
    fault_list = _find_faults("to fly.", "to ... fly.", narration_seconds=5)
    harness.check("the count is the one without the dots", any("has 47 spoken words" in fault for fault in _find_faults(narration_seconds=5))
                  and any("has 47 spoken words" in fault for fault in fault_list), str(fault_list))


def test_the_person_s_own_recording_counts_by_its_seconds_defect():
    # Defect: a script with 352 narrated words was refused for 386, since the words of the person's own recording were counted as the
    # narrator's.
    # Fix: a line whose source says `recording 39.5 to 44.5` takes its seconds from the time the narrator has, and none of its words count.
    quoted, recorded = 'catch me." (E2)', 'catch me." (E2, film 2015, recording 39.5 to 44.5)'
    _check_one_fault("the narrator's words stand against the seconds the recording leaves", _find_faults(quoted, recorded, narration_seconds=10),
                     "25 spoken words, more than the 11 that fit 5 s")
    fault_list = _find_faults(quoted, recorded, narration_seconds=17)
    harness.check("they fit once the recording has its time", fault_list == [], str(fault_list))
    _check_one_fault("a source that only names a recording is the narrator's line",
                     _find_faults(quoted, 'catch me." (E2, a recording of 1960)', narration_seconds=17), "47 spoken words")


def test_a_short_cut_into_many_lines_is_too_long_defect():
    # Defect: a script of 374 words in 28 lines passed the check and was refused after its voice was made, at 182.2 seconds: the pause
    # after each line and each scene was not counted.
    # Fix: the check adds the pauses, so the same number of words passes in few lines and is named in many.
    sentence = "She trained at night with Paul over the ring."                                     # 9 words
    head = ("THREAD: she wanted to fly.\nPEAK: E2\nCHOICE: none in the note\n\n## Scene 1: the night\n\n"
            "TURN: from a wish, to a partner.\n")
    link_list = [""] + [' · goes_on: "with Paul"'] * 39
    link_list[2::2] = [' · cause: "with Paul" · because: she got "Paul"'] * len(link_list[2::2])   # never three goes_on in a row
    many_text = "\n".join(f"{number}. {sentence} (E2){link}" for number, link in enumerate([*link_list, link_list[-1]], start=1))
    few_text = "\n".join(f"{number}. {sentence} {sentence} (E2){link}" for number, link in enumerate(link_list[:20], start=1))
    _check_one_fault("369 words in 41 lines are too long", script_check_service.find_script_faults(script_text=head + many_text),
                     "with the pauses of its 41 lines")
    few_list = script_check_service.find_script_faults(script_text=head + few_text)
    harness.check("360 words in 20 lines fit", few_list == [], str(few_list))


def test_a_part_whose_story_goes_on_ends_on_its_question_and_that_line_defect():
    # Defect: part one of a character, which ends on its question and then "The story goes on in part two.", was refused for a
    # closing scene with no `turn` and no `link`, since the script had no way to say that another part follows.
    # Fix: a script says `NEXT PART: <number>` under its `THREAD:`, and the check reads its last scene as the closing one.
    part = SCRIPT.replace("(playbook's ending)", "(playbook's ending)\n39. The story goes on in part two. (E2)")
    named = part.replace("PEAK: E2", "PEAK: E2\nNEXT PART: 2")
    named_list = script_check_service.find_script_faults(script_text=named)
    harness.check("a part that names the next one passes", named_list == [], str(named_list))
    unnamed_list = script_check_service.find_script_faults(script_text=part)
    harness.check("a script that names no next part is refused", any("`turn`" in fault for fault in unnamed_list), str(unnamed_list))


CHARACTER_HEAD = ('INTRODUCTION: work: "a series about a flying circus" · actor: "Ann Example plays her" · who: "the only woman on the ropes" · '
                  'kind: "She never says that she is afraid"\nSTORY LINES: 5\nDISCUSSION LINES: 1, 6\nCRITICISM LINES: none\n'
                  "ACTOR LINES: 1\n")
CHARACTER_SCRIPT = SCRIPT.replace("PEAK: E2\n", f"PEAK: E2\n{CHARACTER_HEAD}").replace(
    "1. She joined a circus to fly. (E1, E2)\n2. But",
    "1. Mara flies in a series about a flying circus. Ann Example plays her. (E1, E2)\n"
    '2. She is the only woman on the ropes. She never says that she is afraid. (E1) · goes_on: "Mara flies"\n3. But').replace(
    'contrast: "to fly"', 'contrast: "She is the only woman"').replace("\n4. \"He", "\n5. \"He").replace("\n3. So", "\n4. So").replace(
    "\n5. (after", "\n6. (after")
CHARACTER_WHERE = 'WHERE: the circus · "a series about a flying circus"'
CHARACTER_SCRIPT = CHARACTER_SCRIPT.replace("TURN: from a wish", f"{CHARACTER_WHERE}\nTURN: from a wish").replace(
    "TURN: from a closed door, to", "WHERE: the circus\nTURN: from a closed door, to")


def _find_character_faults(old: str = "",
                           new: str = "") -> list[str]:
    """Give me the faults of a script about a character of a series, with one part of it changed."""

    script_text = CHARACTER_SCRIPT.replace(old, new) if old else CHARACTER_SCRIPT

    return script_check_service.find_script_faults(script_text=script_text, is_character_told=True)


def test_a_character_with_no_proper_introduction_is_named_defect():
    # Defect: two videos went to the owner whose words named the actor in one line and then told an episode: "There are no proper introduction".
    # Fix: a script about a character quotes, on an `INTRODUCTION:` line, the spoken words that say the work, the actor, who the character is
    # and what kind of person, all said before the first line of the story.
    harness.check("a whole introduction passes", _find_character_faults() == [], str(_find_character_faults()))
    _check_one_fault("no introduction line", _find_character_faults(CHARACTER_HEAD.splitlines()[0] + "\n", ""), "`INTRODUCTION:")
    _check_one_fault("a part left out", _find_character_faults(' · kind: "She never says that she is afraid"', ""), "`kind`")
    _check_one_fault("words nobody says", _find_character_faults('actor: "Ann Example plays her"', 'actor: "played by Ann"'), "played by Ann")
    _check_one_fault("a part said after the story began", _find_character_faults("STORY LINES: 5", "STORY LINES: 2"), "after the story has begun")
    other_list = script_check_service.find_script_faults(script_text=SCRIPT)
    harness.check("a script about a real person needs none", other_list == [], str(other_list))


PERSON_HEAD = ('INTRODUCTION: did: "Mara Holm flew in a circus for thirty years" · work: "Her best-known act, the Blind Jump, was a leap with '
               'covered eyes" · known: "Whole cities stood in line to see her"\n')
PERSON_SCRIPT = SCRIPT.replace("PEAK: E2\n", f"PEAK: E2\n{PERSON_HEAD}").replace(
    "1. She joined a circus to fly. (E1, E2)",
    "1. Mara Holm flew in a circus for thirty years. Her best-known act, the Blind Jump, was a leap with covered eyes. Whole cities stood in "
    "line to see her. She joined a circus to fly. (E1, E2)")


def _find_person_faults(old: str = "",
                        new: str = "") -> list[str]:
    """Give me the faults of a script about the words of a real person, with one part of it changed."""

    script_text = PERSON_SCRIPT.replace(old, new) if old else PERSON_SCRIPT

    return script_check_service.find_script_faults(script_text=script_text, is_person_introduced=True)


def test_a_quotation_whose_speaker_is_never_introduced_is_named_defect():
    # Defect: a quotation video said "The writer Mark Twain wrote these words" and named no book of his: "there was no introduction and he is
    # not very obvious person to everyone".
    # Fix: the script quotes, on an `INTRODUCTION:` line, the spoken words that say what the person did, a best-known work and why people knew
    # them, all in its first third.
    harness.check("a whole introduction passes", _find_person_faults() == [], str(_find_person_faults()))
    _check_one_fault("no introduction line", _find_person_faults(PERSON_HEAD, ""), "`INTRODUCTION:")
    _check_one_fault("no work", _find_person_faults(' · work: "Her best-known act, the Blind Jump, was a leap with covered eyes"', ""), "`work`")
    _check_one_fault("words nobody says", _find_person_faults('known: "Whole cities stood in line to see her"', 'known: "Everybody loved her"'),
                     "Everybody loved her")
    late_list = _find_person_faults('known: "Whole cities stood in line to see her"', 'known: "So she trained at night with Paul"')
    _check_one_fault("a part said in the middle of the story", late_list, "first third")
    other_list = script_check_service.find_script_faults(script_text=SCRIPT)
    harness.check("a style that does not ask for it needs none", other_list == [], str(other_list))


def test_a_character_s_video_that_opens_on_its_part_number_is_named_defect():
    # Defect: a video began with "Part one: Colonel Jack O'Neil.", since its playbook asked for it: "starts with "part one" is not smooth start".
    # Fix: the first spoken words are about the character, and a script that opens on its part's number is refused.
    for opening in ("Part one: Mara flies", "This is part two. Mara flies", "Part 1, Mara flies"):
        script_text = CHARACTER_SCRIPT.replace("1. Mara flies", f"1. {opening}")
        fault_list = script_check_service.find_script_faults(script_text=script_text, is_character_told=True)
        _check_one_fault(f"{opening!r} is refused", fault_list, "Part 1")
    part_list = _find_character_faults("1. Mara flies", "1. Part of a circus, Mara flies")
    harness.check("a sentence that only holds the word `part` passes", part_list == [], str(part_list))


def test_a_character_s_video_that_retells_the_story_is_named_defect():
    # Defect: two videos about a character told an episode and a film from beginning to end: "It focuses more on the story then the
    # characters".
    # Fix: the script lists the lines that tell what happens in the work, and more than a third of all lines is refused.
    _check_one_fault("no list of the story's lines", _find_character_faults("STORY LINES: 5\n", ""), "`STORY LINES:")
    two_list = _find_character_faults("STORY LINES: 5", "STORY LINES: 4-5")
    harness.check("a third of the lines passes", two_list == [], str(two_list))
    _check_one_fault("more than a third is named", _find_character_faults("STORY LINES: 5", "STORY LINES: 3, 4-5"), "3 of its 6 lines")
    _check_one_fault("a line the script does not have", _find_character_faults("STORY LINES: 5", "STORY LINES: 5, 60"), "line 60")


def test_a_character_s_video_with_little_discussion_is_named_defect():
    # Defect: two videos described a character and told the story: "there are not much of criticism and discussion and analyses".
    # Fix: the script lists the lines that discuss the character and those that give the criticism; fewer than a third of all lines, or a
    # criticism of under four lines, is refused, and a note with no criticism says `none`.
    _check_one_fault("no list of the lines that discuss", _find_character_faults("DISCUSSION LINES: 1, 6\n", ""), "`DISCUSSION LINES:")
    _check_one_fault("fewer than a third", _find_character_faults("DISCUSSION LINES: 1, 6", "DISCUSSION LINES: 6"), "1 of its 6 lines")
    _check_one_fault("a line of the story discusses nothing", _find_character_faults("DISCUSSION LINES: 1, 6", "DISCUSSION LINES: 1, 5-6"),
                     "both as story and as discussion: 5")
    _check_one_fault("a line the script does not have", _find_character_faults("DISCUSSION LINES: 1, 6", "DISCUSSION LINES: 1, 6, 60"), "line 60")
    _check_one_fault("no list of the criticism", _find_character_faults("CRITICISM LINES: none\n", ""), "`CRITICISM LINES:")
    _check_one_fault("a criticism in one line", _find_character_faults("CRITICISM LINES: none", "CRITICISM LINES: 6"), "1 line")
    fault_list = _find_character_faults("DISCUSSION LINES: 1, 6\nCRITICISM LINES: none", "DISCUSSION LINES: 6\nCRITICISM LINES: 1-4")
    harness.check("the criticism counts as discussion", fault_list == [], str(fault_list))


def test_a_line_that_leaves_open_whether_it_means_the_actor_is_named_defect():
    # Defect: "Yet even the actor missed warmth in the early Picard" stood among lines about the captain, and photos of the actor under lines
    # about the captain: "I'm confused are you talking about the character or the actor?"
    # Fix: the script lists its lines about the actor; each says the actor's name, and no other line does.
    _check_one_fault("no list of the actor's lines", _find_character_faults("ACTOR LINES: 1\n", ""), "`ACTOR LINES:")
    _check_one_fault("a line about the actor with no name", _find_character_faults("ACTOR LINES: 1", "ACTOR LINES: 1, 2"), "line 2")
    _check_one_fault("a line that names the actor and is not listed", _find_character_faults("ACTOR LINES: 1", "ACTOR LINES: none"), "line 1")
    _check_one_fault("a line the script does not have", _find_character_faults("ACTOR LINES: 1", "ACTOR LINES: 1, 60"), "line 60")
    named_line = ("2. She is the only woman on the ropes. She never says", "2. Example trained for it. She is the only woman on the ropes. She never says")
    _check_one_fault("the surname alone is the actor too", _find_character_faults(*named_line), "line 2")
    lookalike_list = _find_character_faults("trained at night with Paul", "trained at night with Paul, for example")
    harness.check("a common word that is no name passes", lookalike_list == [], str(lookalike_list))


def test_a_broken_piece_as_an_answer_is_named_defect():
    # Defect: "So is he brave? Now, yes." passed every check, and the voice spoke the answer badly: "It was a question, then now".
    # Fix: what follows a question is a whole sentence; one of two words, or one that ends on a bare yes or no, is named, also in the next line.
    for answer in ("Now, yes.", "But by now, yes.", "Never.", "Then no."):
        fault_list = _find_character_faults("She never says that she is afraid. (E1)", f"She never says that she is afraid. Is she brave? {answer} (E1)")
        _check_one_fault(f"the answer {answer!r}", fault_list, "a broken piece")
    whole_list = _find_character_faults("She never says that she is afraid. (E1)",
                                        "She never says that she is afraid. Is she brave? We think she is. (E1)")
    harness.check("a whole answer passes", whole_list == [], str(whole_list))
    next_line_list = _find_character_faults("She never says that she is afraid. (E1) · goes_on: \"Mara flies\"\n3. But",
                                            "She never says that she is afraid. Is she? (E1) · goes_on: \"Mara flies\"\n3. No. But")
    _check_one_fault("a piece at the start of the next line", next_line_list, "a broken piece")


def test_a_trip_nobody_tells_is_named_defect():
    # Defect: a colonel "goes", and a later line speaks of "a boy on that planet"; no line said where he went or that he arrived: "I didn't
    # hear that O'Neill went to a planet with a team".
    # Fix: each scene of a character's script says on `WHERE:` lines where its people are and which of its words bring them there.
    _check_one_fault("a scene with no place", _find_character_faults("WHERE: the circus\nTURN", "TURN"), "`WHERE:")
    _check_one_fault("words nobody says", _find_character_faults(CHARACTER_WHERE, 'WHERE: the circus · "she arrives at the circus"'),
                     "she arrives at the circus")
    _check_one_fault("a new place with no words", _find_character_faults("WHERE: the circus\nTURN", "WHERE: another planet\nTURN"),
                     "another planet")
    nowhere_list = _find_character_faults(f"{CHARACTER_WHERE}\n", "WHERE: nowhere\n")
    _check_one_fault("a place first reached with no words", nowhere_list, "the circus")
    two_list = _find_character_faults("WHERE: the circus\nTURN", 'WHERE: the circus\nWHERE: the empty tent · "trained at night"\nTURN')
    harness.check("a scene may hold two places", two_list == [], str(two_list))


def test_a_short_that_leaves_its_time_unused_is_named_defect():
    # Defect: a script of 226 words, 113 seconds, passed every check, and the owner: "Why too much is cut out / The video is only 2 min".
    # Fix: the check names a script shorter than its style's `shortest_video_seconds`, before the voice is made.
    fault_list = script_check_service.find_script_faults(script_text=SCRIPT, shortest_seconds=160)
    _check_one_fault("a script of half a minute", fault_list, "less than the 160 s")
    harness.check("a style with no least length passes", script_check_service.find_script_faults(script_text=SCRIPT) == [])
    long_list = script_check_service.find_script_faults(script_text=SCRIPT, narration_seconds=900, shortest_seconds=780)
    harness.check("a long video is measured once it is spoken", long_list == [], str(long_list))


def test_the_command_reads_a_script_s_demands_from_the_style_its_title_names():
    character_demands = script_check_command.find_script_demands("# Script: Mara, part 1 of 2 (style `star-trek`), draft 1\n")
    harness.check("a character's style asks for its introduction and a full Short", character_demands == (160.0, True, False), str(character_demands))
    quotation_demands = script_check_command.find_script_demands("# Script, draft 6: Mark Twain, style `quotation`\n")
    harness.check("a quotation asks for its person's introduction, whatever stands before the style's name", quotation_demands[2] is True,
                  str(quotation_demands))
    for title in ("# Script: Ann Example (style `who-is-actor`), draft 6\n", "# Script draft 1\n", "# Script: Ann (style `no-such-style`)\n"):
        demands = script_check_command.find_script_demands(title)
        harness.check(f"{title.strip()!r} asks for none of them", demands == (0.0, False, False), str(demands))


def test_the_command_says_so_in_its_exit_code():
    with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed:
        script_file = Path(folder) / "script.md"
        exit_code_list = [script_check_command.cmd_check_script(argparse.Namespace(script_file=script_file, narration_seconds=170))]
        for text in (SCRIPT, SCRIPT.replace("THREAD:", ""), "# no script"):
            script_file.write_text(text, encoding="utf-8")
            exit_code_list.append(script_check_command.cmd_check_script(argparse.Namespace(script_file=script_file, narration_seconds=170)))
    harness.check("missing file 2, whole script 0, faults 1, no spoken line 1", exit_code_list == [2, 0, 1, 1], str(exit_code_list))
    harness.check("a file with no spoken line is told the shape", "no spoken line was found" in printed.getvalue(), printed.getvalue())
