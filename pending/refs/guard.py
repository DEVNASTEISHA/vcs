"""
class Guard(Protocol):
    def check(self, current: str | None) -> None
        # compares `current` (the oid currently stored in refs/heads/main,
        # or None if unborn) against this guard's requirement.
        # returns None on success, raises RefGuardMismatchError on failure.

@dataclass(frozen=True)
class NoGuard:
    def check(self, current: str | None) -> None
        # accepts anything.

@dataclass(frozen=True)
class RequireAbsent:
    def check(self, current: str | None) -> None
        # accepts if current is None   (branch file does not exist)
        # raises otherwise: "expected ref to be unborn, got <current>"

@dataclass(frozen=True)
class RequireOid:
    oid: str
    def check(self, current: str | None) -> None
        # accepts if current == self.oid
        # raises otherwise: "expected <self.oid>, got <current | 'nothing'>"
"""


from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from errors.errors import RefGuardMismatchError


class Guard(Protocol):
    def check(self, ref: str, current: str | None) -> None: ...


@dataclass(frozen=True)
class NoGuard:
    """No guard; the update is unconditional."""

    def check(self, ref: str, current: str | None) -> None:
        return


@dataclass(frozen=True)
class RequireAbsent:
    """Require the branch ref to not exist yet (unborn / create-only)."""

    def check(self, ref: str, current: str | None) -> None:
        if current is not None:
            raise RefGuardMismatchError(ref, "absent", current)


@dataclass(frozen=True)
class RequireOid:
    """Require the branch ref to currently be exactly `oid` (compare-and-swap)."""

    oid: str

    def check(self, ref: str, current: str | None) -> None:
        if current != self.oid:
            raise RefGuardMismatchError(ref, self.oid, current)


