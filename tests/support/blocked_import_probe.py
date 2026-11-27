"""Run in a fresh Python by `test_no_model_packages`: refuse every import of the named packages, then import every module
named, and print which ones failed and with what.

Input on stdin, one JSON object: `blocked` (package names), `paths` (folders put on `sys.path`) and `modules` (dotted
names to import). Output on stdout, one JSON object: `blocked_import_raises` (whether `import <first blocked name>`
raised ImportError, the check that the blocker works) and `failed` (module name -> the error text of each module whose
import raised)."""

from __future__ import annotations

import importlib
import importlib.abc
import json
import sys


class BlockedPackages(importlib.abc.MetaPathFinder):
    """Raises ImportError for a blocked package and for everything inside it."""

    def __init__(self, blocked: set[str]):
        self.blocked = blocked

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in self.blocked:
            raise ImportError(f"{fullname} is blocked: the program must start without it")

        return None


def main() -> None:
    request = json.load(sys.stdin)
    blocked = set(request["blocked"])
    sys.path[:0] = request["paths"]
    sys.meta_path.insert(0, BlockedPackages(blocked))
    for name in list(sys.modules):                        # a package already loaded is no longer refused: drop it
        if name.split(".")[0] in blocked:
            del sys.modules[name]

    try:
        importlib.import_module(sorted(blocked)[0])
        blocked_import_raises = False
    except ImportError:
        blocked_import_raises = True

    failed = {}
    for module in request["modules"]:
        try:
            importlib.import_module(module)
        except BaseException as error:                    # a module that exits or crashes on import is a failure as well
            failed[module] = f"{error.__class__.__name__}: {error}"

    leaked = sorted(name for name in sys.modules if name.split(".")[0] in blocked)
    print(json.dumps({"blocked_import_raises": blocked_import_raises, "failed": failed, "leaked": leaked}))


if __name__ == "__main__":
    main()
