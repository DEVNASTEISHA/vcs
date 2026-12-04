Ensure you're branching from the last valid implementation branch not the main branch. In the end of the project merge the final branch with main.

> This ensures a clean branching mechanism.

**DO WRITE THE RECONS IN THE MAIN BRANCH**.

**BRANCH ONLY FOR ONE COMMAND AT A TIME**. Be it plumbing or porcelain.

Summarizing branching:

```summary
you wanna recon?
> do it on origin/main

you wanna develop a plumbing command?
> git switch -c plumbing/command-name
> git merge plumbing-or-porcelain/last-command-implmented

you wanna develop a porcelain command?
> git switch -c porcelain/command-name
> git merge plumbing-or-pocelain/last-command-implemented
```

if you and your colleague have both branched from the same `plumbing-or-pocelain/last-command-implemented` and have now diverged, make sure to merge branches. Though this merging is ambiguous since `when to merge`, and `which branch to merge` aren't specified. ==🟢This matters should be resolved when dealt with==.