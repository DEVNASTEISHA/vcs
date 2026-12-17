#### NAME

`vcs-diff` — Show changes between commits, commit and working tree, etc.

---
#### SYNOPSIS

```text
vcs diff [--cached | --staged] [-p | -u | --patch] [--raw]
         [--name-only] [--name-status] [-U<n> | --unified=<n>]
         [--quiet] [--exit-code] [-z]
         [<revision> [<revision>]] [--] [<path>...]
```

---
#### DESCRIPTION

Shows changes between the working tree, index, and commits in unified patch format (`-p`) by default.

- `vcs diff [--] [<path>...]`: changes in the working tree not yet staged (Index vs. Worktree) → delegates to `diff-files`.
- `vcs diff --cached [<commit>] [--] [<path>...]`: staged changes relative to `<commit>` (default `HEAD`, or empty tree if unborn) → delegates to `diff-index --cached`.
- `vcs diff <commit> [--] [<path>...]`: changes in the working tree since `<commit>` → delegates to `diff-index`.
- `vcs diff <commit1> <commit2> [--] [<path>...]`: changes between two commits/trees → delegates to `diff-tree -r`.

---
#### OPTIONS

##### ==🔴Options that need not be implemented==

| Option | Reason |
| --- | --- |
| `-M` (renames), `-C` (copies), `-B` (rewrites) | Rename/copy detection not modeled in shared diff engine. |
| `--color`, `--word-diff`, `--stat`, `--numstat`, `--dirstat` | Extra visual/summary formatters out of scope for MVP (extensible via OCP `DiffFormatter`). |
| `--no-index` | Comparing arbitrary files outside a `.vcs` repo is out of scope. |
| `<rev1>...<rev2>` (symmetric three-dot diff) | Requires merge-base computation; no branching/merging exists. |
| `-w`, `-b`, `--ignore-space-change`, `--submodule` | Whitespace heuristics and submodules not modeled. |

---

##### ==🟡Options that have to be implemented==

| Option | Infrastructure mapping |
| --- | --- |
| Default (patch mode `-p` / `-u` / `--patch`) | Porcelain sets `DiffOutputOptions(format_mode="patch")` by default and delegates to `diff-files` / `diff-index` / `diff-tree`. |
| `--cached` / `--staged` | Routes to `diff-index --cached <rev>` (and handles unborn `HEAD` by diffing an empty snapshot against the index). |
| `<revision>` / `<rev1> <rev2>` + `<path>...` | Uses `RevisionResolver` to distinguish revisions from pathspecs before `--`, then dispatches to `diff-index` or `diff-tree -r`. |
| `--raw`, `--name-only`, `--name-status`, `-U<n>`, `--quiet`, `--exit-code`, `-z` | Handled directly by shared `diff/cli.py` and OCP `diff/formatters.py`. |

---

##### ==🟣Options that may be implemented or not==

| Option | Gap |
| --- | --- |
| `--check` (whitespace error checks) | Low value for MVP; can be implemented as a dedicated `DiffFormatter`. |
