#!/bin/sh
# the integration manager workflow with regit. the one github and gitlab copy with forks and pull requests
#   official repo  <- manager merges and pushes
#   dana's public copy  <- dana pushes her topic branch here, then asks the manager to pull
HERE=$(cd "$(dirname "$0")/.." && pwd)
rg() { PYTHONPATH="$HERE" python3 -m regit "$@"; }
export GIT_AUTHOR_NAME=demo GIT_AUTHOR_EMAIL=demo@example.com GIT_COMMITTER_NAME=demo GIT_COMMITTER_EMAIL=demo@example.com
W=$(mktemp -d)
echo "# the official repo is a bare repo on a server. here it is just a folder"
rg init --bare "$W/official.git" >/dev/null
mkdir "$W/manager" && cd "$W/manager" && rg init >/dev/null && rg remote add origin "$W/official.git"
printf 'v1\n' > app.txt && rg add . && rg commit -m "first release" && rg push origin main
echo; echo "# dana forks. a fork is just a clone that lives on a public place"
rg clone "$W/official.git" "$W/dana-local" >/dev/null
rg init --bare "$W/dana-public.git" >/dev/null
cd "$W/dana-local" && rg remote add myfork "$W/dana-public.git"
rg checkout -b feature-x >/dev/null
printf 'v1\nfeature x\n' > app.txt && rg add . && rg commit -m "add feature x"
rg push myfork feature-x
echo; echo "# dana asks the manager to pull. that is the pull request"
echo "# the manager adds dana as a remote then fetches and looks before merging"
cd "$W/manager" && rg remote add dana "$W/dana-public.git" && rg fetch dana
rg log --oneline dana/feature-x
rg merge dana/feature-x
rg push origin main
echo; echo "# the graph of the official repo"
rg graph
