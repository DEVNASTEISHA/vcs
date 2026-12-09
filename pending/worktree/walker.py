from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Literal

from errors.errors import ArgParseError


EntryKind = Literal["file", "unsupported"]
_EXCLUDED_DIR = ".vcs"


@dataclass(frozen=True)
class WalkEntry:
    """One non-directory entry discovered under the walker root."""
    path: str        # POSIX-relative to root
    kind: EntryKind


class LocalWorkTreeWalker:
    """Enumerate the worktree under a relative prefix.

    Excludes `.vcs/` at any depth. Never traverses symlinked directories
    (emits them as `kind="unsupported"`). Symlinks and other special files
    are classified as `"unsupported"` — the walker does not decide policy,
    consumers do.
    """

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def is_directory(self, under: str) -> bool:
        """True iff `under` resolves to a real directory (not a symlink)."""
        norm = self._normalize_under(under)
        if norm == "":
            return True
        target = self._root / norm
        return target.is_dir() and not target.is_symlink()

    def iter_files(self, under: str = "") -> Iterator[WalkEntry]:
        """Yield every non-directory entry under `root/under`, recursively.

        under="" / "."    → whole worktree
        under="dir"/"dir/"→ recursive under dir
        under="file"      → yields one WalkEntry
        under missing     → yields nothing

        Directories are traversed but not emitted.
        Symlinked directories are emitted once as `kind="unsupported"`; never traversed.

        Raises:
            ArgParseError   `under` is absolute or contains `..` or NUL
        """
        norm = self._normalize_under(under)
        if norm == "":
            yield from self._walk_dir(self._root, "")
            return
        target = self._root / norm
        if not target.exists() and not target.is_symlink():
            return
        if target.is_dir() and not target.is_symlink():
            yield from self._walk_dir(target, norm + "/")
            return
        kind = "file" if target.is_file() and not target.is_symlink() else "unsupported"
        yield WalkEntry(path=norm, kind=kind)

    def _walk_dir(self, dir_: Path, prefix: str) -> Iterator[WalkEntry]:
        try:
            entries = sorted(dir_.iterdir())
        except OSError:
            return
        for entry in entries:
            name = entry.name
            if name == _EXCLUDED_DIR:
                continue
            rel = prefix + name
            if entry.is_symlink():
                yield WalkEntry(path=rel, kind="unsupported")
                continue
            if entry.is_dir():
                yield from self._walk_dir(entry, rel + "/")
                continue
            if not entry.is_file():
                yield WalkEntry(path=rel, kind="unsupported")
                continue
            yield WalkEntry(path=rel, kind="file")

    def _normalize_under(self, under: str) -> str:
        if not under or under in (".", "./"):
            return ""
        if under.startswith("/"):
            raise ArgParseError(f"walker: absolute pathspec not allowed: {under!r}")
        if "\x00" in under:
            raise ArgParseError(f"walker: pathspec contains NUL: {under!r}")
        parts: list[str] = []
        for part in under.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                raise ArgParseError(f"walker: pathspec contains '..': {under!r}")
            parts.append(part)
        return "/".join(parts)


