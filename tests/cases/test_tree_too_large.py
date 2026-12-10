"""A tree too large for its picture says what to change, in the words of the form."""

import json
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support.page_probe import PROBE, TALL, make_case

import config


def _branch(name: str, depth: int) -> dict:
    node = {"id": name, "label": f"Garden team {name}"}
    if depth:
        node["children"] = [_branch(f"{name}{index}", depth - 1) for index in range(4)]
    return node


DATA = {"direction": "right", "root": _branch("n", 3)}


def test_a_tree_too_large_to_draw_says_what_to_change_defect():
    # Defect: the picture greyed with "the tree needs 1650x4200 px". Fix: it says what to do about it.
    case = make_case("tree", DATA, [(1, {"action": "show", "targets": ["n"]})], "return 1;", resolution=TALL)
    with tempfile.TemporaryDirectory() as folder:
        jobs, output = Path(folder) / "jobs.json", Path(folder) / "results.json"
        jobs.write_text(json.dumps([case]), encoding="utf-8")
        subprocess.run(["node", str(PROBE), "--jobs", str(jobs), "--output", str(output)], capture_output=True, timeout=600,
                       cwd=str(config.PLAYBOOK_ROOT), check=True)
        said = json.loads(output.read_text(encoding="utf-8"))[0].get("error", "")
    harness.check("it says the tree is too large and what to change, with no size in pixels",
                  "too large" in said and "remove a box" in said and " px" not in said, said)
