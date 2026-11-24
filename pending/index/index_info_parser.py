"""
ABSTRACTION

Event =
  | UpsertEvent(mode: int, oid: str, path: str)    # complete entry to add/replace
  | DeleteEvent(path: str)                         # path to remove

parse_line(line: str) -> Event
    raises IndexInfoParseError(line, reason) on malformed input


DESCRIPTION

`index_info_parser` is the string that turns one `--index-info` line into one `Event`,
+ or refuses it with `IndexInfoParseError`.

This file only decides whether a line is well-formed and what it means. Accepted formats are:
-`mode SP type SP oid TAB path` -> `UpsertEvent`
    + when match happens, then entry is upserted.
- `mode SP oid SP stage TAB path` -> `DeleteEvent`; the oid is validated but otherwise ignored,
    + when mathc happens, the entry is removed.
"""


# index/index_info_parser.py
from __future__ import annotations

from dataclasses import dataclass

from errors.errors import IndexInfoParseError


@dataclass(frozen=True)
class UpsertEvent:
    mode: int
    oid: str
    path: str


@dataclass(frozen=True)
class DeleteEvent:
    path: str


Event = UpsertEvent | DeleteEvent


_BLOB_MODES    = frozenset({0o100644, 0o100755, 0o120000})
_GITLINK_MODE  = 0o040000
_VALID_MODES   = _BLOB_MODES | {_GITLINK_MODE}


def parse_line(line: str) -> Event:
    tab = line.find("\t")
    if tab < 0:
        raise IndexInfoParseError(line, "missing TAB separator before path")
    header, path = line[:tab], line[tab + 1:]
    _validate_path(line, path)

    fields = header.split(" ")
    if "" in fields:
        raise IndexInfoParseError(line, "empty field in header (check spacing)")

    if len(fields) == 2:
        mode_str, oid = fields
        if mode_str != "0":
            raise IndexInfoParseError(
                line, "two-field form must be a removal (mode=0)"
            )
        _validate_oid(line, oid)
        return DeleteEvent(path)

    if len(fields) == 3:
        mode_str, type_str, oid = fields
        mode = _parse_mode(line, mode_str)
        _validate_oid(line, oid)
        _validate_type(line, mode, type_str)
        return UpsertEvent(mode=mode, oid=oid, path=path)

    raise IndexInfoParseError(
        line, f"expected 2 or 3 header fields, got {len(fields)}"
    )


# ---- validators ------------------------------------------------------------

def _parse_mode(line: str, s: str) -> int:
    if not s or any(c not in "01234567" for c in s):
        raise IndexInfoParseError(line, f"mode not octal: {s!r}")
    mode = int(s, 8)
    if mode not in _VALID_MODES:
        raise IndexInfoParseError(
            line, f"unsupported mode: {s} (parsed as 0o{mode:o})"
        )
    return mode


def _validate_oid(line: str, s: str) -> None:
    if len(s) != 40 or any(c not in "0123456789abcdef" for c in s):
        raise IndexInfoParseError(
            line, f"oid must be 40 lowercase hex chars: {s!r}"
        )


def _validate_type(line: str, mode: int, type_str: str) -> None:
    if mode in _BLOB_MODES:
        if type_str != "blob":
            raise IndexInfoParseError(
                line,
                f"mode 0o{mode:o} requires type 'blob', got {type_str!r}",
            )
    elif mode == _GITLINK_MODE:
        if type_str != "commit":
            raise IndexInfoParseError(
                line,
                f"mode 0o{mode:o} requires type 'commit', got {type_str!r}",
            )


def _validate_path(line: str, path: str) -> None:
    if not path:
        raise IndexInfoParseError(line, "empty path")
    if "\x00" in path:
        raise IndexInfoParseError(line, "path contains NUL")
    if path.startswith("/"):
        raise IndexInfoParseError(line, "path must be relative (leading '/')")


