"""What a program can count in a finished script, before anybody reads it: its thread, peak, choice, turns and open ends, each
line's source and link, the spoken reason of each cause, a scene that opens with a jump, a contrast no word says, sentences too long
for one breath, two in a row that open on a time, three in a row that only go on, too many events, and the length of the whole
narration."""

from __future__ import annotations

import re

from services import script_validation_service

SCENE_HEADING = re.compile(r"^## (Scene \d+.*)$")
THREAD_LINE = re.compile(r"^THREAD:\s*(\S.*)$")
TURN_LINE = re.compile(r"^TURN:\s*(\S.*)$")
OPEN_LINE = re.compile(r"^LEFT OPEN:\s*\S")
PEAK_LINE = re.compile(r"^PEAK:\s*(\S+)")
NEXT_PART_LINE = re.compile(r"^NEXT PART:\s*(\d+)")           # the story goes on: the last scene's last line says so, after its question
CHOICE_LINE = re.compile(r'^CHOICE:\s*(?:["“](?P<words>.+)["”]|(?P<none>none in the note))\s*$')
# `7. She trained at night. (E4, BBC) · cause: "only men flew there" · because: she lost her chance, since "only men flew there"`, with a note such as
# `(after a pause)` allowed before the words
SPOKEN_LINE = re.compile(r"""^\d+\.\s+(?:\([^)]*\)\s+)?(?P<words>.+?)(?:\s+\((?P<source>[^·]*)\))?"""
                         r"""(?:\s+·\s+(?P<kind>\w+):\s*"(?P<picked>.*?)"(?:\s+·\s+because:\s*(?P<reason>.*))?)?$""")
REASON_LINE = re.compile(r'^\w[^"]*"[^"]+"')                 # who wanted, feared, got or lost, then the spoken words that say it
QUOTED_WORDS = re.compile(r'"([^"]+)"')
SENTENCE_BREAK = re.compile(r"(?<=[.?!])\s+")
SPOKEN_WORD = re.compile(r"\S*\w\S*")                        # the "..." that marks a cut in a quotation is no word
RECORDED_SECONDS = re.compile(r"\brecording (?P<start>\d+(?:\.\d+)?) to (?P<end>\d+(?:\.\d+)?)")   # `(film 2015, recording 39.6 to 46.4)`
QUOTE_MARKS =("\"", "“")
TIME_WORD = (r"(?:eighteen|nineteen|twenty|two thousand|january|february|march|april|may|june|july|august|september|october|november|"
             r"december|spring|summer|autumn|winter|christmas|years?|months?|weeks?|days?|morning|evening|night)")
TIME_OPENING = re.compile(rf"^(?:(?:but|and|so|still),? )?(?:(?:in|by|on|since|until|before|after|back in|that|the next|early) "
                          rf"(?:[\w'-]+ ){{0,3}}?{TIME_WORD}\b|(?:[\w'-]+ ){{1,3}}{TIME_WORD} (?:later|earlier|before|after)\b|then\b|later\b)",
                          re.I)
TITLE_LINE = re.compile(r"^# Script: (?P<person>[^(,]+)")      # `# Script: James Garner (style `who-is-actor`), draft 6`
MARRIAGE_WORD = re.compile(r"\b(?:married|marries|marry|remarried|husbands?|wife|wives|bride|groom|weddings?)\b", re.I)
CAPITAL_WORD = re.compile(r"\b[A-Z][a-z]+")
SENTENCE_OPENERS = frozenset("A After An And As At Before Both But By For From He Her His In It Later Next No Of On Once One So Still That The Their "
                             "Then They This To Two Until When While With".split())   # capital letters that are no name
NAME_BEFORE_TOO = re.compile(r"\b([A-Z][a-z]+) too\b")       # "Keanu too ethnic" was heard as "Keanu II ethnic", three times of three
MAX_SENTENCE_WORDS = 15                                      # about 6 s of speech, the longest one picture is held
WORDS_PER_SECOND = 2.2                                       # the whole narration, its pauses included
SHORT_NARRATION_S = 170.0
SPOKEN_WORDS_PER_SECOND = 2.73                               # speech alone, the median of 25 finished Shorts (2.53 to 2.91)
PAUSE_S = 0.9                                                # what the build leaves after each line, and once more after each scene
SILENT_S = 5.5                                               # the silent opening of 4 s and the pause before the closing question
SHORT_LENGTH_S = 176.0                                       # the build refuses 180 s, and a voice's pace can differ by some seconds
MIN_PEAK_LINES = 4                                           # the concept's "Story technique": the best event, step by step
MAX_GOES_ON_IN_A_ROW = 2                                     # the concept's "Script validation": `goes_on` is the weakest link
MAX_SHORT_EVENTS = 12                                        # two lines an event in a Short of 25 lines; the finished ones told up to 19
EVENT_ID = re.compile(r"\bE\d+\b")
CONTRAST_WORD = re.compile(r"\b(?:but|still|yet|though|although|however|instead|only|even|never|not|no|nobody|nothing|neither|without)\b|n't\b",
                           re.I)


def _read_script(script_text: str) -> dict:
    """Give me the script as a project holds it (`thread`, the next part's number, and `scenes` with their `turn` and spoken
    `animations`), each scene with `is_left_open`, each animation with the `source` its line names."""

    script = {"person": "", "thread": "", "peak": "", "choice": None, script_validation_service.NEXT_PART_KEY: 0, "scenes": []}
    for line in script_text.splitlines():
        if title := TITLE_LINE.match(line):
            script["person"] = title.group("person").strip()
        elif heading := SCENE_HEADING.match(line):
            script["scenes"].append({"id": heading.group(1), "turn": "", "is_left_open": False, "animations": []})
        elif thread := THREAD_LINE.match(line):
            script["thread"] = thread.group(1)
        elif peak := PEAK_LINE.match(line):
            script["peak"] = peak.group(1)
        elif next_part := NEXT_PART_LINE.match(line):
            script[script_validation_service.NEXT_PART_KEY] = int(next_part.group(1))
        elif choice := CHOICE_LINE.match(line):
            script["choice"] = choice.group("words") or ""                              # empty: the note holds no choice
        elif not script["scenes"]:
            continue
        elif turn := TURN_LINE.match(line):
            script["scenes"][-1]["turn"] = turn.group(1)
        elif OPEN_LINE.match(line):
            script["scenes"][-1]["is_left_open"] = True
        elif spoken := SPOKEN_LINE.match(line):
            link = {"kind": spoken.group("kind"), "picksUp": spoken.group("picked")} if spoken.group("kind") else {}
            script["scenes"][-1]["animations"].append({"words": spoken.group("words"), "source": spoken.group("source") or "",
                                                       "link": link, "reason": spoken.group("reason") or ""})

    return script


def _find_line_faults(words: str,
                      source: str,
                      label: str) -> list[str]:
    """Give me what is wrong with one spoken line by itself."""

    fault_list = [] if source.strip() else [f"{label} names no event of the research note after its words: {words!r}"]
    if words.startswith(QUOTE_MARKS):                         # a person's own words are never shortened or worded anew
        return fault_list
    for sentence in SENTENCE_BREAK.split(words):
        word_count = len(sentence.split())
        if word_count > MAX_SENTENCE_WORDS:
            fault_list.append(f"{label} has a sentence of {word_count} words, more than {MAX_SENTENCE_WORDS}: split it: {sentence!r}")
    if name := NAME_BEFORE_TOO.search(words):
        fault_list.append(f"{label} is heard as \"{name.group(1)} the second\": put another word between {name.group(1)!r} and 'too': "
                          f"{words!r}")

    return fault_list


def _find_unnamed_marriages(words: str,
                            person: str,
                            label: str) -> list[str]:
    """Give me each sentence that speaks of a marriage, a husband or a wife and names nobody but the video's own person."""

    no_name_set = SENTENCE_OPENERS | set(CAPITAL_WORD.findall(person))
    unnamed_list = [sentence for sentence in SENTENCE_BREAK.split(QUOTED_WORDS.sub("", words))
                    if MARRIAGE_WORD.search(sentence) and not set(CAPITAL_WORD.findall(sentence)) - no_name_set]

    return [f"{label} speaks of a marriage and does not say with whom: put the husband's or wife's name into this very sentence: "
            f"{sentence!r}" for sentence in unnamed_list]


def _find_reason_faults(animation: dict,
                        words_before: str,
                        label: str) -> list[str]:
    """Give me what is missing between a line and the line that is said to cause it."""

    if animation["link"].get("kind") != "cause":
        return []
    if not REASON_LINE.match(animation["reason"]):
        return [f"{label} has no `because:` after its `cause` link: write who wanted, feared, got or lost what, and quote the spoken words "
                "that say it (`because: she feared \"...\"`); when no spoken words say it, the step is missing from the script: "
                f"{animation['words']!r}"]
    heard_words = f"{words_before} {animation['words']}".casefold()
    unsaid_list = [quoted for quoted in QUOTED_WORDS.findall(animation["reason"]) if quoted.casefold() not in heard_words]

    return [f"{label} gives as its reason {quoted!r}, which neither this line nor the one before it says: say it, from the note"
            for quoted in unsaid_list]


def _find_link_faults(animation: dict,
                      is_scene_start: bool,
                      label: str) -> list[str]:
    """Give me what a listener does not hear of a line's link: a new scene that only goes on, a contrast no word says."""

    kind = animation["link"].get("kind")
    if kind == "goes_on" and is_scene_start:
        return [f"{label} opens a new scene with a `goes_on` link, which is a jump: answer what the scene before left open, or say the "
                f"cause or the contrast, from the note: {animation['words']!r}"]
    if kind == "contrast" and not CONTRAST_WORD.search(animation["words"]):
        return [f"{label} is called a `contrast` and has no word that says one (\"but\", \"still\", \"only\", \"never\"): say it, or "
                f"write the link the two lines really have: {animation['words']!r}"]

    return []


def _find_story_faults(peak_event: str,
                       choice_words: str | None,
                       scene_list: list[dict]) -> list[str]:
    """Give me what is wrong with the script's `PEAK:` and `CHOICE:` lines."""

    animation_list = [animation for scene in scene_list for animation in scene["animations"]]
    fault_list = []
    if not peak_event:
        fault_list.append("there is no `PEAK: <event id>` line under `THREAD:`: name the event told step by step")
    else:
        peak_pattern = re.compile(rf"\b{re.escape(peak_event)}\b")
        peak_line_count = sum(bool(peak_pattern.search(animation["source"])) for animation in animation_list)
        if peak_line_count < MIN_PEAK_LINES:
            fault_list.append(f"the peak {peak_event} is told in {peak_line_count} lines, fewer than {MIN_PEAK_LINES}: tell it step "
                              "by step, and pay with the events that score lowest")
    if choice_words is None:
        fault_list.append("there is no `CHOICE:` line under `THREAD:`: write `CHOICE: \"<what could be lost, as spoken>\"` or "
                          "`CHOICE: none in the note`")
    elif not any(choice_words.casefold() in animation["words"].casefold() for animation in animation_list):
        fault_list.append(f"`CHOICE:` quotes {choice_words!r}, which no spoken line says: say what could be lost before the outcome")

    return fault_list


def _find_scene_faults(scene_list: list[dict],
                       person: str) -> list[str]:
    """Give me what is wrong with the lines of each scene, and each scene that leaves nothing open for the next."""

    fault_list: list[str] = []
    words_before = ""
    goes_on_count = 0
    for scene in scene_list:
        for number, animation in enumerate(scene["animations"], start=1):
            label = f"{scene['id']}, line {number}"
            words = animation["words"]
            fault_list += _find_line_faults(words=words, source=animation["source"], label=label)
            fault_list += _find_unnamed_marriages(words=words, person=person, label=label)
            fault_list += _find_reason_faults(animation=animation, words_before=words_before, label=label)
            fault_list += _find_link_faults(animation=animation, is_scene_start=number == 1, label=label)
            if TIME_OPENING.match(words) and TIME_OPENING.match(words_before):
                fault_list.append(f"{label} opens on a time, as the line before it does: turn one of them round: {words!r}")
            goes_on_count = goes_on_count + 1 if animation["link"].get("kind") == "goes_on" else 0
            if goes_on_count == MAX_GOES_ON_IN_A_ROW + 1:
                fault_list.append(f"{label} is the third `goes_on` link in a row: give one of the three a cause, a question or a "
                                  f"contrast from the note, or take it out: {words!r}")
            words_before = words
        if not scene["is_left_open"] and scene is not scene_list[-1]:
            fault_list.append(f"{scene['id']} has no `LEFT OPEN:` line: write what the viewer wonders when it ends")

    return fault_list


def list_spoken_lines(script_text: str) -> list[str]:
    """Give me the script's spoken lines in their order, without their sources and links."""

    return [animation["words"] for scene in _read_script(script_text)["scenes"] for animation in scene["animations"]]


def find_script_faults(script_text: str,
                       narration_seconds: float = SHORT_NARRATION_S) -> list[str]:
    """Give me every fault a program can see in the script, one sentence each; `narration_seconds` is the longest the whole
    narration may last."""

    script = _read_script(script_text)
    scene_list = [scene for scene in script["scenes"] if scene["animations"]]
    if not scene_list:
        return ["no spoken line was found: each scene opens with a heading like `## Scene 1: the words`, and each spoken line is "
                "numbered and names its event and its link: `7. She trained at night. (E4) · cause: \"only men flew there\"`"]
    word_count = 0
    narrator_seconds = narration_seconds
    for animation in [animation for scene in scene_list for animation in scene["animations"]]:
        if recorded := RECORDED_SECONDS.search(animation["source"]):                    # the person's own voice, not the narrator's
            narrator_seconds -= float(recorded.group("end")) - float(recorded.group("start"))
        else:
            word_count += len(SPOKEN_WORD.findall(animation["words"]))
    word_limit = int(narrator_seconds * WORDS_PER_SECOND)
    line_count = sum(len(scene["animations"]) for scene in scene_list)
    recorded_seconds = narration_seconds - narrator_seconds
    pause_seconds = PAUSE_S * (line_count + len(scene_list)) + SILENT_S
    length_seconds = word_count / SPOKEN_WORDS_PER_SECOND + recorded_seconds + pause_seconds
    fault_list = []
    if word_count > word_limit:
        fault_list.append(f"the script has {word_count} spoken words, more than the {word_limit} that fit {narrator_seconds:.0f} s: "
                          "take out the event with the lowest score")
    elif narration_seconds == SHORT_NARRATION_S and length_seconds > SHORT_LENGTH_S:
        fault_list.append(f"the script lasts about {length_seconds:.0f} s with the pauses of its {line_count} lines, more than "
                          f"{SHORT_LENGTH_S:.0f} s: join two short lines into one, or take out the event with the lowest score")
    event_id_set = {event_id for scene in scene_list for animation in scene["animations"] for event_id in EVENT_ID.findall(animation["source"])}
    if narration_seconds == SHORT_NARRATION_S and len(event_id_set) > MAX_SHORT_EVENTS:
        fault_list.append(f"the script tells {len(event_id_set)} events in {line_count} lines, more than the {MAX_SHORT_EVENTS} a Short has "
                          "room for: take out those with the lowest score, and give their words to the sentences that lead from one "
                          "event to the next")
    next_part = script[script_validation_service.NEXT_PART_KEY]
    fault_list += script_validation_service.list_refusals({"thread": script["thread"], "scenes": scene_list,
                                                           script_validation_service.NEXT_PART_KEY: next_part})
    fault_list += _find_story_faults(peak_event=script["peak"], choice_words=script["choice"], scene_list=scene_list)

    return fault_list + _find_scene_faults(scene_list=scene_list, person=script["person"])
