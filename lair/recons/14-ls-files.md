#### NAME

`vcs-ls-files` — Show information about files in the index and the working tree.

---
#### SYNOPSIS

```synopsis
vcs ls-files [-c | --cached] [-o | --others] [-s | --stage] [-z]
             [--] [<pathspec>...]
```

---
#### DESCRIPTION

Lists files from the index and/or the working tree depending on the selected flags. When no selection flag is given, it defaults to `--cached` (listing tracked files currently in the index).

Paths are printed as sorted, worktree-relative POSIX paths (one per line by default, or NUL-terminated with `-z`). The internal `.vcs/` directory is always excluded when scanning the working tree.

> **Related to `status`**
> `vcs status` requires `ls-files --others` to report **untracked** files (files present in the working tree that are not present in the index).

---
#### OPTIONS

- **`-c`, `--cached`**
  Show all files cached in the index (default behavior when no selection flag is provided).
  > ==🟡Will be implemented==. Default mode of `ls-files`, directly reads entries from `Index`.

- **`-o`, `--others`**
  Show other (untracked) files in the working tree that are not tracked in the index.
  > ==🟡Will be implemented==. Primary requirement for `vcs status`.

- **`-s`, `--stage`**
  Show staged contents' mode bits, object name (OID), and stage number (`0`) alongside the path (`<mode> <oid> 0\t<path>`).
  > ==🟡Will be implemented==. Trivial to support for cached entries and matches the format referenced in `6-update-index.md` for debugging.

- **`-z`**
  Terminate output lines with `NUL` instead of `LF`.
  > ==🟡Will be implemented==. Simple formatting toggle, consistent with `update-index -z`.

- **`<pathspec>...`**
  Limit output to matching files or directory prefixes in the worktree/index.
  > ==🟡Will be implemented==. Useful for scoping queries and aligns with existing CLI path normalization.

- **`-d`, `--deleted` / `-m`, `--modified`**
  Show deleted or modified tracked files in the working tree.
  > ==🔴Won't be implemented==. Overlaps with `diff-files`; `status` gets modified/deleted tracked files from `diff-files` per `goals.md`.

- **`-i`, `--ignored` / `--exclude*`**
  Filter output using `.gitignore` / exclude rules.
  > ==🔴Won't be implemented== (for MVP). No ignore-pattern engine is modeled yet; `.vcs/` is always excluded unconditionally.

- **`-u`, `--unmerged` / `--killed` / `--resolve-undo`**
  Merge-conflict and advanced index states.
  > ==🔴Won't be implemented==. No branching or merging exists in this VCS.

- **`--recurse-submodules` / `--sparse` / `--eol` / `--format`**
  Submodule, sparse-checkout, line-ending, and custom format features.
  > ==🔴Won't be implemented==. Out of scope for this simplified VCS.
