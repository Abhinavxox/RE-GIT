#!/bin/sh
# make a conflict and a merge commit with regit then ask real git to show them
# real git can open our .regit folder with --git-dir so it shows what a normal git user would see
HERE=$(cd "$(dirname "$0")/.." && pwd)
rg() { PYTHONPATH="$HERE" python3 -m regit "$@"; }
g() { git --git-dir=.regit --work-tree=. -c core.pager=cat "$@"; }
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=demo GIT_AUTHOR_EMAIL=demo@example.com GIT_COMMITTER_NAME=demo GIT_COMMITTER_EMAIL=demo@example.com
W=$(mktemp -d); cd "$W"; rg init >/dev/null
mkdir -p .regit/info; printf '.regit\n' > .regit/info/exclude   # so real git does not treat .regit as a file
printf 'title\nline a\nline b\nline c\nline d\nend\n' > f.txt
rg add . && rg commit -m "base" >/dev/null
rg branch topic
printf 'title\nline a\nMAIN CHANGE\nline c\nline d\nend\n' > f.txt && printf 'only on main\n' > m.txt
rg add . && rg commit -m "main edits line b" >/dev/null
rg checkout topic >/dev/null
printf 'title\nline a\nTOPIC CHANGE\nline c\nline d\nend by topic\n' > f.txt && printf 'only on topic\n' > t.txt
rg add . && rg commit -m "topic edits line b and the end" >/dev/null
rg checkout main >/dev/null
echo "=== regit merge topic"; rg merge topic
echo; echo "=== the file on disk"; cat f.txt
echo; echo "=== real git status"; g status
echo; echo "=== real git ls-files -u   (stage 1 base  2 ours  3 theirs)"; g ls-files -u
echo; echo "=== real git show :1:f.txt  :2:f.txt  :3:f.txt"; for n in 1 2 3; do echo "-- stage $n"; g show :$n:f.txt; done
echo; echo "=== real git diff   (combined diff while unmerged)"; g diff
echo; echo "=== real git log --merge --oneline"; g log --merge --oneline
echo; echo "=== fix it and commit"
printf 'title\nline a\nBOTH CHANGES\nline c\nline d\nend by topic\n' > f.txt
rg add f.txt && rg commit -m "fix the conflict by hand" >/dev/null
echo "=== real git log --graph --oneline"; g log --graph --oneline
echo; echo "=== real git cat-file -p HEAD   (a merge commit has two parent lines)"; g cat-file -p HEAD
echo; echo "=== real git show HEAD   (merge commit shows a combined diff of the hand fix only)"; g show HEAD
echo; echo "=== real git log --first-parent --oneline"; g log --first-parent --oneline
echo; echo "=== real git log --oneline --merges"; g log --oneline --merges
echo; echo "=== real git show --diff-merges=first-parent HEAD --stat"; g show --diff-merges=first-parent --stat --format=%s HEAD
