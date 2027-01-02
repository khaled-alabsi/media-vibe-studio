"""A line too long for one subtitle is shown in parts a viewer has time to read: no part holds a lone leftover word."""

from support import harness

from services import subtitle_image_service
from utils import srt_utils

AUDITION_LINE = "Another actor was trying out for Romeo and Juliet when Keanu interrupted the audition."


def _split_line(text: str) -> list[str]:
    cues = srt_utils.build_cues(animations=[{"text": text, "start": 0.0, "end": 6.0}], offset=0.0)

    return [cue["text"] for cue in cues]


def test_a_long_line_leaves_no_word_alone_on_the_screen_defect():
    # Defect: a line two characters over the limit filled the first subtitle and showed "audition." alone for half a second.
    # Fix: a line over the limit is cut into parts of about the same length, and no part ends on a small joining word.
    pieces = _split_line(text=AUDITION_LINE)

    harness.check("the line is shown in two parts of about the same length",
                  len(pieces) == 2 and abs(len(pieces[0]) - len(pieces[1])) <= 12, str(pieces))
    harness.check("the cut does not leave \"Romeo and\" at the end of the first part",
                  pieces[0] == "Another actor was trying out for Romeo", str(pieces))


def test_a_short_end_after_a_comma_is_not_shown_alone_defect():
    # Defect: a last word after a comma ("..., too.") stood alone, since a comma was always taken as a good place to cut.
    # Fix: a part shorter than a few words is joined with the part beside it, and the two are cut in the middle.
    pieces = _split_line(text="The teacher asked the whole class to read the scene again from the very first page, too.")
    opening_pieces = _split_line(text="Then, the teacher asked the whole class to read the scene again from the very first page.")

    harness.check("the last part holds more than the word after the comma",
                  len(pieces) == 2 and min(len(piece) for piece in pieces) >= 30, str(pieces))
    harness.check("the first part holds more than the word before the comma",
                  len(opening_pieces) == 2 and min(len(piece) for piece in opening_pieces) >= 30, str(opening_pieces))


def test_a_cut_near_a_sentence_end_goes_to_the_sentence_end_defect():
    # Defect: a subtitle read "Christopher Lee hatte die Stimme eines Sängers. Doch", with the next sentence's first word on it.
    # Fix: a line that must be cut in the middle is cut where a sentence ends, when both parts are long enough to read.
    pieces = _split_line(text="Christopher Lee hatte die Stimme eines Sängers. Doch zum Star machten ihn Monster, die kaum sprechen.")
    dated_pieces = _split_line(text="Am kalten Abend des 12. Dezember stand er zum ersten Mal in seinem Leben auf einer Bühne, ohne Text.")

    harness.check("the first part ends with its sentence",
                  pieces == ["Christopher Lee hatte die Stimme eines Sängers.",
                             "Doch zum Star machten ihn Monster, die kaum sprechen."], str(pieces))
    harness.check("the stop of a German date is not taken for a sentence's end",
                  len(dated_pieces) == 2 and not dated_pieces[0].endswith("12."), str(dated_pieces))


def test_a_quotation_starts_on_its_own_subtitle_defect():
    # Defect: a subtitle read "Einem Reporter erzählte sie von ihrer Mutter: „Ich", with the quotation's first word on it.
    # Fix: a line that must be cut in the middle is cut where its quotation starts, when both parts are long enough to read.
    german_pieces = _split_line(text="Einem Reporter erzählte sie von ihrer Mutter: „Ich hatte Achtung vor dem Beispiel, das sie uns gab.“")
    english_pieces = _split_line(text="Many years later she told a reporter, “I had respect for the example that she gave to all of us.”")
    late_pieces = _split_line(text="The teacher asked the whole class to read the scene again from the very first page: “Again.”")

    harness.check("the German quotation starts the second part",
                  german_pieces == ["Einem Reporter erzählte sie von ihrer Mutter:",
                                    "„Ich hatte Achtung vor dem Beispiel, das sie uns gab.“"], str(german_pieces))
    harness.check("the English quotation starts the second part",
                  english_pieces == ["Many years later she told a reporter,",
                                     "“I had respect for the example that she gave to all of us.”"], str(english_pieces))
    harness.check("a quotation of one word is not shown alone",
                  len(late_pieces) == 2 and min(len(piece) for piece in late_pieces) >= 30, str(late_pieces))


def test_a_subtitle_of_a_wide_video_stays_on_one_line_defect():
    # Defect: a wide video's line of 81 to 84 letters put its last word on a second line, and the taller band covered the photo's caption.
    # Fix: a subtitle holds no more letters than one line of a wide video, and a longer one is cut into two.
    pieces = _split_line(text="Yedi martta bir çıkarma gemisi onları iki yüz kilometre doğuya, Rongerik'e götürdü.")

    harness.check("the line is shown in two parts, each on one line of a wide video",
                  len(pieces) == 2 and all(len(piece) <= subtitle_image_service.WIDE_LINE_CHARS for piece in pieces), str(pieces))


def test_a_short_sentence_of_its_own_stays_alone():
    pieces = _split_line(text="He read the scene again from the first page to the last as the class waited. He left.")

    harness.check("a short whole sentence keeps its own subtitle", pieces[-1] == "He left.", str(pieces))


def test_every_part_fits_two_lines_and_no_word_is_lost():
    long_line = " ".join([AUDITION_LINE.rstrip(".")] * 4) + "."
    pieces = _split_line(text=long_line)

    harness.check("every part fits the limit", all(len(piece) <= srt_utils.CUE_CHARS for piece in pieces), str(pieces))
    harness.check("the parts together are the whole line", " ".join(pieces) == long_line, str(pieces))


def _cue_times(animations: list[dict]) -> list[tuple[float, float]]:
    cues = srt_utils.build_cues(animations=animations, offset=0.0)

    return [(cue["start"], cue["end"]) for cue in cues]


def test_two_cues_leave_the_screen_between_them_defect():
    # Defect: the caption of a Short stood on the screen without one break - each cue started at the second the last one
    # ended, so the viewer read a wall of text (the owner, 2027-01-02: "Crawded [crowded] information start short before
    # this scenes, and keep happening"). Fix: every cue leaves the screen for CUE_PAUSE_S before the next one comes, and
    # the video's last cue keeps its end.
    spans = _cue_times(animations=[{"text": AUDITION_LINE, "start": 0.0, "end": 6.0}])
    breaks = [round(spans[index + 1][0] - spans[index][1], 3) for index in range(len(spans) - 1)]
    harness.check("the cues of one line leave a pause between them",
                  all(value >= srt_utils.CUE_PAUSE_S for value in breaks), str(breaks))
    harness.check("the cue still stands a second on the screen, or as long as it can", 
                  all(end - start >= 1.0 for start, end in spans), str(spans))
    harness.check("the last cue of a line keeps its end, so the closing words stand to the voice's end",
                  spans[-1][1] == 6.0, str(spans))

    across = _cue_times(animations=[{"text": "He closed the book.", "start": 0.0, "end": 2.0},
                                    {"text": "He walked out into the rain.", "start": 2.0, "end": 4.0}])
    harness.check("a cue before another animation is not lengthened over its own end",
                  across[0][1] <= 2.0 and across[1][1] == 4.0, str(across))
    many = _cue_times(animations=[{"text": " ".join([AUDITION_LINE.rstrip(".")] * 4) + ".", "start": 0.0, "end": 12.0}])
    harness.check("the long line is cut into several cues", len(many) >= 4, str(len(many)))
    harness.check("a cue keeps at least the shortest time it can be read",
                  all(end - start >= srt_utils.SHORTEST_SPOKEN_CUE_S for start, end in many), str(many))
    harness.check("every break of the long line leaves the screen empty, or the cue was too short to spare a pause",
                  all(round(many[index + 1][0] - many[index][1], 3) >= min(srt_utils.CUE_PAUSE_S,
                          round((many[index][1] - many[index][0]) - srt_utils.SHORTEST_SPOKEN_CUE_S, 3))
                      for index in range(len(many) - 1)), str(many))
    tight = _cue_times(animations=[{"text": "One. Two.", "start": 0.0, "end": 1.2}])
    harness.check("a cue too short to spare a pause keeps its whole time on the screen",
                  all(end - start >= 0.5 for start, end in tight), str(tight))
