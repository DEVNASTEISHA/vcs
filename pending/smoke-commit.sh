#!/usr/bin/env bash
# smoke-commit.sh — manual end-to-end verification of `vcs commit`
# Usage: cd pending/ && bash smoke-commit.sh

set +u +e +H

if [ ! -x "./bin/demo-init" ] || [ ! -x "./bin/vcs" ]; then
    echo "error: run from pending/ (cwd: $(pwd))" >&2
    return 1 2>/dev/null || exit 1
fi

(
set -uo pipefail
set +H

PROJECT_ROOT="$(pwd)"
VCS="$PROJECT_ROOT/bin/vcs"

show_head() {
    local head
    head=$("$VCS" rev-parse HEAD 2>/dev/null) || { echo "    HEAD: (unborn)"; return; }
    echo "    HEAD = $head"
    echo "    header:"
    "$VCS" cat-file -p "$head" | awk 'BEGIN{p=0} /^$/{p=1;next} p==0{print "      "$0}' || true
    echo "    message:"
    "$VCS" cat-file -p "$head" | awk 'BEGIN{p=0} /^$/{p=1;next} p' | sed 's/^/      | /'
}

echo "=== reset demo repo ==="
./bin/demo-init || { echo "demo-init failed; aborting" >&2; exit 1; }
cd tmp/demo || { echo "cd tmp/demo failed; aborting" >&2; exit 1; }
source .env

echo; echo "=== 1. commit on empty repo (expect error) ==="
"$VCS" commit -m "initial" < /dev/null
echo "    exit=$? (expect 1)"

echo; echo "=== 2. add + commit (first commit, unborn HEAD) ==="
echo "hello" > a.txt
"$VCS" add a.txt
"$VCS" commit -m "initial commit" < /dev/null
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 3. commit with nothing to commit (expect error) ==="
"$VCS" commit -m "no-op" < /dev/null
echo "    exit=$? (expect 1)"

echo; echo "=== 4. modify + add + commit (parent present) ==="
echo "hello world" > a.txt
"$VCS" add a.txt
"$VCS" commit -m "update a.txt" < /dev/null
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 5. multiple -m produces multi-paragraph message ==="
echo "more" > b.txt
"$VCS" add b.txt
"$VCS" commit -m "add b" -m "extra notes" < /dev/null
echo "    exit=$?"
show_head

echo; echo "=== 6. commit --allow-empty with no changes ==="
"$VCS" commit --allow-empty -m "empty marker" < /dev/null
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 7. empty message rejected ==="
echo "c" > c.txt
"$VCS" add c.txt
"$VCS" commit -m "" < /dev/null
echo "    exit=$? (expect 1)"

echo; echo "=== 8. --allow-empty-message allows empty ==="
"$VCS" commit --allow-empty-message -m "" < /dev/null
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 9. message from stdin ==="
echo "d" > d.txt
"$VCS" add d.txt
printf 'from stdin\n' | "$VCS" commit
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 10. -q no-op (still commits) ==="
echo "e" > e.txt
"$VCS" add e.txt
"$VCS" commit -q -m "quiet commit" < /dev/null
echo "    exit=$? (expect 0)"
show_head

echo; echo "=== 11. strip cleanup removes '#' lines ==="
echo "f" > f.txt
"$VCS" add f.txt
printf '# this should disappear\nreal message\n\n\n# more comment\n' | "$VCS" commit
echo "    exit=$?"
"$VCS" cat-file -p HEAD | awk 'BEGIN{p=0} /^$/{p=1;next} p' | sed 's/^/    | /'

echo; echo "=== 12. error cases (expect exit=1) ==="
"$VCS" commit --amend                      ; echo "    exit=$?  (--amend)"
"$VCS" commit -a -m x                      ; echo "    exit=$?  (-a)"
"$VCS" commit --dry-run                    ; echo "    exit=$?  (--dry-run)"
"$VCS" commit -F /tmp/msg                  ; echo "    exit=$?  (-F)"
"$VCS" commit somepath                     ; echo "    exit=$?  (pathspec)"
"$VCS" commit -C HEAD                      ; echo "    exit=$?  (-C)"

echo; echo "=== 13. history chain via rev-list ==="
"$VCS" rev-list HEAD | head -8 | sed 's/^/    /'

echo; echo "=== smoke complete ==="
)

