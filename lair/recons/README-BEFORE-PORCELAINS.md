https://github.com/copilot/share/083d5394-0124-8c23-9011-6e0280b36841

This is a shared conversation between me (nasteisha) and copilot before implementing `vcs-checkout-index`.

The discussion is about thin development of porcelain commands. I aim to design them thinly and wrap-only over the available plumbing commands. I was asking whether the current infrastructures are sufficient.

As expected, copilot denied and explicitly mentioned that even though thin, wrap-only implementation for `add` and `commit` may be possible, but it's not possible for `restore` and `reset`.

Copilot urged me to develop a new set of shared APIs—not new plumbing commands—that allow thin and wrap-only design for `reset` and `restore`.

It emphasized on worktree related operations, to make the worktree operations **that aren't covered by the plumbing commands** seamless for the consumer porcelain commands.

nasteisha
Sun Dec 6 2026
