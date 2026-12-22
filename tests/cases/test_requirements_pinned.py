"""Every Python package of every requirements file is installed at one version, so a machine set up later gets the code
that was tested."""

import re

import config
from support import harness

# `name==version`, or a package taken from an archive of one commit (its address holds the commit's 40 letters)
PINNED = re.compile(r"^(?:[A-Za-z0-9._\-\[\]]+==[A-Za-z0-9.+!_\-]+|[A-Za-z0-9._\-]+ @ https://\S+[0-9a-f]{40}\.tar\.gz)(?:\s*;.*)?$")


def test_every_package_of_every_requirements_file_has_an_exact_version():
    # Defect: google-auth-oauthlib and google-api-python-client had no version and kernels only a lowest one, so two
    # machines set up on two days could run different code.
    path_list = [config.PLAYBOOK_ROOT / "requirements.txt", *sorted((config.PLAYBOOK_ROOT / "requirements").glob("*.txt"))]
    harness.check("the requirements files are found", len(path_list) >= 3, str(path_list))
    for path in path_list:
        line_list = [line.split("#", 1)[0].strip() for line in path.read_text(encoding="utf-8").splitlines()]
        loose = [line for line in line_list if line and not line.startswith("-") and not PINNED.match(line)]
        harness.check(f"{path.name} names an exact version for every package", not loose, f"no exact version: {loose}")
