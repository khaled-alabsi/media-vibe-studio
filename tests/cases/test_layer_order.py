"""The layers of `src/`, lowest first, and the rule `docs/ARCHITECTURE.md` states: a module imports only its own layer and the
layers below it, and nothing of the model server or the Studio's server, which stand on top of `src/`."""

from __future__ import annotations

import ast
from pathlib import Path

from support import harness

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
ARCHITECTURE_PAGE = ROOT / "docs" / "ARCHITECTURE.md"

# lowest first; a new folder of `src/` takes its place here and its row in the architecture page's layer table
LAYER_ORDER = ("config", "agent_client", "models", "schemas", "utils", "run_state", "services", "validators", "prompts",
               "chains", "steps", "graph", "cli")
# the command line starts the model server (`mvs serve-models`), so it alone stands above it
SERVER_STARTER = "cli"


def _list_imported_modules(source_text: str) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source_text)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module)

    return names


def _list_outside_modules() -> set[str]:
    """The names code beside `src/` is imported by: the model server's package, and each module of the Studio's server."""

    return {"model_server"} | {path.stem for path in (ROOT / "studio" / "server").glob("*.py")}


def _find_wrong_imports(own_layer: str,
                        source_text: str,
                        outside_modules: set[str]) -> list[str]:
    wrong = []
    for module in sorted(_list_imported_modules(source_text)):
        package = module.split(".")[0]
        if package in LAYER_ORDER:
            if LAYER_ORDER.index(package) > LAYER_ORDER.index(own_layer):
                wrong.append(module)
        elif package in outside_modules and not (own_layer == SERVER_STARTER and package == "model_server"):
            wrong.append(module)

    return wrong


def test_every_folder_and_module_of_src_has_a_place_in_the_layer_order():
    found = {path.name for path in SRC.iterdir() if path.is_dir() and any(path.glob("*.py"))}
    found |= {path.stem for path in SRC.glob("*.py")}
    harness.check("every folder and module at the top of src/ is a layer", found == set(LAYER_ORDER),
                  f"not in the order: {sorted(found - set(LAYER_ORDER))}; not on disk: {sorted(set(LAYER_ORDER) - found)}")


def test_no_module_imports_a_layer_above_its_own_defect():
    # Defect: 20 imports went up the layers or out of `src/` (a data class importing a service, a service importing the
    # Studio's server) while the architecture page said that tests check this; none did.
    # Fix: the modules were moved to the layer they belong to, and this test reads every import.
    outside_modules = _list_outside_modules()
    for path in sorted(SRC.rglob("*.py")):
        relative = path.relative_to(SRC)
        own_layer = relative.parts[0].removesuffix(".py")
        if own_layer not in LAYER_ORDER:
            continue
        wrong = _find_wrong_imports(own_layer=own_layer, source_text=path.read_text(encoding="utf-8"),
                                    outside_modules=outside_modules)
        harness.check(f"{relative} imports only its own layer and the ones below it", not wrong,
                      f"{wrong} - move the code to the layer that may use it")


def test_the_check_refuses_an_upward_import_and_spares_a_downward_one():
    outside_modules = _list_outside_modules()
    cases = [("a data class that imports a service", "models", "from services.tts_service import speak", True),
             ("a service that imports a step", "services", "from steps import casting_service", True),
             ("an import inside a function", "models", "def f():\n    import graph.routing", True),
             ("a service that imports the Studio's server", "services", "import studio_server", True),
             ("a service that imports the model server", "services", "from model_server import http_server", True),
             ("a service that imports a data class", "services", "from models.run_paths import RunPaths", False),
             ("a module that imports its own layer", "services", "from services import tts_service", False),
             ("the command line that starts the model server", "cli", "from model_server import http_server", False),
             ("a library", "models", "import json\nfrom pydantic import BaseModel", False)]
    for label, own_layer, source_text, is_refused in cases:
        wrong = _find_wrong_imports(own_layer=own_layer, source_text=source_text, outside_modules=outside_modules)
        harness.check(f"{label} is {'refused' if is_refused else 'allowed'}", bool(wrong) == is_refused, str(wrong))


def test_the_architecture_page_names_every_layer():
    page = ARCHITECTURE_PAGE.read_text(encoding="utf-8")
    table = page.split("## The Python layers", 1)[-1].split("\n## ", 1)[0]
    for layer in LAYER_ORDER:
        shown = f"src/{layer}.py" if (SRC / f"{layer}.py").is_file() else f"src/{layer}/"
        harness.check(f"the layer table of docs/ARCHITECTURE.md names {shown}", f"`{shown}" in table)
