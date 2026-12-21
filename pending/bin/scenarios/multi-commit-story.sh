#!/usr/bin/env bash
# multi-commit-story.sh — full narrative walk through the four porcelains
#                         (add, commit, reset, restore) + rev-list/cat-file
#
# The arc:
#   C1  init + three files          (bootstrap)
#   C2  add a.txt change            (add + commit)
#   C3  commit -- a.txt             (--only commit; b stays staged)
#   C4  fix b.txt                   (restore --staged + add + commit)
#   C4_TYPO  typo'd message         (superseded)
#   C4  rewritten message           (reset --soft + commit)
#   C5_EXP  experimental c.txt      (discarded)
#   C5_EXP --discarded-->  C4       (reset --hard)
#
# Usage: cd pending/  &&  bash bin/multi-commit-story.sh
# Pauses between steps — press Enter to continue.

set +u +e +H

if [ ! -x "./bin/vcs" ]; then
    echo "error: run from pending/ (cwd: $(pwd))" >&2
    return 1 2>/dev/null || exit 1
fi

(
set -euo pipefail
set +H

PROJECT_ROOT="$(pwd)"
VCS="$PROJECT_ROOT/bin/vcs"
WORKDIR="$PROJECT_ROOT/tmp/script-multi-commit-story"

rm -rf "$WORKDIR"
mkdir -p "$WORKDIR"
cd "$WORKDIR"

step() {
    echo
    echo "════════════════════════════════════════════════════════════════"
    printf '  STEP %s/%s — %s\n' "$1" "$2" "$3"
    echo "════════════════════════════════════════════════════════════════"
}

note() { printf '  %s\n' "$@"; }

pause() {
    echo
    printf '  press Enter to continue... '
    read -r _ < /dev/tty || true
    echo
}

show_state() {
    local head head_tree idx_tree
    head=$("$VCS" rev-parse HEAD 2>/dev/null || echo "(unborn)")
    head_tree=$("$VCS" rev-parse 'HEAD^{tree}' 2>/dev/null || echo "(none)")
    idx_tree=$("$VCS" write-tree 2>/dev/null || echo "(none)")
    note "  HEAD         ${head:0:12}"
    note "  HEAD^{tree}  ${head_tree:0:12}"
    note "  write-tree   ${idx_tree:0:12}    (the index's tree)"
    if [ "$head_tree" = "$idx_tree" ]; then
        note "  index vs HEAD:  MATCH"
    else
        note "  index vs HEAD:  DIFFER (staged changes)"
    fi
    note "  worktree:"
    for f in a.txt b.txt c.txt; do
        if [ -f "$f" ]; then
            note "    $f = '$(cat "$f")'"
        else
            note "    $f = (missing)"
        fi
    done
}

get_msg() {
    "$VCS" cat-file -p "$1" | sed -n '/^$/,$p' | tail -n +2 | head -1
}

# ========================================================================
step 1 18 "setup — init + three files + first commit C1"
"$VCS" init
echo "a-v1" > a.txt
echo "b-v1" > b.txt
echo "c-v1" > c.txt
"$VCS" add a.txt b.txt c.txt
C1=$("$VCS" commit -m "c1: initial library")
note ""
note "→ C1 = ${C1:0:12}...  (HEAD)"
note ""
show_state
pause

# ========================================================================
step 2 18 "catch a mistake — bad edit to a.txt, restore it"
note "what: make a bad edit in the worktree, then restore from the index"
echo "a-BAD" > a.txt
note ""
note "after 'echo a-BAD > a.txt':  worktree a.txt is now 'a-BAD'"
note "                              index still has a-v1"
note ""
note "cmd:  vcs restore a.txt"
"$VCS" restore a.txt
note ""
note "→ worktree a.txt is back to a-v1 — index and HEAD never moved"
show_state
note ""
note "→ restore = worktree ← index. The mistake was never staged."
pause

# ========================================================================
step 3 18 "ship the change — a.txt to a-v2, add, commit C2"
echo "a-v2" > a.txt
"$VCS" add a.txt
C2=$("$VCS" commit -m "c2: add a-v2 feature")
note ""
note "→ C2 = ${C2:0:12}...  (parent = C1: ${C1:0:12}...)"
note ""
show_state
pause

# ========================================================================
step 4 18 "prepare the --only demo — stage b-v2, leave a-v3 unstaged"
note "cmd:  echo 'b-v2' > b.txt; vcs add b.txt"
echo "b-v2" > b.txt
"$VCS" add b.txt
note "cmd:  echo 'a-v3' > a.txt          (NOT added)"
echo "a-v3" > a.txt
note ""
show_state
note ""
note "→ index:    a-v2, b-v2 (staged), c-v1"
note "→ worktree: a-v3 (unstaged), b-v2, c-v1"
note "→ HEAD:     a-v2, b-v1, c-v1"
pause

# ========================================================================
step 5 18 "commit -- a.txt — the --only commit → C3"
note "what: commit -- a.txt builds the tree from"
note "        HEAD's tree  +  worktree a.txt content"
note "        (NOT from the index — that's the --only promise)"
note ""
note "what will be in the commit:"
note "  a.txt → a-v3   (worktree, matched by pathspec)"
note "  b.txt → b-v1   (HEAD, unmatched)"
note "  c.txt → c-v1   (HEAD, unmatched)"
note ""
note "the staged b-v2 will be IGNORED for this commit"
note ""
note "cmd:  vcs commit -m 'c3: a-v3 only' -- a.txt"
C3=$("$VCS" commit -m "c3: a-v3 only" -- a.txt)
note ""
note "→ C3 = ${C3:0:12}...  (parent = C2: ${C2:0:12}...)"
note ""
show_state
note ""
note "→ HEAD's tree: { a-v3, b-v1, c-v1 }"
note "→ INDEX:      { a-v3, b-v2, c-v1 }"
note "→ b-v2 was NOT committed, but IS still staged"
pause

# ========================================================================
step 6 18 "verify — the --only promise held"
note "compare HEAD's b.txt vs the INDEX's b.txt:"
HEAD_B=$("$VCS" rev-parse 'HEAD:b.txt')
IDX_TREE=$("$VCS" write-tree)
IDX_B=$("$VCS" rev-parse "${IDX_TREE}:b.txt")
note "  HEAD:b.txt  = ${HEAD_B:0:12}"
note "  index:b.txt = ${IDX_B:0:12}"
if [ "$HEAD_B" != "$IDX_B" ]; then
    note "  ✓ DIFFERENT — b.txt is STAGED but not committed"
    note "    (this is exactly the --only promise)"
else
    note "  ✗ same (unexpected — --only should have skipped b.txt)"
fi
note ""
note "compare HEAD's a.txt vs the INDEX's a.txt:"
HEAD_A=$("$VCS" rev-parse 'HEAD:a.txt')
IDX_A=$("$VCS" rev-parse "${IDX_TREE}:a.txt")
note "  HEAD:a.txt  = ${HEAD_A:0:12}"
note "  index:a.txt = ${IDX_A:0:12}"
if [ "$HEAD_A" = "$IDX_A" ]; then
    note "  ✓ SAME — a.txt was committed and staged"
fi
pause

# ========================================================================
step 7 18 "stage a draft b.txt — then realize it's wrong"
note "what: try a draft of b-v3, add it, then regret it"
echo "b-v3-DRAFT" > b.txt
"$VCS" add b.txt
note ""
note "→ index b.txt = b-v3-DRAFT (staged), worktree b.txt = b-v3-DRAFT"
show_state
pause

# ========================================================================
step 8 18 "restore --staged b.txt — undo the staging"
note "what: bring the index entry for b.txt back to HEAD's value"
note "cmd:  vcs restore --staged b.txt"
"$VCS" restore --staged b.txt
note ""
note "→ index b.txt = HEAD's b.txt = b-v1"
note "→ worktree b.txt = b-v3-DRAFT (restore --staged did NOT touch it)"
show_state
note ""
note "→ restore --staged reverted the INDEX only."
note "  worktree still has the draft content — clean that up next."
pause

# ========================================================================
step 9 18 "fix the worktree — overwrite b.txt to b-v3, add it"
note "cmd:  echo 'b-v3' > b.txt; vcs add b.txt"
echo "b-v3" > b.txt
"$VCS" add b.txt
note ""
show_state
note ""
note "→ index: { a-v3, b-v3, c-v1 }"
note "→ worktree: { a-v3, b-v3, c-v1 }"
note "→ HEAD (C3) still has b-v1 → index differs from HEAD on b.txt"
pause

# ========================================================================
step 10 18 "commit with a typo'd message → C4_TYPO"
note "cmd:  vcs commit -m 'c4: add b-v3 FEETURE'"
C4_TYPO=$("$VCS" commit -m "c4: add b-v3 FEETURE")
note ""
note "→ C4_TYPO = ${C4_TYPO:0:12}...  (parent = C3: ${C3:0:12}...)"
note ""
note "message 'c4: add b-v3 FEETURE' has a typo — we will fix it next."
note ""
note "cmd:  vcs cat-file -p $C4_TYPO"
"$VCS" cat-file -p "$C4_TYPO" | sed 's/^/      /'
pause

# ========================================================================
step 11 18 "reset --soft HEAD~1 — move HEAD back, keep everything else"
note "what: HEAD moves back to C3. Index and worktree untouched."
note "cmd:  vcs reset --soft HEAD~1"
"$VCS" reset --soft HEAD~1
note ""
show_state
note ""
note "→ HEAD  = C3 (tree { a-v3, b-v1, c-v1 })"
note "→ INDEX = { a-v3, b-v3, c-v1 }   (unchanged by soft)"
note "→ WORKTREE = { a-v3, b-v3, c-v1 } (unchanged)"
note ""
note "→ index DIFFERS from HEAD (b.txt: index b-v3 vs HEAD b-v1)"
note "  that's the setup commit needs — the index carries C4_TYPO's tree."
pause

# ========================================================================
step 12 18 "commit with the fixed message → C4"
note "what: recommit from the same index — same tree, fixed message"
note "cmd:  vcs commit -m 'c4: add b-v3 feature'"
C4=$("$VCS" commit -m "c4: add b-v3 feature")
note ""
note "→ C4 = ${C4:0:12}...  (parent = C3: ${C3:0:12}...)"
note ""
note "C4's tree  ==  C4_TYPO's tree?"
T_TYPO=$("$VCS" rev-parse "${C4_TYPO}^{tree}")
T_FIXED=$("$VCS" rev-parse "${C4}^{tree}")
if [ "$T_TYPO" = "$T_FIXED" ]; then
    note "  ✓ SAME tree:  ${T_TYPO:0:12}"
fi
note ""
note "C4's parent  ==  C4_TYPO's parent?"
P_TYPO=$("$VCS" rev-parse "${C4_TYPO}~1")
P_FIXED=$("$VCS" rev-parse "${C4}~1")
if [ "$P_TYPO" = "$P_FIXED" ]; then
    note "  ✓ SAME parent: ${P_TYPO:0:12}  (= C3)"
fi
note ""
note "C4's oid  ==  C4_TYPO's oid?"
if [ "$C4" != "$C4_TYPO" ]; then
    note "  ✓ DIFFERENT — only the message differed"
    note "    C4_TYPO = ${C4_TYPO:0:12}..."
    note "    C4      = ${C4:0:12}..."
fi
pause

# ========================================================================
step 13 18 "verify — the typo commit is unreachable but still exists"
note "cmd:  vcs rev-list HEAD   (does it show C4_TYPO?)"
if "$VCS" rev-list HEAD | grep -q "$C4_TYPO"; then
    note "  ✗ C4_TYPO is STILL in HEAD's history (unexpected)"
else
    note "  ✓ C4_TYPO is NOT in HEAD's history"
fi
note ""
note "cmd:  vcs cat-file -e $C4_TYPO   (is it still in objects/?)"
if "$VCS" cat-file -e "$C4_TYPO" 2>/dev/null; then
    note "  ✓ C4_TYPO exists in .vcs/objects/ — unreachable but readable"
fi
note ""
note "→ object store retains unreachable commits forever; rev-list walks"
note "  only from HEAD, so unreachable objects are invisible to history queries."
pause

# ========================================================================
step 14 18 "discard experiment — modify c.txt, add, commit C5_EXP"
note "what: try an experimental change to c.txt"
echo "c-v2" > c.txt
"$VCS" add c.txt
C5_EXP=$("$VCS" commit -m "c5: experiment")
note ""
note "→ C5_EXP = ${C5_EXP:0:12}...  (parent = C4: ${C4:0:12}...)"
note ""
show_state
pause

# ========================================================================
step 15 18 "reset --hard HEAD~1 — discard the experiment"
note "cmd:  vcs reset --hard HEAD~1"
"$VCS" reset --hard HEAD~1
note ""
note "→ HEAD back to C4"
note "→ index rebuilt from C4's tree"
note "→ worktree c.txt overwritten back to c-v1 (c-v2 is gone)"
note ""
show_state
pause

# ========================================================================
step 16 18 "final history — rev-list HEAD"
note "cmd:  vcs rev-list HEAD"
"$VCS" rev-list HEAD | sed 's/^/      /'
note ""
note "expected:  C4, C3, C2, C1  (4 commits)"
note ""
note "note:  C4_TYPO and C5_EXP still exist in .vcs/objects/ but are unreachable"
note "       (no gc — they remain until you delete object files manually)"
note ""
note "cmd:  vcs rev-list --reverse HEAD"
"$VCS" rev-list --reverse HEAD | sed 's/^/      /'
note ""
note "→ oldest first — reading order for the tour"
pause

# ========================================================================
step 17 18 "cat-file -p each commit — read the story"
note "walking the chain oldest → newest:"
echo
for OID in $("$VCS" rev-list --reverse HEAD); do
    PARENT=$("$VCS" cat-file -p "$OID" | awk '/^parent /{print $2; exit}')
    if [ -z "$PARENT" ]; then
        PARENT_SHOW="(root)"
    else
        PARENT_SHOW="${PARENT:0:12}"
    fi
    MSG=$(get_msg "$OID")
    note "─── ${OID:0:12}   parent: ${PARENT_SHOW}"
    note "      ${MSG}"
done
note ""
note "→ four commits; each parent points to the previous one"
note "→ the message is the commit summary at each step"
pause

# ========================================================================
step 18 18 "summary — the story, end to end"
note ""
note "  THE REACHABLE CHAIN:"
note ""
note "    C1  ${C1:0:12}   $(get_msg "$C1")"
note "    C2  ${C2:0:12}   $(get_msg "$C2")"
note "    C3  ${C3:0:12}   $(get_msg "$C3")"
note "    C4  ${C4:0:12}   $(get_msg "$C4")"
note ""
note "  UNREACHABLE (still in .vcs/objects/ but not in HEAD's history):"
note ""
note "    C4_TYPO  ${C4_TYPO:0:12}   (superseded by C4)"
note "    C5_EXP   ${C5_EXP:0:12}   (discarded by reset --hard)"
note ""
note "  THE NARRATIVE — which command did what:"
note ""
note "    step 3   add + commit           →  C2   (add a-v2 feature)"
note "    step 5   commit -- a.txt        →  C3   (--only: only a.txt in commit)"
note "    step 8   restore --staged b     →  index b.txt back to HEAD"
note "    step 9   add b.txt (fixed)      →  index b-v3"
note "    step 11  reset --soft HEAD~1    →  HEAD back, index kept"
note "    step 12  commit (fixed message) →  C4   (rewrote message)"
note "    step 15  reset --hard HEAD~1    →  discard experiment, back to C4"
note ""
note "  FINAL STATE:"
show_state
note ""
note "repo left in:  $WORKDIR"
echo
)

