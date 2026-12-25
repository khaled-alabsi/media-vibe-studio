"""A video uploaded in 8K says 8K in its title and in its tags, since people search for it; a smaller video never says it."""

import importlib.util
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_script(script_path: Path):
    """Give me a script loaded as a module."""

    spec = importlib.util.spec_from_file_location(f"{script_path.stem}_under_test", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _find_refusal(**kwargs) -> str:
    """Give me the refusal text of the upload script, or an empty text when the video may go up."""

    try:
        _load_script(SCRIPTS_DIR / "youtube_upload.py").require_8k_label(**kwargs)
    except SystemExit as stop:
        return str(stop.code)

    return ""


def test_an_8k_video_goes_up_only_with_8k_in_its_title_and_its_tags():
    size = {"width": 7680, "height": 4320}
    labelled_refusal = _find_refusal(**size, title="Venom - PJ ABSI (8K)", tag_list=["techno", "8K"])
    no_title_refusal = _find_refusal(**size, title="Venom - PJ ABSI", tag_list=["techno", "8K"])
    no_tag_refusal = _find_refusal(**size, title="Venom - PJ ABSI (8K)", tag_list=["techno"])

    harness.check("with both it may go up", labelled_refusal == "", labelled_refusal)
    harness.check("without 8K in the title it is refused", "the video is 8K (7680 x 4320)" in no_title_refusal, no_title_refusal)
    harness.check("without the tag it is refused", "the video is 8K (7680 x 4320)" in no_tag_refusal, no_tag_refusal)


def test_a_smaller_video_never_says_8k():
    size = {"width": 1920, "height": 1080}
    plain_refusal = _find_refusal(**size, title="Venom - PJ ABSI", tag_list=["techno"])
    wrong_title_refusal = _find_refusal(**size, title="Venom - PJ ABSI (8K)", tag_list=["techno"])
    wrong_tag_refusal = _find_refusal(**size, title="Venom - PJ ABSI", tag_list=["8k"])

    harness.check("a plain one may go up", plain_refusal == "", plain_refusal)
    harness.check("8K in its title is refused", "the video is 1920 x 1080" in wrong_title_refusal, wrong_title_refusal)
    harness.check("the tag 8k is refused", "the video is 1920 x 1080" in wrong_tag_refusal, wrong_tag_refusal)


def test_the_music_channel_writes_8k_into_the_title_and_the_tags_the_upload_script_asks_for():
    script_path = SCRIPTS_DIR / "song-videos" / "fill_music_channel.py"
    if not (SCRIPTS_DIR.parent / "internal" / "works" / "upload-schedule" / "upload_schedule.py").is_file():
        return                                             # the plan of the upload days is private, so a public copy lacks it
    script = _load_script(script_path)
    for file_name, size in (("venom-serpent-8k.mp4", {"width": 7680, "height": 4320}), ("venom-serpent.mp4", {"width": 1920, "height": 1080})):
        row = {"song": "Venom", "file": f"D:/{file_name}"}
        title = script.build_title(row=row)
        tag_list = script.build_tag_text(row=row, song_type_dict={"Venom": "Techno metal"}).split(", ")
        refusal = _find_refusal(**size, title=title, tag_list=tag_list)
        harness.check(f"the title and tags of {file_name} are accepted", refusal == "", f"{title} {tag_list} {refusal}")
