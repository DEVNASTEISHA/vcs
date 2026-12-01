"""
class RefWriter:
    def __init__(self, reader: RefReader, branch: BranchRefStore) -> None

    def update(self, name: str, new_oid: str, guard: Guard) -> None
        # current = reader.resolve(name)        # ArgParseError / RefCorruptError propagate
        # guard.check(current)                  # RefGuardMismatchError propagates
        # branch.write(new_oid)                 # OSError propagates

    def delete(self, name: str, guard: Guard) -> None
        # current = reader.resolve(name)
        # guard.check(current)
        # branch.delete()   # returns bool; we ignore, no consumer needs it here
"""


from __future__ import annotations

from refs.branch_ref_store import BranchRefStore
from refs.guard import Guard
from refs.ref_reader import RefReader


class RefWriter:
    """Guarded update/delete of a single ref."""

    def __init__(self, reader: RefReader, branch: BranchRefStore) -> None:
        self._reader = reader
        self._branch = branch

    def update(self, name: str, new_oid: str, guard: Guard) -> None:
        current = self._reader.resolve(name)
        guard.check(name, current)
        self._branch.write(new_oid)

    def delete(self, name: str, guard: Guard) -> None:
        current = self._reader.resolve(name)
        guard.check(name, current)
        self._branch.delete()


