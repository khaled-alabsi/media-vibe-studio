"""A command prints every character of its output on a console whose own encoding has no such character (Windows' cp1252)."""

import os
import subprocess
import sys
from pathlib import Path

from support import harness

import cli

SOURCE_FOLDER = Path(cli.__file__).resolve().parent.parent  # the folder `cli` is imported from


def test_the_workflow_prints_a_cross_mark_on_a_cp1252_console():
    child_environment = dict(os.environ)
    child_environment["PYTHONIOENCODING"] = "cp1252"  # the encoding a Windows console gives a child process
    child_environment["PYTHONPATH"] = str(SOURCE_FOLDER)
    printing = subprocess.run([sys.executable, "-c", "import sys, cli; sys.exit(cli.main(['workflow', '--style', 'quotation']))"],
                              env=child_environment,
                              capture_output=True,
                              cwd=SOURCE_FOLDER.parent)
    printed_text = printing.stdout.decode("utf-8", errors="replace")
    harness.check("the workflow command ends without an error", printing.returncode == 0,
                  printing.stderr.decode("utf-8", errors="replace")[-400:])
    harness.check("the cross mark is printed as itself", "\u274c" in printed_text, printed_text[:200])
