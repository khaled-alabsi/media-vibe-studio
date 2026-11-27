"""What the motion scene's workers are told about a person's way into a scene: appear, walk on the ground, never hop."""

import re

from support.harness import check

import config
from services import web_template_contract_service

VISUALIZE_FILE = config.AGENT_CONTEXT_DIR / "instructions" / "visualize.md"
SKILL_FILE = config.PLAYBOOK_ROOT / "skill" / "media-vibe-studio" / "SKILL.md"
CATALOGUE_FILE = config.AGENT_CONTEXT_DIR / "contracts" / "web-template-catalogue.md"


def _motion_contract():
    return web_template_contract_service.load_web_template_contracts()["motion"]


def _move_properties() -> dict:
    return _motion_contract().data_schema["properties"]["moves"]["items"]["properties"]


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def test_the_motion_contract_never_calls_a_hop_a_walk_defect():
    # Defect: the motion contract said `hop` was "a person walking" and its example hopped a barista in, so every
    # worker (and the studio's tool form) made people jump up 70 px at every step; the owner: "people normally walk,
    # so I don't know why this jump". Fix: `hop` is only for a thing that really jumps, a person mostly `appear`s in
    # place and `move`s on the ground only when the story has them go, and the example shows a person appearing.
    kind_text = _move_properties()["kind"]["description"]
    check("the kind text no longer calls a hop a person walking", "(a person walking)" not in kind_text, kind_text)
    check("the kind text says hop is for a thing that really jumps",
          "only for a thing that really jumps" in kind_text and "frog" in kind_text, kind_text)
    check("the kind text says a person appears in place or moves along the ground",
          "appear: " in kind_text and "move (default)" in kind_text and "never a person" in kind_text, kind_text)
    check("the ease text names a person walking for linear", "a person walking" in _move_properties()["ease"]["description"])


def test_the_motion_example_brings_its_person_in_by_appearing_and_never_hops_defect():
    # Defect: the example's barista came in with `"kind": "hop"`, the line every worker copied.
    # Fix: the barista `appear`s where it stands, and no move of the example is a hop.
    moves = _motion_contract().example["data"]["moves"]
    barista = [move for move in moves if move["object"] == "barista"]
    check("the example's person first appears in place", barista[0].get("kind") == "appear" and "to" not in barista[0],
          str(barista))
    check("no move of the example is a hop", all(move.get("kind") != "hop" for move in moves), str(moves))
    check("the example still shows a plain move", any(move.get("kind", "move") == "move" and move.get("to") for move in moves))


def test_the_workers_instructions_never_send_a_person_hopping_defect():
    # Defect: the scene designer's instruction said "a person or an animal that goes somewhere walks: `hop`" and "People
    # `hop` where they go", and the animation writer's said "Only a person or an animal hops".
    # Fix: they say a person appears in place or `move`s along the ground, and `hop` is for a thing that really jumps.
    visualize = _flat(VISUALIZE_FILE.read_text(encoding="utf-8"))
    for old in ("People `hop` where they go", "a person `hop`s when they walk somewhere",
                "walks: `hop`. Nothing else hops"):
        check(f"the scene designer's instruction no longer says '{old}'", old not in visualize)
    check("the scene designer's instruction says a person mostly appears in place",
          "A person comes into the scene" in visualize and "`appear`" in visualize)
    check("the scene designer's instruction says a person never hops", "A person never `hop`s" in visualize)
    animation = _flat((config.AGENT_CONTEXT_DIR / "output" / "animation-script.md").read_text(encoding="utf-8"))
    check("the animation writer's instruction no longer says only a person hops",
          "Only a person or an animal hops" not in animation)
    skill = _flat(SKILL_FILE.read_text(encoding="utf-8"))
    check("the skill no longer lists hop as a person's move", "with `hop`, `say`" not in skill)


def test_the_catalogue_carries_the_motion_contract_text_defect():
    # Defect: the generated catalogue (what the director and the repairer read) repeated the old kind text.
    # Fix: the catalogue is written again from the contract.
    catalogue = _flat(CATALOGUE_FILE.read_text(encoding="utf-8"))
    check("the catalogue no longer says a hop is a person walking", "(a person walking)" not in catalogue)
    check("the catalogue says hop is only for a thing that really jumps", "only for a thing that really jumps" in catalogue)
