"""The container image installs every program the code starts.

Defect: a video made in the container refused every diagram scene with "Graphviz `dot` is not installed", since the
Containerfile's system packages had no graphviz; a run reset there would also fail, since the slim base has no `ps`.
Fix: the Containerfile installs graphviz and procps, and this test names every program `src/` starts or looks up."""

from __future__ import annotations

import re
from pathlib import Path

from support.harness import check


def _find_program_root() -> Path:
    """The folder that holds the Containerfile and the program's `src/`."""

    folder = Path(__file__).resolve().parent
    while not (folder / "Containerfile").is_file():
        folder = folder.parent

    return folder


ROOT = _find_program_root()

# The system package of the image that brings each program the code starts on Linux.
PACKAGE_BY_PROGRAM = {
    "dot": "graphviz",
    "ffmpeg": "ffmpeg",
    "ffprobe": "ffmpeg",
    "ps": "procps",
}

# Programs the code starts only on macOS: it checks for them first and says what is missing.
MACOS_ONLY_PROGRAMS = {"caffeinate", "sandbox-exec"}

_STARTED_PROGRAM = re.compile(r'(?:subprocess\.(?:run|Popen|check_output|check_call)|create_subprocess_exec)'
                              r'\(\s*\[?\s*"([A-Za-z0-9_.-]+)"')
_LOOKED_UP_PROGRAM = re.compile(r'shutil\.which\(\s*"([A-Za-z0-9_.-]+)"\s*\)')
_APT_INSTALL = re.compile(r"apt-get install -y --no-install-recommends(.*?)&&", re.DOTALL)
_COPIED_PROGRAM = re.compile(r"^COPY --from=\S+ \S+ /usr/local/bin/([A-Za-z0-9_.-]+)\s*$", re.MULTILINE)


def _find_programs(source_text: str) -> set[str]:
    """The names of the programs a source text starts or looks up."""

    started_set = set(_STARTED_PROGRAM.findall(source_text))
    looked_up_set = set(_LOOKED_UP_PROGRAM.findall(source_text))

    return started_set | looked_up_set


def _find_installed_packages(containerfile_text: str) -> set[str]:
    """The system packages the Containerfile's `apt-get install` lines name."""

    package_set = set()
    for package_words in _APT_INSTALL.findall(containerfile_text):
        package_set |= {word for word in package_words.replace("\\", " ").split() if word}

    return package_set


def _find_copied_programs(containerfile_text: str) -> set[str]:
    """The programs the Containerfile copies out of another image, such as node."""

    return set(_COPIED_PROGRAM.findall(containerfile_text))


def _find_missing_programs(programs: set[str],
                           installed_packages: set[str],
                           copied_programs: set[str]) -> list[str]:
    """Each program the image cannot run, with why."""

    missing_list = []
    for program in sorted(programs - MACOS_ONLY_PROGRAMS - copied_programs):
        package = PACKAGE_BY_PROGRAM.get(program)
        if package is None:
            missing_list.append(f"{program}: no package named for it in this test")
        elif package not in installed_packages:
            missing_list.append(f"{program}: the Containerfile does not install {package}")

    return missing_list


def test_the_container_image_installs_every_program_the_code_starts_defect():
    source_text = "\n".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / "src").rglob("*.py")))
    programs = _find_programs(source_text=source_text)
    containerfile_text = (ROOT / "Containerfile").read_text(encoding="utf-8")
    installed_packages = _find_installed_packages(containerfile_text=containerfile_text)
    copied_programs = _find_copied_programs(containerfile_text=containerfile_text)
    missing_list = _find_missing_programs(programs=programs,
                                          installed_packages=installed_packages,
                                          copied_programs=copied_programs)
    check("the code starts dot, ffmpeg and ps", {"dot", "ffmpeg", "ps"} <= programs, str(sorted(programs)))
    check("every program the code starts is installed in the image", missing_list == [], "; ".join(missing_list))


def test_a_program_the_image_lacks_is_named():
    source_text = 'subprocess.run(["dot", "-Tsvg"])\nsubprocess.run(["sox", "in.wav"])\nshutil.which("caffeinate")'
    programs = _find_programs(source_text=source_text)
    missing_list = _find_missing_programs(programs=programs,
                                          installed_packages={"ffmpeg"},
                                          copied_programs=set())
    check("a missing package and an unknown program are both named, a macOS-only one is not",
          missing_list == ["dot: the Containerfile does not install graphviz", "sox: no package named for it in this test"],
          str(missing_list))


def test_a_program_copied_from_another_image_counts_as_installed_defect():
    # Defect: node was called missing, since the Containerfile copies it from the node image and installs no package for it.
    # Fix: a program the Containerfile copies into /usr/local/bin counts as there; a copied folder does not.
    containerfile_text = ("COPY --from=node /usr/local/bin/node /usr/local/bin/node\n"
                          "COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules\n")
    copied_programs = _find_copied_programs(containerfile_text=containerfile_text)
    missing_list = _find_missing_programs(programs={"node", "sox"},
                                          installed_packages=set(),
                                          copied_programs=copied_programs)
    check("only the copied program is read", copied_programs == {"node"}, str(copied_programs))
    check("node is there and sox is still named", missing_list == ["sox: no package named for it in this test"], str(missing_list))
