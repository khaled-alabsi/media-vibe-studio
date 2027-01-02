"""The list of places a remark on a video touches names every level of the playbook, and the finished videos."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

REPOSITORY = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPOSITORY / "scripts" / "list_feedback_places.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("list_feedback_places_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


def test_every_level_of_a_playbook_is_listed_defect():
    # Defect: after a remark on the openings of all discovery videos, the step and the styles were mended, and the templates every new
    # video is copied from went on asking for the old kind of opening. Fix: the list names each level, the templates included.
    script = _load_script()
    place_list, _ = script.list_places(root=REPOSITORY, playbook="discovery", word_list=["opening"], also_list=[])
    name_list = [name for name, _ in place_list]
    for wanted in ('agent-context/playbooks/discovery.md, "Choose the opening"',
                   'agent-context/playbooks/discovery.md, "Curious listener"',
                   "agent-context/steps/choose-opening/step.json",
                   'agent-context/styles/discovery-hard.md, "Idea order"',
                   "agent-context/styles/examples/discovery-hard/template/project.json",
                   "agent-context/styles/examples/discovery-known/README.md",
                   'agent-context/base/constitution.md, "Content"'):
        harness.check(f"{wanted} is listed once", name_list.count(wanted) == 1, str(name_list.count(wanted)))
    other_list = [name for name in name_list if "styles/who-is" in name]
    harness.check("a style of another playbook is not listed", other_list == [], str(other_list[:3]))


def test_a_place_with_a_word_comes_first_with_its_true_line_numbers():
    script = _load_script()
    with tempfile.TemporaryDirectory() as folder:
        note_path = Path(folder) / "note.md"
        note_path.write_text("# Note\n\nNothing here.\n\n## First\n\nplain\n\n## Second\n\nThe TITLE stands here.\n", encoding="utf-8")
        place_list = script._list_file_places(path=note_path, root=Path(folder), word_list=["title"])
    harness.check("the word is found in capitals, at its line of the whole file",
                  place_list == [("note.md, its top", []), ('note.md, "First"', []), ('note.md, "Second"', [11])],
                  str(place_list))
    text = script.render_places(place_list=place_list, video_list=["output/a-video"])
    harness.check("the place with the word stands before the ones without",
                  text.index('"Second": line 11') < text.index("hold none of them") < text.index('"First"') < text.index("output/a-video"),
                  text)


def test_only_finished_videos_of_the_playbook_are_listed():
    script = _load_script()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, style, is_finished in (("done", "discovery-hard", True), ("draft", "discovery-hard", False), ("other", "quotation", True)):
            (root / "output" / name / "full").mkdir(parents=True)
            (root / "output" / name / "project.json").write_text(json.dumps({"videoStyle": style}), encoding="utf-8")
            if is_finished:
                (root / "output" / name / "full" / "video-1.mp4").write_bytes(b"")
        video_list = script._list_finished_videos(root=root, style_list=["discovery-hard"])
    harness.check("the finished one alone is listed", video_list == ["output/done"], str(video_list))


def test_an_unknown_playbook_or_file_is_refused_by_name():
    script = _load_script()
    for name, playbook, also_list in (("a playbook", "no-such-playbook", []), ("a file", "discovery", [Path("/no/such/file.md")])):
        message = ""
        try:
            script.list_places(root=REPOSITORY, playbook=playbook, word_list=["title"], also_list=also_list)
        except FileNotFoundError as error:
            message = str(error)
        harness.check(f"{name} that does not exist is named", "no-such" in message or "/no/such/file.md" in message, message)
