#!/bin/sh
# a small story with two people and a shared repo. run it from anywhere  sh demo.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
rg() { PYTHONPATH="$HERE" python3 -m regit "$@"; }
W=$(mktemp -d)
export GIT_AUTHOR_NAME=demo GIT_AUTHOR_EMAIL=demo@example.com GIT_COMMITTER_NAME=demo GIT_COMMITTER_EMAIL=demo@example.com
rg init --bare "$W/hub.git" >/dev/null
mkdir "$W/alice" && cd "$W/alice" && rg init >/dev/null && rg remote add origin "$W/hub.git"
printf 'l1\nl2\nl3\nl4\n' > notes.txt && rg add . && rg commit -m "alice starts notes"
rg push origin main
rg clone "$W/hub.git" "$W/bob" >/dev/null
printf 'ALICE\nl2\nl3\nl4\n' > notes.txt && rg add . && rg commit -m "alice edits the top" && rg push
cd "$W/bob" && printf 'l1\nl2\nl3\nBOB\n' > notes.txt && rg add . && rg commit -m "bob edits the bottom"
echo "--- bob push is refused because he is behind"
rg push || true
echo "--- bob pulls. both moved so git makes a merge commit"
rg pull && rg push
echo "--- the graph"
rg graph
echo "--- files"
cat notes.txt
