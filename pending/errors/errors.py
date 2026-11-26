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


