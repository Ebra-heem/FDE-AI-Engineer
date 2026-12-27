#!/usr/bin/env bash
# Show one-rule commits, history and undo in a throwaway repository.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
git init -q -b main
git config user.name "Demo Engineer"
git config user.email "demo@example.com"

cp "$here/prompts/support_reply.txt" .
git add . && git commit -qm "Add support reply prompt"

sed -i 's/within 7 days of delivery/within 10 days of delivery/' support_reply.txt
git commit -qam "Allow returns for 10 days (asked by: head of support)"

sed -i 's/at most three short/at most two short/' support_reply.txt
git commit -qam "Shorten replies to two sentences (asked by: brand team)"

echo "== history"
git log --format='%s'
echo "== what the last commit changed"
git show --format= --unified=0 HEAD | sed '1,/^@@/d'
echo "== undo only the return rule"
git revert --no-edit HEAD~1 >/dev/null
grep -E 'return request|at most' support_reply.txt
