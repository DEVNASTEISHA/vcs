#### NAME

`vcs-checkout-index` — Copy files from the index to the working tree.

---
#### SYNOPSIS

```text
vcs checkout-index [-u] [-q] [-a] [-f] [-h] [--prefix=<string>]
					[--stage=<number>|all]
					[--temp]
					[--ignore-skip-worktree-bits]
					[-z] [--stdin]
					[--] [<file>...]
```

---
#### DESCRIPTION

Copies all listed files from the index to the working directory (not overwriting existing files).

---
#### OPTIONS

- **`-u`, `--index`**
  Update stat information for the checked out entries in the index file.
  > ==🔴This is a useless option, that is more or less useless==.
- **`-q`,`--quiet`**
  Be quiet if files exist or are not in the index.
  > ==🟡is useful, this option shall be implemented==.
- **`-f`, `--force`**
  Forces overwrite of existing file.
  > ==🟡This option shall be implemented==.
- **`[<file>...]`**
  Is used for `restore <path>`.
  > ==🟡This has to be supported==.
- **`--stdin`**
  > ==🟡Should be implemented==
- **`-z`**
  The NUL separator with `--stdin`.
  > ==Should be provided as a complimentary option for `--stdin`==.
- **`--prefix=<string>`**
  When creating files, prepend `<string>` (usually a directory including a trailing `/`)
  > ==🟡Cheap useful option, complementing `[<file>...]==.
  
---
