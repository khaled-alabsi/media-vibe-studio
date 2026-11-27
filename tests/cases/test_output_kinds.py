"""A run makes one output kind: a narrated video, a silent video, an animation or one image.

How the kind is chosen (the option, the output's ending, the request's words), what `00_input.json` keeps of it, how
phase 3 times animations with no voice, and that a narrated video's requests are the ones sent before kinds existed.
"""

import argparse
import hashlib
import io
import json
import logging
import tempfile
from pathlib import Path

from support import harness
from support import prompt_requests

import cli
import config
from cli import run_command
from models import output_contract
from models import output_kind
from models.run_paths import RunPaths
from services import animation_timing_service
from services import presenter_service
from services import run_input_service
from utils import output_kind_utils
from validators import timing_validator

# The human message of every call of a narrated video, as the message builders rendered it before output kinds existed
# (sha256 of `support.prompt_requests.render_requests("video")`). The system messages are compared live in
# test_injected_context, since other work changes the catalogues they carry; the designer's list of library pictures is
# left out for the same reason: a picture added to the library changed the scene designer's and enhancer's hashes.
LIBRARY_LINE_START = "Library pictures the scene's words find"
VIDEO_HUMAN_MESSAGE_HASHES = {
    # a run given `--about-duration` (or no length) tells the planner its length is a wish, not a hard limit; the planner
    # also chooses the presenter, so its message ends with the presenter line (none, in this run); its length line asks
    # for scenes adding up to the length less the 2 s of silence before the first word
    "outline": "f3e598b7a7046ec3024bb2e573115da5e02f88f1a908fb0f5833f97d6d4f7b19",
    # the scriptwriter's message carries the planner's introduction plan, its field and thing named, and its agenda; the
    # coffee story's intro is planned at 15 s and its agenda at 8 s, the least the plan check allows, so the word budgets moved;
    # the intro's fifth animation says what the viewer takes away and no longer names the stops the agenda names next
    # a narrated video's scriptwriter is also told the faces a character may be shown by (the list of faces is left
    # out of the hash, like the library pictures); the agenda is asked for in the `excited` mood, a few words a stop
    "script": "9fb07d23dccd208368c84128f940d76724ae3c30e13a75ad5cf6d0224d13a070",
    # the coffee story has an agenda scene second, so the critic, the director and every later scene's slug moved; the
    # critic is told which scene is the agenda and the mood of each of its animations
    "fact-check": "f4788f370a4bcec8bcbc37d56bbb679c5669de1bd5072e44e0300c4136175e62",
    # the director's message names the script's characters ("none; only the narrator speaks" here), and lists no icons:
    # the video draws none; the presenter is the planner's choice, so it has no presenter line
    # and tells the director that a character shown by a talking face needs no cast entry
    "direct": "1a29421408f121d9d03f26c323dfbc5fd9b53e83018b29eedce2fc7569dd600f",
    # the designer's message lists the previous scene's parts: ids, words, pictures and where each ended; an English
    # video's language line no longer adds "never in English unless the video is English"
    "visualize": "1b8e32a0206dca119d24b641ab04040d491558463fca48380b15d40d22f86fa1",
    "enhance": "de27840486ffb1b45b935abcab05ebf4d1a6aff2ac3374546dbcc2a2205a4435",
    "review": "14ef904dd69e059af721de9931f62057f5c0ecb991cdf1fd7d34e3a97b7b53ac",
    # each cut is one picture, the scene that ends on its left and the one that begins on its right, so a local model
    # can read all of a long video's request (`test_final_review_pictures`)
    "final-review": "ac3e4962969fb99e6f93e33ed3daf74d710f8b1d37bcd29ff9351fc943433850",
}
FRAME_S = 1.0 / 30                                            # one frame of a scene's clip


def _parse(*words: str) -> argparse.Namespace:
    args = cli.build_parser().parse_args(["run", *words])
    args.logger = logging.getLogger("output-kinds")

    return args


def _capture_log(args: argparse.Namespace) -> io.StringIO:
    """Everything the run prints, kept for the test to read."""

    stream = io.StringIO()
    logger = logging.getLogger(f"output-kinds-{id(stream)}")
    logger.addHandler(logging.StreamHandler(stream))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    args.logger = logger

    return stream


def test_a_copied_run_folder_writes_its_video_beside_itself_never_over_the_first_one_defect():
    # Defect: round 16's folder was copied for a redo under a new name; its input file still named the first run's
    # video, and the copy's assembly overwrote that finished video. Fix: the finished file is always beside its own
    # folder, by the folder's name; only its ending comes from the record.
    root = Path(tempfile.mkdtemp())
    copy = root / "round-16-money-2"
    copy.mkdir()
    (copy / output_contract.INPUT_FILE).write_text(json.dumps({"outputFile": str(root / "round-16-money.mp4"),
                                                               "outputKind": "video"}), encoding="utf-8")
    run_input = run_input_service.read_run_input(copy)
    harness.check("the copy's video is its own file", run_input["outputFile"] == str(root / "round-16-money-2.mp4"),
                  run_input["outputFile"])
    (copy / output_contract.INPUT_FILE).write_text(json.dumps({"outputFile": str(root / "elsewhere.png")}),
                                                   encoding="utf-8")
    harness.check("the recorded ending is kept", run_input_service.read_run_input(copy)["outputFile"]
                  == str(root / "round-16-money-2.png"))


def test_the_requests_own_words_choose_the_kind():
    cases = {"create a diagram shows kafka used in system": output_kind.IMAGE,
             "how a cache works, video without voice": output_kind.SILENT,
             "animation of a TCP handshake": output_kind.ANIMATION,
             "an animation without voice": output_kind.ANIMATION,
             "a video about kafka with diagrams": output_kind.VIDEO,
             "Draw a picture of a coffee shop": output_kind.IMAGE,
             "erstelle ein Diagramm von Kafka": output_kind.IMAGE,
             "wie ein Cache funktioniert, ohne Stimme": output_kind.SILENT,
             "eine Animation des TCP-Handshakes": output_kind.ANIMATION}
    for text, kind in cases.items():
        found, matched_words = output_kind_utils.detect_output_kind(text)
        harness.check(f"{text!r} asks for {kind}", found == kind, f"{found} from {matched_words!r}")


def test_words_that_only_look_like_a_kind_ask_for_a_video():
    # the lookalikes: an image word that does not open the request, a word holding a kind's word inside it
    for text in ("how DNS works, with a diagram of each step", "how a commute is planned", "silently failing jobs",
                 "make the case for queues", "a gifted cashier explains orders", "images in a container registry"):
        found, matched_words = output_kind_utils.detect_output_kind(text)
        harness.check(f"{text!r} asks for a video", (found, matched_words) == (output_kind.VIDEO, ""),
                      f"{found} from {matched_words!r}")


def _resolve_kind(*words: str) -> tuple[str, str]:
    """The kind a `run` line makes and why, its topic's words read as a new run reads them."""

    args = _parse(*words)

    return run_command._resolve_output_kind(args=args, topic_text=args.topic_text)


def test_the_option_wins_over_the_ending_and_the_ending_wins_over_the_words():
    kind, reason = _resolve_kind("--topic", "animation of a queue", "--kind", "video", "--output", "x.mp4")
    harness.check("--kind wins over the words", (kind, reason) == ("video", "from --kind"), f"{kind} {reason}")
    kind, reason = _resolve_kind("--topic", "a queue", "--kind", "image", "--output", "x.gif")
    harness.check("--kind wins over the ending", kind == "image", f"{kind} {reason}")
    kind, reason = _resolve_kind("--topic", "a queue, video without voice", "--output", "x.gif")
    harness.check("the ending wins over the words", (kind, reason) == ("animation", "from the ending .gif"),
                  f"{kind} {reason}")
    kind, reason = _resolve_kind("--topic", "create a diagram shows kafka used in system", "--output", "x.png")
    harness.check("a .png names an image", kind == "image", f"{kind} {reason}")
    kind, reason = _resolve_kind("--topic", "create a diagram shows kafka used in system", "--output", "x.mp4")
    harness.check("the words name an image, and the reason quotes them",
                  (kind, reason) == ("image", 'from the words "create a diagram"'), f"{kind} {reason}")
    kind, reason = _resolve_kind("--topic", "how queues work", "--output", "x.mp4")
    harness.check("nothing names a kind: a video", (kind, reason) == ("video", "the default"), f"{kind} {reason}")


def test_an_image_asked_for_as_an_mp4_is_refused_naming_the_png():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "queues", "--kind", "image", "--output", str(root / "x.mp4"))
    log = _capture_log(args)
    code = run_command.cmd_run(args)
    harness.check("the line exits 2", code == 2, str(code))
    harness.check("the refusal names the ending that fits", "x.png" in log.getvalue() and ".png" in log.getvalue(),
                  log.getvalue())
    harness.check("nothing was written for a run that cannot be made", not (root / "x").exists(),
                  str(sorted(root.rglob("*"))))


def test_an_svg_is_refused_naming_the_endings_that_exist():
    try:
        run_command.resolve_paths(_parse("--topic", "queues", "--output", "x.svg"))
        harness.check("an .svg is refused", False, "it was accepted")
    except run_command.BadTarget as refused:
        harness.check("an .svg is refused, naming the PNG form", "PNG" in str(refused) and ".png" in str(refused),
                      str(refused))


def test_the_run_input_keeps_the_kind_and_the_captions_choice():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how DNS resolves a name", "--kind", "silent", "--no-captions",
                  "--output", str(root / "dns.mp4"))
    paths = run_command.resolve_paths(args)
    run_input, reason = run_command._resolve_run_input(paths, args)
    stored = json.loads((paths.output_root / output_contract.INPUT_FILE).read_text(encoding="utf-8"))
    harness.check("00_input.json says silent, no captions, and the file to write",
                  (stored["outputKind"], stored["hasCaptions"], stored["outputFile"])
                  == ("silent", False, str((root / "dns.mp4").resolve())), str(stored))
    harness.check("what the run is handed is what was written", run_input == stored)
    harness.check("the reason is the option", reason == "from --kind", reason)


def test_a_folder_started_before_kinds_reads_as_a_video_and_resumes():
    root = Path(tempfile.mkdtemp())
    output_root = root / "old"
    output_root.mkdir()
    old_input = {"schemaVersion": 1, "topic": "queues", "document": "", "paragraphs": [], "isDigest": False,
                 "durationSeconds": 90.0, "language": "en", "outputVideo": str(root / "old.mp4")}
    (output_root / output_contract.INPUT_FILE).write_text(json.dumps(old_input), encoding="utf-8")
    args = _parse("--output", str(root / "old.mp4"), "--resume", "--kind", "image")
    log = _capture_log(args)
    run_input, reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("it reads as a narrated video", run_input["outputKind"] == "video", str(run_input))
    harness.check("its file to write is the one it named",
                  Path(run_input["outputFile"]).resolve() == (root / "old.mp4").resolve(),
                  str(run_input))
    harness.check("the stored kind is used, with one warning line naming both",
                  "--kind image is not used" in log.getvalue() and "video" in log.getvalue(), log.getvalue())
    harness.check("the reason says where the kind came from", output_contract.INPUT_FILE in reason, reason)


def test_the_length_defaults_by_kind_and_an_image_stores_none():
    harness.check("--duration has no fixed default", _parse("--topic", "x", "--output", "x.mp4").duration_s is None)
    for words, kind, seconds in ((("--output", "a.mp4"), "video", 90.0),
                                 (("--kind", "silent", "--output", "b.mp4"), "silent", 90.0),
                                 (("--output", "c.gif"), "animation", 12.0),
                                 (("--output", "d.png", "--duration", "30"), "image", 0.0),
                                 (("--output", "e.gif", "--duration", "8"), "animation", 8.0)):
        root = Path(tempfile.mkdtemp())
        line = [word if not word.endswith((".mp4", ".gif", ".png")) else str(root / word) for word in words]
        args = _parse("--topic", "how a queue works", *line)
        run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
        harness.check(f"{' '.join(words)}: a {kind} of {seconds:.0f} s",
                      (run_input["outputKind"], run_input["durationSeconds"]) == (kind, seconds), str(run_input))


def test_duration_is_a_hard_length_and_about_duration_a_wish_never_both():
    # Defect: a 45 s request was refused for its length again and again though it was only a wish. Fix: `--duration`
    # stores a hard length (its plan and script length checks run) and `--about-duration` stores a wish (they never
    # run); giving both is refused by name.
    for words, is_hard, seconds in ((("--duration", "60"), True, 60.0), (("--about-duration", "180"), False, 180.0),
                                    ((), False, 90.0)):
        root = Path(tempfile.mkdtemp())
        args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), *words)
        run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
        harness.check(f"{' '.join(words) or 'no length argument'}: {seconds:.0f} s, hard is {is_hard}",
                      (run_input["durationSeconds"], run_input["isDurationHard"]) == (seconds, is_hard),
                      str(run_input))
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "b.mp4"), "--duration", "60",
                  "--about-duration", "90")
    try:
        run_command._resolve_run_input(run_command.resolve_paths(args), args)
    except run_command.BadTarget as refusal:
        harness.check("both arguments are refused by name", "--about-duration" in str(refusal), str(refusal))
    else:
        harness.check("both arguments are refused by name", False, "no refusal")


def test_format_shorts_asks_for_a_tall_video_of_about_90_seconds_and_any_length_can_be_given():
    # The owner asked for an argument that makes the video fit YouTube Shorts and TikTok (1080 x 1920), about 90 seconds
    # long with no hard limit, and longer when `--about-duration` or `--duration` says so.
    for words, seconds, is_hard in (((), 90.0, False), (("--about-duration", "150"), 150.0, False),
                                    (("--duration", "180"), 180.0, True)):
        root = Path(tempfile.mkdtemp())
        args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"), "--format", "shorts", *words)
        run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
        harness.check(f"shorts {' '.join(words) or 'with no length'}: tall, {seconds:.0f} s, hard is {is_hard}",
                      (run_input["videoFormat"], run_input["durationSeconds"], run_input["isDurationHard"])
                      == ("shorts", seconds, is_hard), str(run_input))
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "b.mp4"), "--format", "landscape")
    run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("--format landscape is the wide video", run_input["videoFormat"] == "landscape", str(run_input))
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "a queue", "--output", str(root / "c.png"), "--format", "shorts")
    try:
        run_command._resolve_run_input(run_command.resolve_paths(args), args)
    except run_command.BadTarget as refusal:
        harness.check("an image cannot be a tall video, by name", "--format shorts" in str(refusal), str(refusal))
    else:
        harness.check("an image cannot be a tall video, by name", False, "no refusal")


def test_max_attempts_one_means_no_retry_and_a_resume_can_change_it():
    # The owner asked for the enhancing loop's runs to take no retries: the first refusal blocks the piece of work, the
    # program is fixed, and a resume tries it again. `--max-attempts N` sets the tries of a new run and of a resume.
    harness.check("no argument keeps the configured tries",
                  run_command._read_budgets(None)["maxAttempts"] == run_command.config.settings.budgets.max_attempts)
    harness.check("1 is one try, 0 and a negative number are one too",
                  [run_command._read_budgets(number)["maxAttempts"] for number in (1, 0, -3, 4)]
                  == [1, run_command.config.settings.budgets.max_attempts, 1, 4])
    harness.check("the argument is read by the run command",
                  _parse("--topic", "a", "--output", "a.mp4", "--max-attempts", "1").max_attempts == 1
                  and _parse("--topic", "a", "--output", "a.mp4").max_attempts is None)


def _build_script(*texts: str) -> dict:
    return {"scenes": [{"id": "s01-a", "animations": [{"text": text, "cue": "a row"} for text in texts]}]}


def test_a_silent_animation_lasts_its_reading_time_and_never_under_its_floor():
    long_text = "The ticket waits on the rail until the barista is free."
    timing = animation_timing_service.time_script_without_voice(_build_script(long_text, "Go."), "en", "silent", 90.0)
    first, second = timing["scenes"][0]["animations"]
    harness.check("a long caption lasts its characters at 15 a second",
                  abs(first["seconds"] - len(long_text) / config.settings.narration.chars_per_second["en"]) < 0.001,
                  str(first))
    harness.check("a short one lasts the floor", second["seconds"] == config.settings.output_kinds.min_caption_animation_s,
                  str(second))
    harness.check("the second starts after the first and the gap",
                  abs(second["start"] - first["end"] - config.settings.output_kinds.animation_gap_s) < 0.002, str(timing))
    harness.check("the file says nothing was spoken, and by which rule",
                  (timing["voice"], timing["timedBy"]) == ("none", "reading time"), str(timing))
    harness.check("no audio and no sample rate anywhere", "audio" not in json.dumps(timing)
                  and "sampleRate" not in json.dumps(timing))


def test_an_animation_lasts_the_asked_length_within_one_frame():
    for animation_count in (1, 4, 6):
        texts = [f"Step {index} moves." for index in range(animation_count)]
        timing = animation_timing_service.time_script_without_voice(_build_script(*texts), "en", "animation", 10.0)
        scene = timing["scenes"][0]
        harness.check(f"{animation_count} animations: the scene lasts 10 s", abs(scene["duration"] - 10.0) < FRAME_S,
                      str(scene["duration"]))
        harness.check(f"{animation_count} animations: every animation is as long", len({animation["seconds"] for animation in scene["animations"]})
                      == 1, str(scene["animations"]))
    timing = animation_timing_service.time_script_without_voice(_build_script("a.", "b.", "c.", "d."), "en", "animation", 10.0)
    harness.check("the design's example: 10 s over 4 animations is 2.16 s each",
                  abs(timing["scenes"][0]["animations"][0]["seconds"] - 2.1625) < 0.001, str(timing["scenes"][0]["animations"][0]))


def test_an_image_animation_lasts_its_fixed_time():
    timing = animation_timing_service.time_script_without_voice(_build_script("a.", "b.", "c."), "en", "image", 0.0)
    scene = timing["scenes"][0]
    harness.check("each animation lasts 2.5 s", [animation["seconds"] for animation in scene["animations"]] == [2.5, 2.5, 2.5],
                  str(scene["animations"]))
    harness.check("three animations make an 8.6 s clip", abs(scene["duration"] - 8.6) < 0.001, str(scene["duration"]))


def _write_timing_folder(timing: dict, script: dict) -> RunPaths:
    root = Path(tempfile.mkdtemp())
    (root / output_contract.SCRIPT_FILE).write_text(json.dumps(script), encoding="utf-8")
    (root / output_contract.TIMING_FILE).write_text(json.dumps(timing), encoding="utf-8")

    return RunPaths(repository=root, module="m", output_root_override=root)


def test_the_timing_check_passes_a_file_with_no_voice_and_still_refuses_a_cut_animation():
    script = _build_script("The ticket waits on the rail until the barista is free.", "Go.")
    timing = animation_timing_service.time_script_without_voice(script, "en", "silent", 90.0)
    report = timing_validator.validate_timing_file(_write_timing_folder(timing, script))
    harness.check("a silent timing with no WAV passes", report.ok, report.render_summary())
    timing["scenes"][0]["animations"][1]["seconds"] = 0.2
    codes = harness.codes(timing_validator.validate_timing_file(_write_timing_folder(timing, script)))
    harness.check("an animation of 0.2 s is refused, and only for its length", codes == {"TIMING_ANIMATION"}, str(codes))
    # a spoken timing as phase 3's voice writes it: no `voice` field, and audio paths, here pointing at no file
    spoken = json.loads(json.dumps(timing))
    del spoken["voice"]
    spoken["scenes"][0]["audio"] = "03_audio/s01-a/scene.wav"
    for animation in spoken["scenes"][0]["animations"]:
        animation["audio"] = f"03_audio/s01-a/animation-{animation['index']:02d}.wav"
    codes = harness.codes(timing_validator.validate_timing_file(_write_timing_folder(spoken, script)))
    harness.check("a spoken timing still needs its audio", {"C_MISSING", "TIMING_ANIMATION"} <= codes, str(codes))


def _drop_library_line(human_text: str) -> str:
    """The message without its list of library pictures and its list of faces: the lists name what the libraries hold,
    which grows with every picture and face added, so they are checked in their own tests and left out of the hash."""

    face_line_starts = tuple(f"  - {name}: " for name in presenter_service.list_face_names())

    return "\n".join(line for line in human_text.split("\n")
                     if not line.startswith(LIBRARY_LINE_START) and not line.startswith(face_line_starts))


def test_a_narrated_videos_requests_are_the_ones_sent_before_kinds_existed():
    rendered = prompt_requests.render_requests(output_kind.VIDEO)
    for name, expected in VIDEO_HUMAN_MESSAGE_HASHES.items():
        human_text = _drop_library_line(rendered[name][1])
        harness.check(f"{name}: the video's human message is unchanged",
                      hashlib.sha256(human_text.encode("utf-8")).hexdigest() == expected, human_text[:300])


def test_the_designer_is_shown_the_library_pictures_its_scene_words_find_defect():
    # Defect: round 12's scene designer asked the image model for a "server crash alert", a "buzzer" and a "red square
    # box", none of which could be cut out of its green screen (the scene was blocked), while the library held a bell,
    # an alarm clock and a package: only casting was ever shown the library. Fix: the designer's request lists the
    # library pictures the scene's words find, to use as `object:<name>` before any `make:`.
    text = prompt_requests.render_requests(output_kind.VIDEO)["visualize"][1]
    harness.check("the request lists library pictures for the scene's words",
                  "Library pictures the scene's words find, each used as `object:<name>`: " in text, text[-700:])
    harness.check("and says to use one before a `make:`", "before you ask for a `make:` picture" in text)


def test_the_designer_is_told_the_previous_scenes_ids_words_pictures_and_places_defect():
    # Defect: in round 9 the scene designer was sent only the previous scene's template and header, so it could not
    # reuse the cash box's id and picture as `visualize.md` asks, and the next scene's bar was not tied to it.
    # Fix: the request lists each part of the previous scene with an id: its words, its picture, and where it ended
    # (its last place, or hidden).
    human_text = prompt_requests.render_requests(output_kind.VIDEO)["visualize"][1]
    harness.check("the previous scene is named by its template and header",
                  "The previous scene (`motion`, \"The order arrives\")" in human_text, human_text[-600:])
    harness.check("a part that moved is listed with its words, its picture and its last place",
                  "  cup: \"Order\", picture `object:coffee cup`, ends at x 1200, y 540" in human_text,
                  human_text[-600:])
    harness.check("a part that went away is listed as hidden at the end",
                  "  till: \"Till\", picture `object:cash register`, hidden at the end" in human_text,
                  human_text[-600:])


def test_each_kind_asks_its_planner_and_scriptwriter_for_what_it_makes():
    image, animation, silent = (prompt_requests.render_requests(kind)
                                for kind in (output_kind.IMAGE, output_kind.ANIMATION, output_kind.SILENT))
    harness.check("an image asks for one picture", image["outline"][1].startswith("Plan this picture.")
                  and "Plan exactly one scene, role body" in image["outline"][1], image["outline"][1][:300])
    harness.check("an animation asks for one scene of the asked length",
                  "Plan exactly one scene, role body, whose target_seconds is 40" in animation["outline"][1],
                  animation["outline"][1][:300])
    harness.check("an image's and a GIF clip's animations have no word budget",
                  "words," not in image["script"][1] and "words," not in animation["script"][1]
                  and "fixed pace" not in image["script"][1], image["script"][1][:400])
    harness.check("a silent video's captions keep their budgets, read and not spoken",
                  "read at a fixed pace" in silent["script"][1] and "about " in silent["script"][1]
                  and "voice speaks" not in silent["script"][1], silent["script"][1][:400])
    harness.check("the reviewer of a silent video reads captions, never narration",
                  "Caption:" in silent["review"][1] and "Narration:" not in silent["review"][1],
                  silent["review"][1][:300])
    harness.check("the final critic of a silent video reads captions at each cut",
                  "Caption before the cut" in silent["final-review"][1] and "Heard" not in silent["final-review"][1],
                  silent["final-review"][1][:300])
    harness.check("the designer of an image is told animation lengths, not spoken lengths",
                  "each with its length and" in image["visualize"][1] and "spoken" not in image["visualize"][1],
                  image["visualize"][1][:400])
    harness.check("one scene has no cut: no final critic is asked", "final-review" not in image)


def test_the_console_names_the_kind_and_why_before_any_model_is_called():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "create a diagram shows kafka used in system", "--output", str(root / "kafka.png"),
                  "--dry-run", "--to", "1")
    log = _capture_log(args)
    saved_harness_dir = config.HARNESS_DIR
    config.HARNESS_DIR = root / "harness"                     # a listening `answer --wait` never hears this test's run
    try:
        run_command.cmd_run(args)
    finally:
        config.HARNESS_DIR = saved_harness_dir
    lines = log.getvalue().splitlines()
    kind_lines = [line for line in lines if line.strip().startswith("kind ")]
    harness.check("one kind line, with the ending as its reason", kind_lines == ["  kind    : image (from the ending "
                                                                                 ".png)"], str(kind_lines))
    output_lines = [line for line in lines if line.strip().startswith("output ")]
    harness.check("the output line names the PNG", len(output_lines) == 1 and output_lines[0].endswith("kafka.png"),
                  str(output_lines))
    harness.check("no line still calls the file a video", not any(line.strip().startswith("video ") for line in lines),
                  str(lines[:12]))
    stored = run_input_service.read_run_input(root / "kafka")
    harness.check("the dry run's input says image", stored["outputKind"] == "image", str(stored))
