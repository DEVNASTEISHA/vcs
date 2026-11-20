NAME
git-cat-file - Provide contents or details of repository objects

SYNOPSIS
```synopsis
git cat-file <type> <object>
git cat-file (-e | -p | -t | -s) <object>
git cat-file (--textconv | --filters)
		  [<rev>:<path|tree-ish> | --path=<path|tree-ish> <rev>]
git cat-file (--batch | --batch-check | --batch-command) [--batch-all-objects]
		  [--buffer] [--follow-symlinks] [--unordered]
		  [--textconv | --filters] [-Z]
```

#### DESCRIPTION

Output the contents or other properties such as size, type or delta information of one or more objects.

This command can operate in two modes, depending on whether an option from the --batch family is specified.

In non-batch mode, the command provides information on an object named on the command line.

In batch mode, arguments are read from standard input.

---
From the whole `git cat` command, I am planning on developing only the `vcs cat-file <type> <object>` and `vcs cat-file (-e | -p | -t | -s) <object>` only. The rest sound unnecessary.

The options to be implemented:
`-t`,
`-s`,
`-e`, **Note**: All successful exits have 0 signal, while all unsuccessful exits have 1 signal.
`-p` **Note**: Only if this is easy and isn't difficult.
