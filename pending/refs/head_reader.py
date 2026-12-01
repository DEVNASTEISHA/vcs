"""
class HEADReader(Protocol):
    def read_target(self) -> str
        # Reads .vcs/HEAD, asserts body matches "ref: <target>\n",
        # returns <target> (e.g. "refs/heads/main").
        # raises RefCorruptError on: missing file, wrong prefix, empty target, NUL.

class DiskHEADReader:
    def __init__(self, vcs_dir: Path) -> None
"""

from __future__ import annotations

from pathlib import Path

from errors.errors import RefCorruptError


_HEAD_FILE = "HEAD"
_REF_PREFIX = "ref: "


class HEADReader:
    """Read-only accessor for `.vcs/HEAD`. Parses the `ref: <target>` line."""

    def __init__(self, vcs_dir: Path) -> None:
        self._path = Path(vcs_dir) / _HEAD_FILE

    def read_target(self) -> str:
        try:
            raw = self._path.read_bytes()
        except FileNotFoundError:
            raise RefCorruptError("HEAD", "file missing") from None
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            raise RefCorruptError("HEAD", f"not UTF-8: {e}") from e
        if not text.startswith(_REF_PREFIX):
            raise RefCorruptError("HEAD", f"not symbolic (got {text!r})")
        body = text[len(_REF_PREFIX):]
        if body.endswith("\n"):
            body = body[:-1]
        if not body:
            raise RefCorruptError("HEAD", "target empty")
        if "\x00" in body:
            raise RefCorruptError("HEAD", "target contains NUL")
        return body # returns a 40-hex characters oid as the current HEAD


