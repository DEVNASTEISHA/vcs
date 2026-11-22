from __future__ import annotations

import datetime
import os
from dataclasses import dataclass

from errors.errors import InvalidCommitSignatureError


@dataclass(frozen=True)
class Signature:
    name: str
    email: str
    timestamp: str   # "<digits>"
    tz_offset: str   # "+HHMM" or "-HHMM"

    def format(self) -> str:
        return f"{self.name} <{self.email}> {self.timestamp} {self.tz_offset}"


def encode_commit(
    tree: str,
    parents: list[str],
    author: Signature,
    committer: Signature,
    message: bytes,
) -> bytes:
    lines = [f"tree {tree}"]
    lines.extend(f"parent {p}" for p in parents)
    lines.append(f"author {author.format()}")
    lines.append(f"committer {committer.format()}")
    header = "\n".join(lines) + "\n\n"
    return header.encode("utf-8") + message


def load_signature(role: str) -> Signature:
    if role not in ("author", "committer"):
        raise ValueError(f"commit_format: signature load: bad role: {role!r}")

    name = _env_for(role, "NAME") or "unknown"
    email = _env_for(role, "EMAIL") or "unknown@local"

    raw_date = _env_for(role, "DATE")
    if raw_date is not None:
        timestamp, tz_offset = parse_internal_date(raw_date)
    else:
        now = datetime.datetime.now().astimezone()
        timestamp = str(int(now.timestamp()))
        tz_offset = _format_offset(now)

    return Signature(name=name, email=email, timestamp=timestamp, tz_offset=tz_offset)


def parse_internal_date(raw: str) -> tuple[str, str]:
    parts = raw.split()
    if len(parts) != 2:
        raise InvalidCommitSignatureError(
            f"date: expected '<unix-ts> <tz-offset>', got {raw!r}"
        )
    ts, tz = parts
    if ts.startswith("@"):
        ts = ts[1:]
    if not ts.isdigit():
        raise InvalidCommitSignatureError(f"commit_format: date: timestamp not numeric: {ts!r}")
    if len(tz) != 5 or tz[0] not in "+-" or not tz[1:].isdigit():
        raise InvalidCommitSignatureError(f"commit_format: date: bad timezone offset: {tz!r}")
    return ts, tz


def _env_for(role: str, field: str) -> str | None:
    val = os.environ.get(f"VCS_{role.upper()}_{field}")
    if val is not None:
        return val
    return os.environ.get(f"VCS_{role.upper()}_{field}")


def _format_offset(when: datetime.datetime) -> str:
    offset = when.utcoffset()
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    a = abs(minutes)
    return f"{sign}{a // 60:02d}{a % 60:02d}"


