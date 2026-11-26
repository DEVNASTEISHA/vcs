#### NAME

`vcs-write-tree` — Create a tree object from the current index.

---
#### SYNOPSIS

```SYNOPSIS
vcs write-tree [--missing-ok] [--prefix=<prefix>/]
```

---
#### DESCRIPTION

Creates a tree object using the current index. The name of the new tree object is printed to standard output.

Conceptually, `vcs write-tree`; `sync()`s the current index contents into a set of tree files. In order to have that match what is actually in your directory right now, you need to have done a `vcs update-index` phase before you did the `vcs write-tree`.

---
#### OPTIONS

- **`--missing-ok`**
  Normally `vcs write-tree` ensures that the objects referenced by the directory exist in the object database. This option disables this check.
  > ==🔴This option won't be implemented==.
- **`--prefix=<prefix>`**
  Writes a tree that represents a subdirectory `<prefix>`. This can be used to write the tree object for a subproject that is in the named subdirectory.
  > ==🔴This option too, won't be implemented==.

---
#### Technical Notes

1. `vcs write-tree` on empty `index` is supported under the "`write-tree` is now willing to write empty tree" principle.
   > ==🟠This enables empty initial commits==.