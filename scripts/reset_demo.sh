#!/usr/bin/env bash
# Restore library/, coverage/ and evidence/ on main to a baseline tag with a normal commit (history kept),
# then close open factory PRs and scenario-request issues. Per-request releases are kept unless
# DELETE_RELEASES=1 (new requests get new REQ numbers, so tags never collide; past releases stay linkable).
# Used before re-recording the demo. The ruleset blocks direct pushes, so it is disabled for the push
# and re-enabled right after (also on failure).
#   scripts/reset_demo.sh [owner/repo]     env BASELINE_TAG (default sf-baseline-v2), DELETE_RELEASES (default 0)
set -euo pipefail
REPO="${1:-riita10069/scenario-master}"
TAG="${BASELINE_TAG:-sf-baseline-v2}"
DATA=(library coverage evidence)
cd "$(dirname "$0")/.."

git fetch -q origin --tags
git checkout -q main && git pull -q --ff-only origin main
git rm -rq --ignore-unmatch "${DATA[@]}"
git checkout "$TAG" -- "${DATA[@]}"
if git diff --cached --quiet; then echo "already at $TAG"; else git commit -qm "demo: reset ${DATA[*]} to $TAG"; fi

for pr in $(gh pr list --repo "$REPO" --state open --json number,headRefName --jq '.[] | select(.headRefName | startswith("factory/")) | .number'); do
  gh pr close "$pr" --repo "$REPO" --delete-branch --comment "デモのリセット"
done
for n in $(gh issue list --repo "$REPO" --state open --label scenario-request --json number --jq '.[].number'); do
  gh issue close "$n" --repo "$REPO" --comment "デモのリセット"
done
if [ "${DELETE_RELEASES:-0}" = 1 ]; then
  for tag in $(gh release list --repo "$REPO" --limit 200 --json tagName --jq '.[] | select(.tagName | startswith("scenarios-REQ-")) | .tagName'); do
    gh release delete "$tag" --repo "$REPO" --cleanup-tag --yes
  done
fi

rs=$(gh api "repos/$REPO/rulesets" --jq '.[] | select(.name=="main-protection") | .id')
trap 'gh api -X PUT "repos/$REPO/rulesets/$rs" -f enforcement=active --silent' EXIT
gh api -X PUT "repos/$REPO/rulesets/$rs" -f enforcement=disabled --silent
git push -q origin main
echo "main reset to $TAG content: $(git rev-parse --short HEAD)"
