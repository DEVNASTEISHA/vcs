"""
Writes data (bytes) into a file atomically.
A sibling tempfile is written and then `os.replace`.
"""

# vcs/atomic_write.py
from __future__ import annotations

import os
import tempfile
from pathlib import Path


def atomic_write(path: Path, data: bytes) -> None:
    """Atomically replace `path` with `data`.

    Writes to a sibling tempfile, fsyncs, then os.replace()s into place.
    On any failure the tempfile is unlinked and the exception re-raised.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
