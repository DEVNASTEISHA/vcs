#### SYNOPSIS

```synopsis
git hash-object [-t <type>] [-w] [--path=<file> | --no-filter]
				[-- stdin [--literally]] [--] <file>...
git hash-object [-t <type>] [-w] --stdin-paths [--no-filters]
```

---
#### DESCRIPTION

Computes the `object-ID` value for an `object` with specified `type` with the contents of the underlying file (which ~~can~~ (unlike the original Git) can't be outside of the work tree).
It also optionally writes the resulting `object` into the `object-database`, or reports its `object-ID` to its standard output. When `<type>` is not specified, it defaults to `blob`.

---
#### OPTIONS

- `-t <type>`
  Specify the type of object to be created (default: "`blob`"). Possible values are `commit`, `tree`, `blob`, and `tag`.
  > *(devnasteisha)*: My thoughts are that `commit`, `blob`, and `tree` are necessary to be supported earlier, but ==implementation is necessary== even though garbage are allowed. So far, I haven't seen anything about `tag` type, which means it's (highly likely) not important, at least not yet.
- `-w`
  Actually write the object into the `object-database`.
  > *(devnasteisha)*: ==I'm planning on implemnting this==. It's because adding `-w` implies that we can also not write into the `object-database` (by omitting this option), something similar to `dry-run`ing. It's because love cheap flexiblities.
- `--stdin`
  Read the `object` from standard input instead of from a file.
  > *(devnasteisha)*: ==I'm planning on developing this==. For the same as `-w`.
- `stdin-paths`
  Read file names from the standard input, one per line, instead of from the command-line.
  > *(devnasteisha)*: ==I'm planning on implementing this option== too, again for the same reason.
- `--path`
  > *(devnasteisha)*: This option ==won't be implemented==, it's so out of the picture that I decided to not to bring the description!
- `--no-filters`
   Hash the contents **as is**, ignoring any input filter that would have been chosen by the attributes mechanism, including the end-of-line conversion. If the file is read from standard input then this is always implied, unless the --path option is given.
  > *(devnasteisha)*: This options **seems important, BUT, we don't have `attributes mechanism` to worry about!**, so ==it won't be implement==.
  >  But one thing, ==🟡It's important to hash the contents **as is**, will do thist==.
- `--literally`
  > *(devnasteisha)*: ==Won't be implemented, however garbage is allowed==.