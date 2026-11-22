#### SYNOPSIS

```SYNOPSIS
git commit-tree <tree> [(-p <parent>)...]
git commit-tree [(-p <parent>)...] [-S[<keyid>]] [(-m <message>)...]
			 [(-F <file>)...] <tree>
```

---
#### DESCRIPTION

Creates a new commit object based on the provided tree object and emits the new commit object id on `stdout`. The log message is read from the standard input, unless -m or -F options are given.

The `-m` option can be given any number of times, in any order. The commit log message will be composed in the order in which the options are given.

A `vcs commit object` may have only one parent. Initial (`root`) commits have no parents.

While a tree represents a particular directory state of a working directory, a commit represents that state in "time", and explains how to get there.

Normally a commit would identify a new "HEAD" state, and while Git doesn’t care where you save the note about that state, in practice we tend to just write the result to the file that is pointed at by .git/HEAD, so that we can always see what the last committed state was.

---
#### OPTIONS
`<tree>`
- An existing tree object.

`-p <parent>`
- Each -p indicates the id of a parent commit object.

`-m <message>`
- A paragraph in the commit log message. This can be given more than once and each `<message>` becomes its own paragraph.

`-F <file>`
- ==Won't be implemented==.

`-S[<keyid>]`, `--gpg-sign[=<keyid>]`, `--no-gpg-sign`
- ==Won't be implemented==.

---
#### COMMIT INFORMATION
 A commit encapsulates:
- all parent object ids
- author name, email and date
- committer name and email and the commit time.

A commit comment is read from `stdin`. If a `changelog` entry is not provided via "`<`" redirection, git commit-tree will just wait for one to be entered and terminated with `^D`.

---
#### DATE FORMATS
 The `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` environment variables support the following date formats:

**Git internal format**
- It is `<unix-timestamp> <time-zone-offset>`, where `<unix-timestamp>` is the number of seconds since the UNIX epoch. `<time-zone-offset>` is a positive or negative offset from UTC. For example CET (which is 1 hour ahead of UTC) is `+0100`.
- It is safer to prepend the `<unix-timestamp>` with @ (e.g., @0 +0000), which forces Git to interpret it as a raw timestamp. This is required for values less than 100,000,000 (which have fewer than 9 digits) to avoid confusion with other date formats like YYYYMMDD.

RFC 2822
- The standard date format as described by RFC 2822, for example `Thu, 07 Apr 2005 22:13:13 +0200`.

**ISO 8601**
- Time and date specified by the ISO 8601 standard, for example `2005-04-07T22:13:13`. The parser accepts a space instead of the `T` character as well. Fractional parts of a second will be ignored, for example `2005-04-07T22:13:13.019` will be treated as `2005-04-07T22:13:13`.

> **Note**
> In addition, the date part is accepted in the following formats: `YYYY.MM.DD`, `MM/DD/YYYY` and `DD.MM.YYYY`.
