#### NAME

`vcs-diff-files` — Compares files in the working tree and the index.

---
#### SYNOPSIS

```synopsis
vcs diff-files [-p | -u | --patch] [--raw] [--name-only] [--name-status]
               [-U<n> | --unified=<n>] [--quiet] [--exit-code] [-z]
               [--] [<path>...]
```

---
#### DESCRIPTION

Compares the index (staged state) against the current working tree on disk. Reports files that were modified in content/mode or deleted from the working tree since they were last staged. Untracked files (present in the worktree but absent from the index) are **not** reported by `diff-files` (that is the job of `ls-files --others`).

By default (standard Git plumbing behavior), outputs `--raw` format:
`:<old-mode> <new-mode> <old-oid> <new-oid> <status>\t<path>`
where `<new-oid>` is `0000000000000000000000000000000000000000` for unstaged working-tree files (matching Git) or computed/read on demand for patch output.

> ==🟠Technical Note==: `diff-files`, `diff-index`, and `diff-tree` all perform the same core operation — comparing two path-indexed snapshots (left vs. right) and rendering the resulting change records. They will share a single diff engine and pluggable formatter layer (SRP/OCP/DIP), differing only in which snapshot sources are compared.

> **Related to `diff` and `status`**
> - `vcs diff` (no `--cached`) builds directly on `diff-files -p`.
> - `vcs status` uses `diff-files` (raw/name-status) to detect unstaged modifications and deletions.

---
#### OPTIONS

- **`--raw`**
  Generate the diff in raw plumbing format (default when no format flag is given).
  > ==🟡Will be implemented==. Standard plumbing output, easy for `status` or scripts to consume.

- **`-p`, `-u`, `--patch`**
  Generate line-by-line unified diff patches (with `--- a/<path>`, `+++ b/<path>`, `@@ ... @@`, `-`/`+` lines).
  > ==🟡Will be implemented==. Essential for `vcs diff`.

- **`--name-only`**
  Show only names of changed files.
  > ==🟡Will be implemented==. Trivial formatter over the same diff records.

- **`--name-status`**
  Show only names and status letters (`M`, `D`, etc.) of changed files.
  > ==🟡Will be implemented==. Very clean summary format and handy for `status`.

- **`--exit-code`**
  Make the program exit with status `1` if there were differences and `0` means no differences.
  > ==🟡Will be implemented==. Standard plumbing contract for programmatic checks.

- **`--quiet`**
  Disable all output of the program. Implies `--exit-code`.
  > ==🟡Will be implemented==. Fast dirty-check for scripts and `status`.

- **`-z`**
  Use NUL line termination for `--raw`, `--name-only`, and `--name-status` outputs.
  > ==🟡Will be implemented==. Cheap formatting toggle, consistent with other plumbing commands.

- **`-U<n>`, `--unified=<n>`**
  Generate diffs with `<n>` lines of context instead of the default 3.
  > ==🟣Might implement==. Trivial parameter to pass to the unified diff formatter.

- **`<path>...`**
  Limit diff output to specific files or directory prefixes.
  > ==🟡Will be implemented==. Core usability feature for both `diff-files` and `diff`.

- **`-M` (renames), `-C` (copies), `-B` (break rewrites)**
  Detect renamed, copied, or completely rewritten files.
  > ==🔴Won't be implemented==. Adds high algorithmic complexity with little value for MVP.

- **`-c`, `--cc` (combined diffs), `--base`, `--ours`, `--theirs`**
  Merge-conflict diff modes.
  > ==🔴Won't be implemented==. No branching or merging in this VCS.

- **`--color`, `--word-diff`, `--stat`, `--numstat`, `--submodule`, `-S`/`-G`**
  Rich presentation, word-level diffs, submodule diffs, and pickaxe search.
  > ==🔴Won't be implemented==. Out of scope for plumbing MVP (can be added later as new formatters thanks to OCP).
