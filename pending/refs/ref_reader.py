"""
class RefReader:
    def __init__(self, head: HEADReader, branch: BranchRefStore) -> None

    def resolve(self, name: str) -> str | None
        # name must be "HEAD" or "refs/heads/main".  Else → ArgParseError.
        #
        # Returns:
        #   - str  (40-hex)   if branch file exists with valid oid
        #   - None            if branch file is absent (unborn branch)
        # Raises:
        #   - ArgParseError       if name is neither accepted string
        #   - RefCorruptError     if .vcs/HEAD is malformed, or
        #                         if .vcs/HEAD's target is not "refs/heads/main", or
        #                         if branch file exists but isn't 40-hex + newline
        #
        # Implementation:
        #   if name == "HEAD":
        #       target = head.read_target()
        #       if target != "refs/heads/main": raise RefCorruptError
        #   return branch.read()
"""

from __future__ import annotations

from errors.errors import ArgParseError, RefCorruptError
from refs.branch_ref_store import BranchRefStore
from refs.head_reader import HEADReader


HEAD_NAME = "HEAD"
MAIN_NAME = "refs/heads/main"
ACCEPTED_REFS = frozenset({HEAD_NAME, MAIN_NAME})


class RefReader:
    """Dereferences a ref name to the oid it currently points at."""

    def __init__(self, head: HEADReader, branch: BranchRefStore) -> None:
        self._head = head
        self._branch = branch

    def resolve(self, name: str) -> str | None:
        if name not in ACCEPTED_REFS:
            raise ArgParseError(f"ref_reader: unsupported ref: {name!r}")
        if name == HEAD_NAME:
            target = self._head.read_target()
            if target != MAIN_NAME:
                raise RefCorruptError(
                    HEAD_NAME,
                    f"ref_reader: target is {target!r}, expected {MAIN_NAME!r}",
                )
        return self._branch.read()
