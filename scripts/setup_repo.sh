#!/usr/bin/env bash
# Configure labels and the main-branch ruleset. Requires `gh auth login` with admin on the repo.
set -euo pipefail
REPO="${1:-riita10069/scenario-master-demo}"

label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }
label scenario-request      1d76db "シナリオ依頼（Agent が受け付け）"
label in-range              0e8a16 "承認済み論理空間の範囲内（concrete 追加のみ）"
label out-of-range          d93f0b "論理空間（logical.osc）の変更を含む"
label needs-safety-approval b60205 "安全承認者のレビューが必須"

existing=$(gh api "repos/$REPO/rulesets" --jq '.[] | select(.name=="main-protection") | .id')
method=POST; path="repos/$REPO/rulesets"
if [ -n "$existing" ]; then method=PUT; path="repos/$REPO/rulesets/$existing"; fi

gh api -X "$method" "$path" --input - <<'JSON'
{
  "name": "main-protection",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [],
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 1,
      "require_code_owner_review": true,
      "dismiss_stale_reviews_on_push": true,
      "require_last_push_approval": false,
      "required_review_thread_resolution": false
    }},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": false,
      "required_status_checks": [{"context": "gate", "integration_id": 15368}]
    }}
  ]
}
JSON
echo "ruleset main-protection applied to $REPO"
