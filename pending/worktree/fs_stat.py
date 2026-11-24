"""
FsStat is the raw stat(2) resutl, frozen into a value object.

FsStat has no dependencies, it's the lowest atom unit in the
+ index bucket. Everything else is build above this.

The object carries ten kernel-consumed metadata fields (
- `ctime`,
- `mtime`,
- `dev`,
- `ino`,
- `uid`,
- `gid`,
- `size`,
- `mode`
)
Which is the C defined `struct stat` in Linux.

Nothing is being interpreted, the values are only written, no validation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FsStat:
    """
    Raw result of stat(2) command: kernel-level metadata for one filesystem path
    
    Field names mirror `struct stat`.
    """
    ctime_s:    int     # inode status-change time, seconds
    ctime_ns:   int     # inode status-change time, nanoseconds
    mtime_s:    int     # content-modification time, seconds
    mtime_ns:   int     # content-modification time, nanoseconds
    dev:        int     # filesystem device id
    ino:        int     # inode number
    uid:        int     # owner user id
    gid:        int     # owner group id
    size:       int     # file size in bytes
    mode:       int     # raw st_mode (file type + permission bits)


