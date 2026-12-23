"""The Studio says a problem in the user's words: no settings file, no settings key, no folder path."""

import sys
from pathlib import Path

from support import harness

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))

import plain_findings
from services import model_endpoint_client

NO_DRAWING_SERVER = {"code": "DRAWING_NOT_MADE",
                     "detail": "the picture C:\\Users\\ann\\media\\wheel.png could not be redrawn: no server is set for "
                               "drawings: `providers.svg_drawing.url` is empty",
                     "fix": "set `providers.svg_drawing.url` to a model server with unlimited-svg (`mvs-sp serve-models` on a "
                            "Mac), or show the picture with another tool"}
NO_PICTURE_SERVER = {"code": "PICTURE_NOT_MADE",
                     "detail": "no image model server is named to make `weekly flight`: no model server is named for image: "
                               "set `providers.image.url` in playbook.local.json, or `PB_PROVIDERS__IMAGE__URL` in the "
                               "environment",
                     "fix": "use a picture of a library (`object:`) or a `photo:`"}
WITH_A_PATH = {"code": "X", "detail": "the picture /Users/ann/projects/pictures/wheel.png is too small", "fix": ""}
WITH_AN_ADDRESS = {"code": "X", "detail": "the image server http://host.local:8090/v1 lists no model", "fix": ""}
WORDS_OF_THE_PROGRAM = ("providers", "playbook", "PB_PROVIDERS", "mvs ", "mvs-sp", "Users", "`")


def test_a_missing_model_server_and_a_file_path_are_said_in_plain_words_defect():
    # Defect: a picture from words, or a redrawn picture, greyed the scene with a settings key, a settings file and a full
    # folder path. Fix: the Studio's server says what is missing on this computer and what to do instead.
    said = plain_findings.say_for_the_studio([NO_DRAWING_SERVER, NO_PICTURE_SERVER, WITH_A_PATH, WITH_AN_ADDRESS])
    for found in said[:3]:
        shown = f"{found['detail']} {found['fix']}"
        harness.check(f"no program word or folder is shown: {found['code']}",
                      not any(word in shown for word in WORDS_OF_THE_PROGRAM), shown)
    harness.check("the drawing's sentence names what is missing", "no drawing server" in said[0]["detail"], said[0]["detail"])
    harness.check("the picture's sentence keeps the words asked for", "weekly flight" in said[1]["detail"], said[1]["detail"])
    harness.check("a file keeps its name", said[2]["detail"] == "the picture wheel.png is too small", said[2]["detail"])
    harness.check("a web address stays whole", said[3]["detail"] == WITH_AN_ADDRESS["detail"], said[3]["detail"])


def test_the_tool_list_says_before_a_choice_that_a_tool_needs_a_server_that_is_not_there_defect():
    # Defect: the drawing tool was offered like any other, and a new picture greyed the scene where no drawing server is set.
    templates = [{"name": "svg_drawing"}, {"name": "pie"}]
    original = model_endpoint_client.find_endpoints
    try:
        model_endpoint_client.find_endpoints = lambda kind: []
        without = plain_findings.add_server_notices(templates)
        model_endpoint_client.find_endpoints = lambda kind: ["a server"]
        with_server = plain_findings.add_server_notices(templates)
    finally:
        model_endpoint_client.find_endpoints = original
    harness.check("without the server the drawing tool says so", "drawing server" in without[0].get("notice", ""), str(without))
    harness.check("no other tool is marked, and none with the server there",
                  "notice" not in without[1] and not any("notice" in entry for entry in with_server), str(with_server))
