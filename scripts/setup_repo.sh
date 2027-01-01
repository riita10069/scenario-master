#!/usr/bin/env bash
# Configure labels and the main-branch ruleset. Requires `gh auth login` with admin on the repo.
#   scripts/setup_repo.sh [owner/repo]
# Secrets (OPENAI_API_KEY, APP_ID, APP_PRIVATE_KEY) are set by hand; the SF_*_ID variables by agent/deploy.py.
set -euo pipefail
REPO="${1:-riita10069/scenario-master}"

label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }
label scenario-request         1d76db "シナリオ依頼（Steward が受け付け）"
label source:ai_engineer       c5def5 "依頼元: AI エンジニア"
label source:regulation        c5def5 "依頼元: 規制・基準の変更（RegWatch）"
label source:field_issue_ismr  c5def5 "依頼元: 市場不具合・ISMR"
label source:safety_analysis   c5def5 "依頼元: 安全分析"
label source:exploration       c5def5 "依頼元: 探索"
label source:freshness         c5def5 "依頼元: 鮮度点検（定期実行）"
label in-range                 0e8a16 "承認済み論理空間の範囲内（concrete 追加のみ）"
label out-of-range             d93f0b "論理空間の変更を含む"
label needs-safety-approval    b60205 "安全承認者のレビューが必須"
label needs-human              fbca04 "人間の判断が必要（ポリシー違反、または AI が自信なし）"
label new-family               5319e7 "新しいファミリーのベースライン"
label ai-review:pass           0e8a16 "独立 AI 審査（Agents API outcome）: 合格"
label ai-review:needs-revision e99695 "独立 AI 審査（Agents API outcome）: 要修正のまま"

existing=$(gh api "repos/$REPO/rulesets" --jq '.[] | select(.name=="main-protection") | .id')
method=POST; path="repos/$REPO/rulesets"
if [ -n "$existing" ]; then method=PUT; path="repos/$REPO/rulesets/$existing"; fi

# PR + 1 approval + code-owner review + stale dismissal + the `gate` check from GitHub Actions
# (integration 15368). No bypass actors.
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
echo "labels and ruleset main-protection applied to $REPO"
