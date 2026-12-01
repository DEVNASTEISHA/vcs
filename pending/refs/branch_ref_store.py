"""
class BranchRefStore(Protocol):
    def read(self) -> str | None
        # Returns current oid, or None if unborn (file missing).
        # raises RefCorruptError if file exists but body isn't 40-hex + "\n".

    def write(self, oid: str) -> None
        # Atomic write of f"{oid}\n" to .vcs/refs/heads/main. Creates parent dirs.

    def delete(self) -> bool
        # Remove .vcs/refs/heads/main. True if it existed, False otherwise
"""

from __future__ import annotations

from pathlib import Path

from errors.errors import RefCorruptError
from vcs.atomic_write import atomic_write


_DEFAULT_BRANCH = "main"


class BranchRefStore:
    """Read/write/delete for one branch's ref file under `refs/heads/`."""

    def __init__(self, vcs_dir: Path, branch: str = _DEFAULT_BRANCH) -> None:
        self._branch = branch
        self._path = Path(vcs_dir) / "refs" / "heads" / branch

    def read(self) -> str | None:
        try:
            raw = self._path.read_bytes()
        except FileNotFoundError:
            return None
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError as e:
            raise RefCorruptError(
                f"refs/heads/{self._branch}", f"not ASCII: {e}"
            ) from e
        oid = text.rstrip("\n")
        if len(oid) != 40 or any(c not in "0123456789abcdef" for c in oid):
            raise RefCorruptError(
                f"refs/heads/{self._branch}", f"body not 40-hex: {oid!r}"
            )
        return oid

    def write(self, oid: str) -> None:
        atomic_write(self._path, (oid + "\n").encode("ascii"))

    def delete(self) -> bool:
        try:
            self._path.unlink()
            return True
        except FileNotFoundError:
            return False


