# errors/errors.py
class ArgParseError(Exception):
    """Raised when argv cannot be parsed into a command's Args."""

class ObjectNotFoundError(Exception):
    """Object does not exist in the store, or the oid is malformed."""

class ObjectCorruptError(Exception):
    """Object exists but cannot be  decoded (bad header, size mismatch, ...)."""

    def __init__(self, oid: str, cause: str | Exception) -> None:
        self.oid = oid
        self.cause = cause
        super().__init__(f"corrupt object {oid}: {cause}")

class AmbiguousOidError(Exception):
    """Prefix matches more than one object."""

    def __init__(self, prefix: str, candidates: list[str]) -> None:
        self.prefix = prefix
        self.candidates = candidates
        joined = ", ".join(candidates)
        super().__init__(f"ambiguous object name '{prefix}': candidates are {joined}")

class InvalidOidError(Exception):
    """Object name is not a valid hex prefix for the store to resolve."""

    def __init__(self, name: str, reason: str) -> None:
        self.name = name
        self.reason = reason
        super().__init__(f"invalid object name '{name}': {reason}")

class InvalidCommitSignatureError(Exception):
    """Author or commiter fields (env vars) are malformed."""

class IndexCorruptError(Exception):
    """Index bytes are structurally invalid (magic, version, checksum, truncation)."""
    def __init__(self, cause: str | Exception) -> None:
        self.cause = cause
        super().__init__(f"corrupt index: {cause}")

class IndexEncodeError(Exception):
    """An IndexEntry cannot be serialized (bad path, oid, or mode)."""
    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"cannot encode index entry {path!r}: {reason}")

class IndexNotFoundError(Exception):
    """The index file does not exist (fresh repository)."""
    def __init__(self, path) -> None:
        self.path = path
        super().__init__(f"index not found: {path}")

class IndexInfoParseError(Exception):
    """A --index-info input line is syntactically invalid."""
    def __init__(self, line: str, reason: str) -> None:
        self.line = line
        self.reason = reason
        super().__init__(f"bad --index-info line ({reason}): {line!r}")

class MissingObjectError(Exception):
    """An object referenced by the index is absent from the object store."""
    def __init__(self, oid: str) -> None:
        self.oid = oid
        super().__init__(f"missing object: {oid}")

class PathConflictError(Exception):
    """A path cannot be represented as a tree entry (mode or file/dir clash)."""
    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"path conflict at {path!r}: {reason}")

class RefGuardMismatchError(Exception):
    """update-ref: <old-oid> guard did not match current ref value."""

    def __init__(self, ref: str, expected: str, actual: str | None) -> None:
        self.ref = ref
        self.expected = expected
        self.actual = actual
        actual_s = actual if actual is not None else "absent"
        super().__init__(f"ref {ref}: expected {expected}, got {actual_s}")

class RefCorruptError(Exception):
    """A ref file (HEAD or refs/heads/*) is structurally invalid."""

    def __init__(self, ref: str, reason: str) -> None:
        self.ref = ref
        self.reason = reason
        super().__init__(f"corrupt ref {ref}: {reason}")


class RevisionSyntaxError(Exception):
    """Revision expression could not be parsed."""

    def __init__(self, expr: str, reason: str) -> None:
        self.expr = expr
        self.reason = reason
        super().__init__(f"bad revision {expr!r}: {reason}")


class RevisionResolveError(Exception):
    """Revision expression parsed but could not be resolved."""

    def __init__(self, expr: str, reason: str) -> None:
        self.expr = expr
        self.reason = reason
        super().__init__(f"cannot resolve {expr!r}: {reason}")


class UnsupportedModeError(Exception):
    """Index entry's mode cannot be materialized in the worktree (symlink, gitlink)."""

    def __init__(self, path: str, mode: int) -> None:
        self.path = path
        self.mode = mode
        super().__init__(f"cannot check out {path!r}: unsupported mode 0o{mode:o}")

class NothingToCommitError(Exception):
    """Refused because the staged tree equals HEAD's tree (or the empty tree for unborn HEAD)."""

    def __init__(self, reason: str = "nothing to commit, working tree clean") -> None:
        self.reason = reason
        super().__init__(reason)


class EmptyCommitMessageError(Exception):
    """Refused because the composed commit message was empty after cleanup."""

    def __init__(self, reason: str = "empty commit message") -> None:
        self.reason = reason
        super().__init__(reason)


