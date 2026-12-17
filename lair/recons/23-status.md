#### NAME

`vcs-status` — Show the working tree status.

---
#### SYNOPSIS

```text
vcs status [-s | --short] [--porcelain] [-b | --branch] [-z]
           [-u[<mode>] | --untracked-files[=<mode>]] [--] [<pathspec>...]
```

---
#### DESCRIPTION

Displays paths that have differences between the index file and the current `HEAD` commit (staged changes), paths that have differences between the working tree and the index file (unstaged changes), and paths in the working tree that are not tracked by `vcs` (untracked files).

> **Composition over plumbing**
> Directly composes the four plumbing commands listed in `lair/goals.md`:
> 1. `update-index --refresh` (when index exists) to sync stat metadata.
> 2. `diff-index --cached --name-status HEAD` (or `ls-files --cached` on unborn `HEAD`) for staged changes.
> 3. `diff-files --name-status` for unstaged modifications and deletions.
> 4. `ls-files --others` for untracked files.

---
#### OPTIONS

##### ==🔴Options that need not be implemented==

| Option | Reason |
| --- | --- |
| `--ignored` | No `.gitignore` engine exists in this VCS yet. |
| `--ignore-submodules` | Submodules are not modeled. |
| `--ahead-behind`, `--show-stash` | No remotes, multiple branches, or stash exist. |
| `--renames`, `--no-renames`, `--find-renames` | Rename detection not modeled in the diff engine. |
| `-v` / `--verbose` (inline full diff in status) | Deferred; users can run `vcs diff --cached` directly. |

---

##### ==🟡Options that have to be implemented==

| Option | Infrastructure mapping |
| --- | --- |
| Default long format | `LongStatusFormatter` rendering branch from `HEADReader`, staged (`diff-index --cached` / `ls-files --cached`), unstaged (`diff-files`), and untracked (`ls-files --others`). |
| `-s` / `--short` and `--porcelain` | `ShortStatusFormatter` rendering compact `XY <path>` lines (`A`/`M`/`D`/`??`). |
| `-b` / `--branch` | Shows `## <branch>` (or `## No commits yet on <branch>`) header in short mode. |
| `-u[<mode>]` / `--untracked-files[=<mode>]` | Supports `all`/`normal` (default) and `no` (skips `ls-files --others`). |
| `-z` | NUL-terminated output in short/porcelain format. |
| `<pathspec>...` | Forwarded to `diff-index`, `diff-files`, and `ls-files`. |

---

##### ==🟣Options that may be implemented or not==

| Option | Gap |
| --- | --- |
| `-unormal` directory collapsing | Currently `ls-files --others` emits individual untracked file paths; directory collapsing can be added later as a post-processing filter. |
