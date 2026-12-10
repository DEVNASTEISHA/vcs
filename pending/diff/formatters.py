"""
ABSTRACTION

DiffFormatter (Protocol):
    format(records: list[DiffRecord], out: TextIO) -> None

QuietFormatter()
RawFormatter(terminator: str = "\\n")
NameOnlyFormatter(terminator: str = "\\n")
NameStatusFormatter(terminator: str = "\\n")
PatchFormatter(left_content: ContentSource, right_content: ContentSource, context_lines: int = 3)

DESCRIPTION

Pluggable output renderers for `DiffRecord` lists (OCP). New output
formats (e.g. `--stat` or `--numstat`) can be added as new formatters
without modifying the diff engine or any diff command.
"""

# diff/formatters.py
from __future__ import annotations

import difflib
from typing import Protocol, TextIO

from diff.engine import ContentSource, DiffRecord, ZERO_OID
from object.tree_codec import TREE_MODE


class DiffFormatter(Protocol):
    def format(self, records: list[DiffRecord], out: TextIO) -> None: ...


class QuietFormatter:
    def format(self, records: list[DiffRecord], out: TextIO) -> None:
        return


class RawFormatter:
    def __init__(self, terminator: str = "\n") -> None:
        self._term = terminator

    def format(self, records: list[DiffRecord], out: TextIO) -> None:
        for rec in records:
            old_mode = rec.old_entry.mode if rec.old_entry is not None else 0
            new_mode = rec.new_entry.mode if rec.new_entry is not None else 0
            old_oid = rec.old_entry.display_oid if rec.old_entry is not None else ZERO_OID
            new_oid = rec.new_entry.display_oid if rec.new_entry is not None else ZERO_OID
            out.write(
                f":{old_mode:06o} {new_mode:06o} {old_oid} {new_oid} "
                f"{rec.status}\t{rec.path}{self._term}"
            )


class NameOnlyFormatter:
    def __init__(self, terminator: str = "\n") -> None:
        self._term = terminator

    def format(self, records: list[DiffRecord], out: TextIO) -> None:
        for rec in records:
            out.write(f"{rec.path}{self._term}")


class NameStatusFormatter:
    def __init__(self, terminator: str = "\n") -> None:
        self._term = terminator

    def format(self, records: list[DiffRecord], out: TextIO) -> None:
        for rec in records:
            out.write(f"{rec.status}\t{rec.path}{self._term}")


class PatchFormatter:
    def __init__(
        self,
        left_content: ContentSource,
        right_content: ContentSource,
        context_lines: int = 3,
    ) -> None:
        self._left = left_content
        self._right = right_content
        self._context = context_lines

    def format(self, records: list[DiffRecord], out: TextIO) -> None:
        for rec in records:
            self._format_one(rec, out)

    def _format_one(self, rec: DiffRecord, out: TextIO) -> None:
        old = rec.old_entry
        new = rec.new_entry

        if (old is not None and old.mode == TREE_MODE) or (
            new is not None and new.mode == TREE_MODE
        ):
            return

        out.write(f"diff --git a/{rec.path} b/{rec.path}\n")

        if rec.status == "A" and new is not None:
            out.write(f"new file mode {new.mode:06o}\n")
        elif rec.status == "D" and old is not None:
            out.write(f"deleted file mode {old.mode:06o}\n")
        elif rec.status == "M" and old is not None and new is not None and old.mode != new.mode:
            out.write(f"old mode {old.mode:06o}\n")
            out.write(f"new mode {new.mode:06o}\n")

        old_bytes = self._left.read_bytes(old) if old is not None else b""
        new_bytes = self._right.read_bytes(new) if new is not None else b""

        if rec.status == "M" and old_bytes == new_bytes:
            return

        old_short = (old.display_oid if old is not None else ZERO_OID)[:7]
        new_short = (new.display_oid if new is not None else ZERO_OID)[:7]
        if rec.status == "M" and old is not None and new is not None and old.mode == new.mode:
            out.write(f"index {old_short}..{new_short} {new.mode:06o}\n")
        else:
            out.write(f"index {old_short}..{new_short}\n")

        from_label = "/dev/null" if old is None else f"a/{rec.path}"
        to_label = "/dev/null" if new is None else f"b/{rec.path}"

        if _is_binary(old_bytes) or _is_binary(new_bytes):
            out.write(f"Binary files {from_label} and {to_label} differ\n")
            return

        old_lines = old_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
        new_lines = new_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)

        diff_lines = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=from_label,
            tofile=to_label,
            n=self._context,
        )
        for line in diff_lines:
            if line.endswith("\n"):
                out.write(line)
            else:
                out.write(line + "\n\\ No newline at end of file\n")


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8000]
