"""A video about a discovery says when its events happened, and opens on the strange thing itself, never on the people who tested it."""

from support import harness

from services import finding_words_service
from services import studio_project_service

THING_OPENING = "This cave is full of ancient skeletons, and every one tested seems to be female."
DATED_LINE = "In June twenty twenty-six, scientists published a test of teeth from this cave."


def _find_faults(*line_list: str) -> list[str]:
    return finding_words_service.list_faults(line_list=list(line_list))


def test_a_discovery_with_no_date_of_its_events_is_refused_defect():
    # Defect: a finished video told a find, a search and a test, and never said when one of them happened; the owner: "no dates for
    # important events". Fix: words that hold no year, or that say "years later" in place of a date, are refused before the voice.
    for name, line, is_refused in (("no year at all", "Scientists published a test of teeth from this cave.", True),
                                   ("a year in two halves", DATED_LINE, False),
                                   ("a year of the last century", "An earlier one was from nineteen hundred and two.", False),
                                   ("a year of two thousand", "It was found in two thousand seven.", False),
                                   ("a year in digits", "It was found in 2013.", False),
                                   ("an age is no date", "They lived about two hundred and twenty million years ago.", True),
                                   ("a count is no date", "Twenty humans lay there, and twenty more in the next cave.", True)):
        fault_list = _find_faults(THING_OPENING, line)
        harness.check(f"{name} {'is refused' if is_refused else 'passes'}", (fault_list != []) == is_refused, str(fault_list))
    vague_list = _find_faults(THING_OPENING, DATED_LINE, "Years later, a second team came.")
    harness.check("years later is refused also beside a real date", len(vague_list) == 1 and "Years later" in vague_list[0], str(vague_list))


def test_an_opening_about_the_people_who_tested_is_refused_defect():
    # Defect: a video about a cave of skeletons that all seem female opened on "Scientists tested twenty ancient humans"; the owner:
    # "bad intro". Fix: a first sentence that begins with the scientists, their study or their test is refused.
    for opening, is_refused in (("Scientists tested twenty ancient humans from one cave, and could not find a male.", True),
                                ("A new study shows that the cave held only females.", True),
                                ("Researchers in Denmark found a strange tooth.", True),
                                (THING_OPENING, False),
                                ("A new animal from Brazil looks like a worm, but frogs are its cousins.", False),
                                ("For eighty years, many experts believed a guess about dots on paper.", False)):
        fault_list = _find_faults(opening, DATED_LINE)
        harness.check(f"{opening!r} {'is refused' if is_refused else 'passes'}", (fault_list != []) == is_refused, str(fault_list))


def test_a_spoken_year_that_no_picture_shows_is_refused_defect():
    # Defect: two videos were ready whose voice said five dates that stood on no picture, though the playbook asks for each of them: nobody
    # laid the spoken dates beside the written ones. Fix: a scene whose voice says a year that none of its texts holds is refused.
    for name, words, written, is_refused in (
            ("a year shown nowhere", "In May twenty twenty-six, an AI did.", "OpenAI", True),
            ("the year before it", "In May twenty twenty-six, an AI did.", "May 2025", True),
            ("the year itself", "In May twenty twenty-six, an AI did.", "May 2026", False),
            ("a year of the last century", "In nineteen ninety-six, he died.", "He died in 1996: his grave", False),
            ("a decade shown nowhere", "In the nineteen seventies, a researcher listened.", "San people", True),
            ("a decade", "In the nineteen seventies, a researcher listened.", "1970s", False),
            ("a year after nineteen hundred", "An earlier one was from nineteen hundred and two.", "1902", False),
            ("a year with an oh", "It opened in nineteen oh five.", "1905", False),
            ("a year of two thousand", "It was found in two thousand seven.", "Found 2007", False),
            ("a teen year", "It was found in twenty fifteen.", "2015", False),
            ("a count is no year", "About nineteen in a hundred were alive, and twenty more.", "19", False)):
        scene = {"id": "s01", "data": {"texts": [{"id": "when", "text": written}]}, "animations": [{"words": words, "events": []}]}
        fault_list = finding_words_service.list_unwritten_years([scene])
        harness.check(f"{name} {'is refused' if is_refused else 'passes'}", (fault_list != []) == is_refused, str(fault_list))


def test_a_year_is_read_where_a_viewer_reads_it():
    animation = {"words": "In October twenty thirteen, he wrote an advert."}
    picture_scene = {"id": "s04", "data": {"photos": [{"src": "resource:2013-advert-tall.jpg"}]}, "animations": [animation]}
    quote_scene = {"id": "s04", "data": {}, "animations": [{**animation, "events": [{"action": "quote", "text": "October 2013"}]}]}
    harness.check("the year in a picture's file name is not on the screen", len(finding_words_service.list_unwritten_years([picture_scene])) == 1)
    harness.check("the year of a text an action writes is", finding_words_service.list_unwritten_years([quote_scene]) == [])


def test_the_build_asks_for_written_years_of_the_discovery_playbook_alone():
    scene_list = [{"id": "s01", "data": {}, "animations": [{"words": "In May twenty twenty-six, an AI did."}]}]
    project = {"playbook": "discovery", "videoStyle": "discovery-hard", "language": "en", "scenes": scene_list}
    harness.check("a discovery is refused", len(studio_project_service.list_unwritten_year_refusals(project)) == 1)
    for name, changed in (("another playbook", {"playbook": "who-is", "videoStyle": "who-is-actor"}), ("another language", {"language": "ar"})):
        harness.check(f"{name} is free", studio_project_service.list_unwritten_year_refusals({**project, **changed}) == [])


def test_the_build_asks_it_of_the_discovery_playbook_in_english_alone():
    scene_list = [{"id": "s01", "animations": [{"words": "Scientists tested teeth."}, {"words": ""}]}]
    project = {"playbook": "discovery", "videoStyle": "discovery-interesting", "language": "en", "scenes": scene_list}
    refusal_list = studio_project_service.list_finding_words_refusals(project)
    harness.check("a discovery is refused for its opening and for its missing dates", len(refusal_list) == 2, str(refusal_list))
    weighed_list = studio_project_service.list_finding_words_refusals({**project, "findingToldWhy": "The failed test is the strangest part."})
    harness.check("a written reason lets the words stand, since the maker weighed them", weighed_list == [], str(weighed_list))
    empty_list = studio_project_service.list_finding_words_refusals({**project, "findingToldWhy": "  "})
    harness.check("an empty reason is none", len(empty_list) == 2, str(empty_list))
    harness.check("each refusal says how to keep the words", all("findingToldWhy" in refusal for refusal in refusal_list), str(refusal_list))
    for name, changed in (("another playbook", {"playbook": "who-is", "videoStyle": "who-is-actor"}), ("another language", {"language": "ar"}), ("no playbook", {"playbook": ""})):
        harness.check(f"{name} is free", studio_project_service.list_finding_words_refusals({**project, **changed}) == [])
