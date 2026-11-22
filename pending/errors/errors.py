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


