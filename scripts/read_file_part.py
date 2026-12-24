"""Runs on the machine that holds a file: writes the file's bytes to the output from a given byte on, or prints its size.
`scripts/remote_file.py` starts it over SSH, so a video can be uploaded from another machine without a copy on this one.

Usage: python read_file_part.py <file> size
       python read_file_part.py <file> <first byte, counted from 0>"""

import shutil
import sys
from pathlib import Path

COPY_BYTES = 1_000_000                                        # the file is never held whole in memory


def main(file_path: Path,
         wanted: str) -> None:
    """Write the file from the byte `wanted` on, or print its size when `wanted` is "size"."""

    if wanted == "size":
        print(file_path.stat().st_size)
        return
    with file_path.open("rb") as opened_file:
        opened_file.seek(int(wanted))
        try:
            shutil.copyfileobj(opened_file, sys.stdout.buffer, COPY_BYTES)
            sys.stdout.buffer.flush()
        except OSError:                                       # the reader has what it needs and closed the connection
            sys.stderr.close()                                # nothing is left to tell anyone


if __name__ == "__main__":
    main(file_path=Path(sys.argv[1]), wanted=sys.argv[2])
