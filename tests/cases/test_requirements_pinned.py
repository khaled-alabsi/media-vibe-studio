"""Every Python package the program installs has one version, so a machine set up later gets the code that was tested."""

import re

import config
from support import harness

PINNED = re.compile(r"^[A-Za-z0-9._\-\[\]]+==[A-Za-z0-9.+!_\-]+(?:\s*;.*)?$")                     # `name==version`


def test_every_package_of_the_requirements_file_has_an_exact_version():
    # Defect: google-auth-oauthlib and google-api-python-client had no version, so two machines set up on two days could
    # run different code.
    # Fix: each package has its exact version, and a line without one is refused here.
    text = (config.PLAYBOOK_ROOT / "requirements.txt").read_text(encoding="utf-8")
    package_list = [line.split("#", 1)[0].strip() for line in text.splitlines() if line.split("#", 1)[0].strip()]
    harness.check("the file lists the program's packages", len(package_list) > 10, str(package_list))
    loose_list = [package for package in package_list if not PINNED.match(package)]
    harness.check("every package has an exact version", not loose_list, f"no exact version: {loose_list}")
