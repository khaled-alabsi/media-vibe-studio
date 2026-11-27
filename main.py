#!/usr/bin/env python3
# <!-- sync: seed/main v1 -->
"""Entry point.

Adds `src/` to the path and hands off. Everything real lives in the package - this file exists so the
playbook can be run as `python3 main.py ...` without being installed.

How command-line arguments flow:
  sys.exit(main()) calls main(argv=None). Since argv is None, argparse.parse_args() inside main()
  automatically reads from sys.argv[1:], capturing all command-line arguments passed to this script.

What sys.argv[1:] means:
  sys.argv is a list of all command-line arguments: sys.argv[0] is the script name (main.py),
  and sys.argv[1:] is everything after that—the actual arguments. Example: running
  `python3 main.py run --mode fast` gives sys.argv = ['main.py', 'run', '--mode', 'fast'],
  so sys.argv[1:] = ['run', '--mode', 'fast'].

Why sys.exit(main()):
  sys.exit() passes main()'s return value (0 for success, non-zero for error) as the process exit code.
  This allows parent processes and shell scripts to detect success/failure via the exit code.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
