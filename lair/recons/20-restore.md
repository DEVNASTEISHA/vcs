#### NAME

`vcs restore` — Restore working tree files

---
#### SYNOPSIS

```text
vcs restore [<options>] [--source=<tree>] [--staged] [--worktree] [--] <pathspec>…
vcs restore [<options>] [--source=<tree>] [--staged] [--worktree] --pathspec-from-file=<file> [--pathspec-file-nul]
```

---
#### DESCRIPTION

Restore specified paths in the working tree with contents from a restore source. If a path is tracked but does not exist in the restore source, it will be removed to match the source. The command can also be used to restore the content in the index with `--staged`, or restore both the working tree and the index with `--staged --worktree`.

By default, the restore sources for working tree and the index are the index and HEAD respectively. `--source` can be used to specify a commit as the restore source.

---
#### OPTIONS
##### ==🔴options that need not be implemented==

| Option | Reason |
|---|---|
| `-p` / `--patch` | Interactive hunk selection; no diff + TUI infrastructure exists. |
| `-U<n>` / `--unified=<n>` | Only meaningful with `-p`. |
| `--inter-hunk-context=<n>` | Only meaningful with `-p`. |
| `--ours` / `--theirs` | Unmerged stage #2/#3; no merging in project. |
| `-m` / `--merge` | Recreate conflicted merge in unmerged paths; no merging. |
| `--conflict=<style>` | Merge conflict markers; no merging. |
| `--ignore-unmerged` | Unmerged entries; no merging. |
| `--ignore-skip-worktree-bits` | Sparse checkout not modeled; `read-tree` already rejects `--no-sparse-checkout`. |
| `--progress` / `--no-progress` | No progress infrastructure anywhere in the project; commands are silent and local. |

---

#### ==🟡🔵options that may or may not be implemented==, check the table

| Option | Infrastructure mapping |
|---|---|
| `-s <tree>` / `--source=<tree>` | Restore from a given tree. Map to `rev-parse <tree>^{tree}` (or `CommitReader.read_commit(...).tree`) → tree oid → `lookup_path` for each path. Default sources: worktree ← index, index ← HEAD. |
| `-W` / `--worktree` | Restore location = worktree. Default when neither `-W` nor `-S` is given. Map to `checkout-index <path> -f` (or `IndexCheckout`). |
| `-S` / `--staged` | Restore location = index. Map to `lookup_path` on source tree → `update-index --index-info` (or `--force-remove` if path absent from source). This **is** the un-add goal. |
| `-S -W` (both) | Restore both index and working tree. Compose `--staged` then `--worktree` (or vice versa; idempotent). `--source` must be specified when both are given. |
| Default (`vcs restore <path>`) | Source = index, location = worktree. Map to `checkout-index <path> -f`. |
| `-q` / `--quiet` | Accept-and-ignore; `checkout-index` and `update-index` are silent on success. Implies `--no-progress`. |
| `--overlay` / `--no-overlay` | **Default is `--no-overlay`.** Tracked files absent from the source tree are removed to match the source. Map to `diff-index --cached <source> --name-status` → `A`-entries → `WorkTreeWriter.remove` (worktree) and/or `update-index --force-remove` (index). `--overlay` disables deletion. |
| `<pathspec>...` | Limits affected paths. Explicit paths only; directory/glob expansion via `ls-files -c` filtering. Map to `vcs/cli_paths.normalize_relative_path` + routing. |
| `--pathspec-from-file=<file>` | Read pathspec from file. Simplified: literal LF-separated lines, no `core.quotePath` quoting. Feeds the same pathspec expansion as positional `<pathspec>...`. |
| `--pathspec-file-nul` | Paired with `--pathspec-from-file`. NUL separator instead of LF. Reuses `vcs/cli_paths.iter_stdin_lines(stdin, nul=True)` for stdin; equivalent `.read().split("\0")` for file. |

---


