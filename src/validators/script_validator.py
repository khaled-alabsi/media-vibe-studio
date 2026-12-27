"""Validate the scriptwriter's narration in `02_script.json` against the outline. A pure function over bytes on disk."""

from __future__ import annotations

import json
import re
from pathlib import Path

import config
from models import output_contract
from models import output_kind
from models import video_format
from models.narration_pace import NarrationPaceSettings
from models.validation_report import ValidationReport
from services import call_log_service
from services import narration_service
from services import presenter_service
from services import video_format_service
from utils import json_store_utils
from utils import spoken_term_utils
from validators import chain_response_validator
from validators import outline_validator

MAX_ANIMATIONS = 6                                                 # animations per scene; each animation needs a picture of its own
MAX_ANIMATIONS_BY_KIND = {output_kind.IMAGE: 3}                    # an image is built up in at most 3 steps
MAX_ANIMATION_WORDS = 40                                           # told to the scriptwriter as a guide, never checked
MAX_CUE_WORDS = 15                                            # told to the scriptwriter as a guide, never checked
NARRATOR = "narrator"                                         # the speaker of an animation no character says
MIN_INTRO_ANIMATIONS = 4                                           # a question, the situation, the field named, the promise
# with a hard limit (`--duration`) only: a scene's estimated length within 60% of its target, since the planner's split
# of the video's time is a guess; the whole narration's length below is the real limit
SCENE_TOLERANCE = 0.60
# with a hard limit only: the whole video (narration, agenda returns, opening silence) within 10% of the asked length
TOTAL_TOLERANCE = 0.10
CHARS_PER_WORD = 5.4                                          # measured 5.04 and 5.73 on two English scripts, spaces included


def find_max_animations(kind: str) -> int:
    """Give me how many animations one scene of this output kind may have."""

    return MAX_ANIMATIONS_BY_KIND.get(kind, MAX_ANIMATIONS)


def calculate_word_budget(target_seconds: float,
                          pace: NarrationPaceSettings) -> int:
    """Give me how many words fill a scene of `target_seconds`, leaving room for its closing pause."""

    return round(calculate_char_budget(target_seconds, pace) / CHARS_PER_WORD)


def calculate_char_budget(target_seconds: float,
                          pace: NarrationPaceSettings) -> int:
    """Give me how many characters fill a scene of `target_seconds`: what the length check measures, since long words
    take longer to say than a word count shows."""

    return round(max(1.0, target_seconds - pace.tail_s) * pace.chars_per_second)
MARKUP = re.compile(r"[*_#`\[\]<>|]|https?://")              # markdown marks and links, which a voice reads aloud
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")    # pictographs a voice reads out as words
# a number written in digits ("1,383,319" is 9 characters and takes seconds to say); a name with a digit inside it
# ("D2V", "MP4", "3D", "5G") is a word the voice spells out, and is not one
DIGIT = re.compile(r"(?<![A-Za-z\d])\d[\d,.]*(?![A-Za-z\d])")
# the commonest short words of each language; the narration reads as the language whose words it holds most
LANGUAGE_WORDS = {
    "en": frozenset({"the", "and", "is", "of", "to", "a", "in", "it", "that", "with", "on", "are"}),
    "de": frozenset({"der", "die", "das", "und", "ist", "nicht", "ein", "eine", "mit", "auf", "zu", "wird"}),
    "tr": frozenset({"ve", "bir", "bu", "da", "de", "ile", "için", "çok", "olan", "gibi", "en", "daha"}),
    "ar": frozenset({"في", "من", "على", "إلى", "هذا", "هذه", "التي", "الذي", "أن", "كان", "عن", "مع"}),
}


def _detect_language(text: str) -> str:
    words = re.findall(r"[a-zäöüßçğış]+", text.lower())
    counts = {language: sum(word in common for word in words) for language, common in LANGUAGE_WORDS.items()}

    # English wins a tie, as it did when only English and German were told apart
    return max(counts, key=lambda language: (counts[language], language == "en"))


def _check_terms(report: ValidationReport,
                 slug: str,
                 animations: list[dict]) -> None:
    for index, animation in enumerate(animations, start=1):
        term = str(animation.get("term") or "").strip()
        if term and spoken_term_utils.split_at_term(text=str(animation.get("text", "")), term=term) is None:
            report.add("SCRIPT_TERM", f"`{slug}` animation {index} marks the term {term!r}, which its text never says",
                       fix="copy the term into `term` exactly as the animation's `text` writes it, or leave `term` empty")


def _estimate_scene_seconds(animations: list[dict],
                            pace: NarrationPaceSettings) -> float:
    """Give me how long a scene lasts: its characters at the voice's pace, plus its pauses."""

    characters = sum(len(str(animation.get("text", ""))) for animation in animations)
    speech = characters / pace.chars_per_second               # seconds spoken = characters / voice pace
    pauses = max(0, len(animations) - 1) * pace.animation_gap_s + pace.tail_s
    holds = sum(min(3.0, max(0.0, float(animation.get("hold") or 0.0))) for animation in animations)   # the quiet after worked steps

    return speech + pauses + holds


def _check_lengths(report: ValidationReport,
                   script: dict,
                   outline: dict,
                   run_input: dict) -> None:
    """Judge each scene's length against its target and the whole video's against the asked length. It runs only for a
    hard limit (`--duration`): an about length (`--about-duration`) is a wish the scriptwriter is told, never checked."""

    kind = run_input["outputKind"]
    # an animation's or an image's animations are timed by its length, not by reading, so their text has no length to keep
    if kind in output_kind.UNTIMED_SCRIPT_KINDS:
        return
    pace = narration_service.build_pace(run_input["language"])
    items = outline["items"]
    spoken = 0.0
    for scene, item in zip(script["scenes"], items):
        animations = scene.get("animations") or []
        estimated = _estimate_scene_seconds(animations=animations, pace=pace)
        spoken += estimated
        target = float(item.get("targetSeconds") or 0)
        if target and abs(estimated - target) > SCENE_TOLERANCE * target:
            words = sum(len(str(animation.get("text", "")).split()) for animation in animations)
            report.add("SCRIPT_SCENE_LENGTH", f"`{item['slug']}` has {words} words, about {estimated:.0f} s spoken; "
                                              f"its target is {target:.0f} s",
                       fix=f"write about {calculate_word_budget(target, pace)} words "
                           f"({calculate_char_budget(target, pace)} characters) for this scene", is_soft=True)
    outside = outline_validator.calculate_seconds_outside_scenes(outline=outline, kind=kind)
    estimated = spoken + outside                              # the video plays the narration, the returns, the lead-in
    asked = float(run_input["durationSeconds"])
    if abs(estimated - asked) > TOTAL_TOLERANCE * asked:
        planned = sum(float(item["targetSeconds"]) for item in items)
        share = max(0.0, asked - outside) / planned if planned else 1.0   # each scene's part of the time left to speak
        scene_budgets = [calculate_word_budget(float(item["targetSeconds"]) * share, pace) for item in items]
        report.add("SCRIPT_TOTAL_LENGTH", f"the narration would last about {spoken:.0f} s, and with the agenda's "
                                          f"returns and the opening silence ({outside:.1f} s) the video about "
                                          f"{estimated:.0f} s; it should last {asked:.0f} s",
                   fix=f"write about {sum(scene_budgets)} words in total, so the scenes speak about "
                       f"{asked - outside:.0f} s, keeping each scene near its share", is_soft=True)


def is_shorts_length_judged(run_input: dict) -> bool:
    """Tell me whether this run's narration must stay under the Shorts limit: a spoken video in the tall format."""

    is_tall = video_format_service.read_format(run_input) == video_format.SHORTS

    return is_tall and run_input["outputKind"] in output_kind.VOICED_KINDS


def _check_shorts_length(report: ValidationReport,
                         script: dict,
                         run_input: dict) -> None:
    """Send the script back when its narration, at the voice's estimated pace, would reach the Shorts limit
    (`video.shortsMaxSeconds`): a longer video is not a Short. The video's first word comes after the opening silence; a tall
    video has no agenda returns. The finding names the script's words and the most words that fit."""

    limit_s = config.settings.video.shorts_max_seconds
    narration_limit_s = limit_s - video_format.ENDING_HOLD_S      # the finished video holds its last picture after the narration
    pace = narration_service.build_pace(run_input["language"])
    animation_list = [animation for scene in script["scenes"] for animation in scene.get("animations") or []]
    spoken_s = sum(_estimate_scene_seconds(animations=scene.get("animations") or [], pace=pace) for scene in script["scenes"])
    estimated_s = spoken_s + config.settings.narration.lead_in_s
    if estimated_s < narration_limit_s:
        return
    char_count = sum(len(str(animation.get("text", ""))) for animation in animation_list)
    word_count = sum(len(str(animation.get("text", "")).split()) for animation in animation_list)
    quiet_s = estimated_s - char_count / pace.chars_per_second   # the pauses between animations, the holds, the opening silence
    max_char_count = max(0.0, narration_limit_s - quiet_s) * pace.chars_per_second
    max_word_count = int(word_count * max_char_count / max(1, char_count))
    report.add("SCRIPT_SHORTS_LENGTH", f"the script has {word_count} words, which the narrator speaks in about {estimated_s:.0f} s "
                                       f"with the opening silence; a Short is under {limit_s:.0f} s",
               fix=f"write at most {max_word_count} words in total, and fewer animations when the pauses between them take "
                   f"much of the time, so the narration stays under {narration_limit_s:.1f} s; cut detail, never speed the voice up")


def is_narration_recorded_for_script(script: dict,
                                     output_root: Path) -> bool:
    """Tell me whether the voice was already recorded for exactly this script's words, so its measured length counts."""

    timing_path = output_root / output_contract.TIMING_FILE
    if not timing_path.is_file():
        return False
    timing = json_store_utils.read_json(timing_path)
    script_text_list = [animation.get("text", "") for scene in script["scenes"] for animation in scene.get("animations") or []]
    timing_text_list = [animation.get("text", "") for scene in timing.get("scenes", []) for animation in scene.get("animations") or []]

    return script_text_list == timing_text_list


def _check_scene(report: ValidationReport,
                 scene: dict,
                 item: dict,
                 kind: str,
                 is_studio_project: bool = False) -> None:
    slug = item["slug"]
    animations = scene.get("animations") or []
    # a scene needs an animation, and an image is built up in at most 3 steps; more animations in a video only mean more pictures
    max_animations = MAX_ANIMATIONS_BY_KIND.get(kind, len(animations))
    if not 1 <= len(animations) <= max_animations:
        report.add("SCRIPT_ANIMATIONS", f"`{slug}` has {len(animations)} animations",
                   fix=f"give each scene 1 to {find_max_animations(kind)} animations")
    # an intro of one sentence ran straight into the explaining, and the owner heard a video with no introduction; the
    # animations of a studio project are the owner's, so an introduction he wrote short stays short
    if (item.get("role") == "intro" and not is_studio_project and kind not in output_kind.UNTIMED_SCRIPT_KINDS
            and len(animations) < MIN_INTRO_ANIMATIONS):
        report.add("SCRIPT_INTRO", f"`{slug}`, the introduction, has {len(animations)} animation(s)",
                   fix=f"give the introduction at least {MIN_INTRO_ANIMATIONS} animations: a question to the viewer about "
                       "something from their life, the everyday situation where it happens, the field and the thing by "
                       "their real names, and what this video will follow and show", is_soft=True)
    for index, animation in enumerate(animations, start=1):
        text, cue = str(animation.get("text", "")), str(animation.get("cue", ""))
        if not text.strip():
            report.add("SCRIPT_ANIMATION_LENGTH", f"`{slug}` animation {index} has no words",
                       fix="give every animation the words it says")
        if MARKUP.search(text) or EMOJI.search(text):
            report.add("SCRIPT_MARKUP", f"`{slug}` animation {index} holds markup, a link or an emoji: {text[:60]!r}",
                       fix="write plain spoken sentences; a voice reads every symbol aloud")
        if DIGIT.search(text):
            report.add("SCRIPT_DIGITS", f"`{slug}` animation {index} writes a number in digits: {text[:60]!r}",
                       fix="spell every number, year and percentage out in words of the asked language")
        if not cue.strip():
            report.add("SCRIPT_CUE", f"`{slug}` animation {index} has no cue",
                       fix="name what appears on screen in a few words")
    _check_terms(report=report, slug=slug, animations=animations)


def _check_character_faces(report: ValidationReport,
                           characters: list[dict],
                           presenter: str) -> None:
    """Refuse a character's `face` that names no face of the library, the presenter's own face, a face another
    character already has, or a face of the other sex than the character's `voice`."""

    face_names = presenter_service.list_face_names()
    taken: dict[str, str] = {}
    for character in characters:
        face = str(character.get("face") or "")
        name = character.get("name") or character.get("id")
        if not face:
            continue
        if face not in face_names:
            report.add("SCRIPT_FACE", f"{name!r} has the face {face!r}, which is no face of the list",
                       fix=f"give one of {face_names}, or leave `face` empty")
            continue
        if face == presenter:
            report.add("SCRIPT_FACE", f"{name!r} has the face {face!r}, which is the presenter's own",
                       fix="give the character another face: the presenter's face belongs to the narrator")
        if face in taken:
            report.add("SCRIPT_FACE", f"{name!r} and {taken[face]!r} both have the face {face!r}",
                       fix="give each character a face of its own")
        taken[face] = name
        face_sex = presenter_service.find_face_sex(face)
        if face_sex and face_sex != character.get("voice"):
            report.add("SCRIPT_FACE", f"{name!r} has the {face_sex} face {face!r} and the voice "
                                      f"{character.get('voice')!r}",
                       fix=f"give the character `voice` {face_sex!r} to match its face, or another face")


def validate_script_file(paths,
                         run_input: dict) -> ValidationReport:
    """Judge the script on disk: one entry per outline scene, in order, and every animation speakable. Its length is judged
    only when the run was given a hard limit (`--duration`): an about length is never checked. A spoken Short is also
    judged against the Shorts limit (`video.shortsMaxSeconds`), whatever length was asked."""

    report = ValidationReport(subject=output_contract.SCRIPT_FILE)
    for code in ("C_MISSING", "SCRIPT_SCENES", "SCRIPT_ANIMATIONS", "SCRIPT_ANIMATION_LENGTH", "SCRIPT_MARKUP", "SCRIPT_CUE",
                 "SCRIPT_LANGUAGE", "SCRIPT_SPEAKER", "SCRIPT_FACE", "SCRIPT_TERM", "SCRIPT_INTRO"):
        report.mark_ran(code)
    is_duration_hard = bool(run_input.get("isDurationHard"))
    if is_duration_hard:
        report.mark_ran("SCRIPT_SCENE_LENGTH")
        report.mark_ran("SCRIPT_TOTAL_LENGTH")
    # the platform's own limit, not a wish: a studio project's words are the owner's and cannot be sent back
    is_shorts_judged = is_shorts_length_judged(run_input=run_input) and not run_input.get("isStudioProject")
    if is_shorts_judged:
        report.mark_ran("SCRIPT_SHORTS_LENGTH")
    script_path = Path(paths.output_root) / output_contract.SCRIPT_FILE
    if not script_path.is_file():
        report.add("C_MISSING", "the script was not written", fix="answer with every scene's animations")
        return report
    script = json_store_utils.read_json(script_path)
    outline = json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))
    items = outline["items"]
    scene_ids = [scene.get("id") for scene in script.get("scenes", [])]
    outline_ids = [item["slug"] for item in items]
    if scene_ids != outline_ids:
        report.add("SCRIPT_SCENES", f"the script's scene ids are {scene_ids}",
                   fix=f"write exactly these scenes in this order: {outline_ids}")
        return report
    characters = script.get("characters") or []
    character_ids = [str(character.get("id", "")) for character in characters]
    if len(set(character_ids)) != len(character_ids) or NARRATOR in character_ids:
        report.add("SCRIPT_SPEAKER", f"the script has {len(characters)} characters with ids {character_ids}",
                   fix=f"give each character its own id other than `{NARRATOR}`")
    spoken_languages = set(config.settings.narration.engines) & set(config.settings.narration.voices)
    for character in characters:
        character_language = str(character.get("language") or "")
        if character_language and character_language not in spoken_languages:
            report.add("SCRIPT_SPEAKER", f"{character.get('name')!r} speaks language {character_language!r}, which "
                                         "no voice speaks",
                       fix=f"give the character one of the languages with a voice: {sorted(spoken_languages)}, or "
                           "leave `language` empty for the video's")
    _check_character_faces(report=report, characters=characters,
                           presenter=presenter_service.choose_video_face(run_input=run_input, outline=outline,
                                                                         direction={}))
    # a native who says the taught words in another language is left out of the narration's language check
    other_language_ids = {str(character.get("id", "")) for character in characters
                          if (character.get("language") or run_input["language"]) != run_input["language"]}
    speakers = {NARRATOR, *character_ids}
    for scene in script["scenes"]:
        for index, animation in enumerate(scene.get("animations") or [], start=1):
            if str(animation.get("speaker") or NARRATOR) not in speakers:
                report.add("SCRIPT_SPEAKER", f"`{scene.get('id')}` animation {index} is said by {animation.get('speaker')!r}, "
                                             "who is not in `characters`",
                           fix=f"name `{NARRATOR}` or one of {character_ids or 'the characters you add'} as the speaker")
    kind = run_input["outputKind"]
    for scene, item in zip(script["scenes"], items):
        _check_scene(report=report, scene=scene, item=item, kind=kind,
                     is_studio_project=bool(run_input.get("isStudioProject")))
    # a marked term is said deeper with an echo: a Caine biography marked six words ("evacuee", "prefab", "Cockney"), and
    # the owner had the echo removed from every video: "Remove echo instructions from anywhere"
    term_list = [str(animation.get("term")).strip() for scene in script["scenes"]
                 for animation in scene.get("animations") or [] if str(animation.get("term") or "").strip()]
    if term_list:
        report.add("SCRIPT_TERM", f"{len(term_list)} animation(s) mark a term ({', '.join(term_list)})",
                   fix="leave `term` empty in every animation")
    if is_duration_hard:
        _check_lengths(report=report, script=script, outline=outline, run_input=run_input)
    # an estimate guesses the pauses: a Caine script estimated at 180.4 s was recorded at 178.7 s and refused on a resume.
    # Once the voice is recorded for these words, phase 3's TIMING_SHORTS_LENGTH judges the measured length instead
    is_recorded = is_narration_recorded_for_script(script=script, output_root=Path(paths.output_root))
    if is_shorts_judged and not is_recorded:
        _check_shorts_length(report=report, script=script, run_input=run_input)
    all_text = " ".join(animation.get("text", "") for scene in script["scenes"] for animation in scene.get("animations", [])
                        if str(animation.get("speaker") or NARRATOR) not in other_language_ids)
    if _detect_language(all_text) != run_input["language"]:
        report.add("SCRIPT_LANGUAGE", f"the narration reads as {_detect_language(all_text)!r}",
                   fix=f"write the narration in language {run_input['language']!r}")

    return report


def validate_script_facts(paths) -> ValidationReport:
    """Judge the fact critic's answer about this attempt's script: a major issue (the viewer would learn something
    false) refuses it. A minor one never refuses it: it rides along as a soft finding only when a major one already
    sends the script back, so the scriptwriter fixes it in that rewrite; otherwise it is only recorded."""

    report = ValidationReport(subject=output_contract.FACT_CHECK_FILE)
    report.mark_ran("FACT_ISSUE")
    fact_path = Path(paths.output_root) / output_contract.FACT_CHECK_FILE
    if not fact_path.is_file():
        return report
    issue_list = json_store_utils.read_json(fact_path).get("issues", [])
    is_refused = any(issue.get("severity") == "major" for issue in issue_list)
    for issue in issue_list:
        is_major = issue.get("severity") == "major"
        if not is_major and not is_refused:
            continue
        report.add("FACT_ISSUE" if is_major else "FACT_MINOR",
                   f"`{issue.get('scene')}` animation {issue.get('animation')} ({issue.get('kind')}, "
                   f"{issue.get('severity')}): {issue.get('detail')}", fix=str(issue.get("fix", "")),
                   is_soft=not is_major)

    return report


def validate_script_attempt(paths,
                            run_input: dict) -> ValidationReport:
    """Judge one script attempt: how the call ended first, then the file the program wrote, then the critic's issues."""

    report = chain_response_validator.validate_chain_response(
        call_log_service.build_call_log_path(paths, "script"), output_contract.SCRIPT_FILE)
    if not report.ok:
        return report
    report = validate_script_file(paths, run_input)
    if not report.is_acceptable:
        return report
    # a script with only soft findings still has its facts judged, so accepting it never lets a false fact through
    facts = validate_script_facts(paths)
    report.findings.extend(facts.findings)
    report.checks_run.extend(facts.checks_run)

    return report
