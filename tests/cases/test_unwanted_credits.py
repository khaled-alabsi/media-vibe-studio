"""No video names a maker of `agent-context/youtube/never-credited.json` in its credits: YouTube's upload and update refuse such a
description, TikTok's post refuses such a caption, and the texts the program writes for a sport film hold none."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"          # the upload scripts
MINIMAX_CREDIT = "CREDITS\nShort moving scenes: made with MiniMax H3. Powered by MiniMax H3.\nNarrator voice: none.\n"
PLAIN_CREDIT = "CREDITS\nShort moving scenes: made with an AI video model.\nNarrator voice: none.\n"


def _load_script(name: str):
    """Give me a script of `scripts/` loaded as a module."""

    spec = importlib.util.spec_from_file_location(f"{Path(name).stem}_under_test", SCRIPTS_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _find_refusal(function, **kwargs) -> str:
    """Give me the refusal text the call ended with, or an empty text when it went through."""

    try:
        function(**kwargs)
    except SystemExit as stop:
        return str(stop.code)

    return ""


def test_a_description_that_credits_minimax_is_refused_before_it_is_sent_defect():
    # The defect: the credits of uploaded sport films named MiniMax's models, which the owner wants in no credits.
    # The fix: the check before every upload and every update refuses the text and says which name to take out.
    upload_script = _load_script("youtube_upload")
    with mock.patch.dict(os.environ, {"YT_CHECKED": "yes"}):
        credited = _find_refusal(upload_script._require_checked_description, title="T", description=f"A film.\n\n{MINIMAX_CREDIT}")
        small_letters = _find_refusal(upload_script._require_checked_description, title="T",
                                      description=f"A film.\n\n{MINIMAX_CREDIT.replace('MiniMax', 'minimax')}")
        no_heading = _find_refusal(upload_script._require_checked_description, title="T", description="A film. Powered by MiniMax H3.")
        plain = _find_refusal(upload_script._require_checked_description, title="T", description=f"A film.\n\n{PLAIN_CREDIT}")
        subject = _find_refusal(upload_script._require_checked_description, title="T",
                                description=f"MiniMax H3 against Wan 2.2: which one films a run right?\n\n{PLAIN_CREDIT}")
    harness.check("a credit with MiniMax is refused, naming it", "refused" in credited and "MiniMax" in credited, credited)
    harness.check("small letters are refused too", "refused" in small_letters, small_letters)
    harness.check("a text with no CREDITS heading is refused as a whole", "refused" in no_heading, no_heading)
    harness.check("credits without the name go through", plain == "", plain)
    harness.check("a video about the model may say its name before the credits", subject == "", subject)


def test_credits_that_name_the_model_which_cuts_out_the_background_are_refused_defect():
    # The defect: the credits of the dancing videos named the model that cuts the dancer out of her clips, which the owner keeps to himself.
    # The fix: its name and its maker's stand among the names no credits hold.
    upload_script = _load_script("youtube_upload")
    for credit in ("The dancer cut out of her clips with BEN3 (MIT).", "Backgrounds removed with a model of Prama LLC."):
        refusal = _find_refusal(upload_script.require_no_unwanted_credit, text=f"A dance.\n\nCREDITS\n{credit}\nNarrator voice: none.\n")
        harness.check(f"refused: {credit}", "refused" in refusal, refusal)


def test_a_tiktok_caption_that_credits_minimax_is_refused_before_the_page_opens_defect():
    # The defect: TikTok's captions listed MiniMax H3 among the models.
    # The fix: the post script stops before it opens a browser, for a try as for a post.
    node = shutil.which("node") or next(iter(sorted(map(str, Path.home().glob(".nvm/versions/node/*/bin/node")))), "")
    harness.check("node is on this machine", bool(node))
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        (folder / "film.mp4").write_bytes(b"")
        (folder / "caption.txt").write_text("A film. Moving scenes with AI models (MiniMax H3). #techno\n", encoding="utf-8")
        answer = subprocess.run([node, str(SCRIPTS_DIR / "tiktok_post.mjs"), "try", str(folder / "film.mp4"), str(folder / "caption.txt")],
                                capture_output=True, text=True, timeout=30, check=False)
    harness.check("the caption is refused, naming MiniMax", "refused" in answer.stderr and "MiniMax" in answer.stderr, answer.stderr)
    harness.check("the command fails", answer.returncode != 0, str(answer.returncode))


def test_the_credits_the_program_writes_for_a_sport_film_name_no_unwanted_maker_defect():
    # The defect: every sport film's credits were written with MiniMax in them.
    # The fix: the lines say "an AI picture model" and "an AI video model".
    upload_script = _load_script("youtube_upload")
    text_script = _load_script("song-videos/write_sport_film_texts")
    for picture_name, (picture_credit, picture_models) in text_script.PICTURE_CREDIT_DICT.items():
        description = text_script.CREDITS.format(pictures=picture_credit.format(person="runner"), person="runner", lights="the lamps")
        caption = text_script.TIKTOK_CREDITS.format(models=picture_models)
        for name, text in (("description", description), ("caption", caption)):
            refusal = _find_refusal(upload_script.require_no_unwanted_credit, text=text)
            harness.check(f"the {name} of a film with {picture_name} pictures goes through", refusal == "", refusal)


def test_the_texts_the_program_writes_for_a_dream_dance_name_no_unwanted_maker_and_speak_of_one_or_two_dancers():
    upload_script = _load_script("youtube_upload")
    with mock.patch.object(sys, "path", [str(SCRIPTS_DIR / "song-videos"), *sys.path]):
        text_script = _load_script("song-videos/write_dream_dance_texts")
    film = {"title": "A Song", "kind": "a slow song", "beat": "a bell", "story": "Snow falls.", "tiktok": "a young woman dances in the snow",
            "near": "the snow", "world": "The snow", "quote": ["One", "Two"], "chapters": [["", "Snow"], ["bell", "A bell"], ["out", "Morning"]]}
    turn_dict = {"bell": 12.4, "out": 60.0}

    alone_dict = text_script.build_texts(name="a-song-snow", text_dict=film, turn_dict=turn_dict)
    duet_dict = text_script.build_texts(name="a-song-snow", text_dict={**film, "dancer_count": 2}, turn_dict=turn_dict)
    for file_name, text in [*alone_dict.items(), *duet_dict.items()]:
        refusal = _find_refusal(upload_script.require_no_unwanted_credit, text=text)
        harness.check(f"{file_name} goes through", refusal == "", refusal)
    harness.check("the chapters carry the scene's times", "0:00 Snow\n0:12 A bell\n1:00 Morning\n" in alone_dict["a-song-snow.txt"])
    harness.check("one dancer has her dances", "the dancer and her dances" in alone_dict["a-song-snow-tiktok.txt"])
    harness.check("two dancers have theirs", "the dancers and their dances" in duet_dict["a-song-snow-tiktok.txt"])

    refusal = _find_refusal(text_script.build_texts, name="a-song-snow", text_dict={**film, "tiktok": "snow falls"}, turn_dict=turn_dict)
    harness.check("a TikTok line that does not begin with the dance is refused", "a young woman dances" in refusal, refusal)


def test_a_dream_dance_with_two_or_three_women_gets_its_texts_defect():
    # Defect: a film in which two or three women dance was refused, since its TikTok line had to begin with one young woman who dances.
    # Fix: the line may begin with two or three young women, and the credits name as many dancers as the film has.
    with mock.patch.object(sys, "path", [str(SCRIPTS_DIR / "song-videos"), *sys.path]):
        text_script = _load_script("song-videos/write_dream_dance_texts")
    film = {"title": "A Song", "kind": "a slow song", "beat": "a bell", "story": "Snow falls.", "near": "the snow", "world": "The snow",
            "quote": ["One", "Two"], "chapters": [["", "Snow"], ["bell", "A bell"], ["out", "Morning"]]}
    for count, word in ((2, "two"), (3, "three")):
        text_dict = text_script.build_texts(name="a-song-snow",
                                            text_dict={**film, "dancer_count": count, "tiktok": f"{word} young women dance in the snow"},
                                            turn_dict={"bell": 12.4, "out": 60.0})
        harness.check(f"the caption of {word} dancers opens with them",
                      text_dict["a-song-snow-tiktok.txt"].startswith(f"A Song by PJ ABSI: {word} young women dance in the snow."),
                      text_dict["a-song-snow-tiktok.txt"])
        harness.check(f"the credits name {word} dancers", f"The {word} dancers and the close views" in text_dict["a-song-snow.txt"])
