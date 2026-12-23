"""The program starts with no model package installed.

The container image holds the program and no model: every model is a server the program calls by URL. So every module of
the program (`src/`, the studio server) must import with each model package missing. A fresh Python refuses every import of
those packages, then imports each module; a module that needs one at its top level fails here, before an image built
without the package would fail on its first start. `model_server/` holds the programs that run one model each in a Python of
their own; they are imported the same way, since their packages are loaded when the model is first used.

The check is shown to be able to fail: a folder holding a module that imports a blocked package is run through the same
probe, and the probe must name that module."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support.harness import check

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "tests" / "support" / "blocked_import_probe.py"

# Every package a model needs, in the program's host requirements or a dependency of one of them. A package the base
# requirements need too (PyAV comes with Manim) is not here; neither is `onnxruntime`: the program cuts photos out
# in-process with it (image_cutout_service.py), so the image installs it and it is allowed.
BLOCKED = (
    "torch", "torchaudio", "torchvision", "transformers", "diffusers", "accelerate", "safetensors", "sdnq", "gguf",
    "timm", "kornia", "huggingface_hub", "kokoro_onnx", "piper", "faster_whisper", "ctranslate2",
    "pocket_tts_turkish", "pocket_tts", "tiny_voca", "dizione", "chatterbox", "mflux", "mlx", "rtmlib", "langchain_ollama",
    "langchain_anthropic", "ollama", "anthropic", "ideogram4",
)


def _module_names(root: Path, package: str = "") -> list[str]:
    """The dotted names of every module under `root`, each prefixed with `package`."""

    names = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).with_suffix("")
        if "__pycache__" in path.parts or "tests" in relative.parts:
            continue
        parts = list(relative.parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if not parts:
            continue
        names.append(".".join(([package] if package else []) + parts))

    return names


def _probe(paths: list[Path], modules: list[str]) -> dict:
    """Run the probe in a fresh Python (`-I`: no user site, no environment path) and give its answer."""

    request = json.dumps({"blocked": list(BLOCKED), "paths": [str(p) for p in paths], "modules": modules})
    done = subprocess.run([sys.executable, "-I", str(PROBE)], input=request, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        return {"blocked_import_raises": False, "failed": {"probe": done.stderr[-400:]}, "leaked": []}

    return json.loads(done.stdout.strip().splitlines()[-1])


def test_every_module_of_the_program_imports_with_the_model_packages_missing():
    src, studio_server = ROOT / "src", ROOT / "studio" / "server"
    modules = _module_names(src) + _module_names(studio_server) + _module_names(ROOT / "model_server", "model_server")
    answer = _probe([src, studio_server, ROOT], modules)

    check("the probe refuses a blocked package", answer["blocked_import_raises"])
    check("the probe imports a good number of modules", len(modules) > 200, str(len(modules)))
    check("every module imports with the model packages blocked", answer["failed"] == {}, json.dumps(answer["failed"], indent=1))
    check("no model package was loaded by any import", answer["leaked"] == [], str(answer["leaked"]))


def test_the_probe_names_a_module_that_needs_a_model_package_at_its_top_level():
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "needs_torch.py").write_text("import torch\n", encoding="utf-8")
        (Path(folder) / "needs_nothing.py").write_text("import json\n", encoding="utf-8")
        answer = _probe([Path(folder)], ["needs_torch", "needs_nothing"])

    check("the module importing a blocked package is named", "needs_torch" in answer["failed"], str(answer))
    check("the module importing nothing blocked is not named", "needs_nothing" not in answer["failed"], str(answer))
