#!/usr/bin/env bash
# Puts the settings, labels and rules of this project on a GitHub repository. Needs gh and admin rights.
# Usage: tools/setup_repository.sh owner/name
set -euo pipefail
repo=$1
cd "$(dirname "$0")/.."

gh api -X PATCH "repos/$repo" -F has_issues=true -F has_discussions=true -F has_wiki=false -F has_projects=false \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false -F delete_branch_on_merge=true \
  -F allow_auto_merge=true -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY \
  -f description="Check what an AI built against small, exact claims. The checks are ordinary code, not another AI." >/dev/null
gh api -X PUT "repos/$repo/topics" -f 'names[]=testing' -f 'names[]=verification' -f 'names[]=ai-generated-code' \
  -f 'names[]=code-review' -f 'names[]=property-based-testing' -f 'names[]=ai-agents' -f 'names[]=github-actions' \
  -f 'names[]=good-first-issue' >/dev/null
gh api -X PUT "repos/$repo/private-vulnerability-reporting" || echo "Turn on private vulnerability reporting by hand."

while IFS='|' read -r name colour text; do
  gh label create "$name" --repo "$repo" --color "$colour" --description "$text" --force
done <<'LABELS'
ready|0e8a16|Agreed and clear enough to start. Only maintainers add this
from-benchmark|bfd4f2|Found by an outside benchmark. The daily AI work may start it
from-research|bfdadc|Found by research. The daily AI work may start it
new intent|1d76db|A small claim we can't check yet
new pack|5319e7|Several intents about one subject
break a check|d93f0b|Find a mistake that a check misses
review|fbca04|A person reads an intent and says what they think
wrong answer|b60205|A check passed broken code or failed good code
tool|c5def5|The command line, the action or the docs
needs an expert|f9d0c4|Knowledge of the subject matters more than code
suits: small model|e6f4ea|A small, fast AI model should manage this. Advice, not a rule
suits: mid model|b7e1cd|A middle-sized AI model should manage this. Advice, not a rule
suits: top model|57bb8a|Wants one of the strongest AI models. Advice, not a rule
suits: person|fce8b2|Only a person can finish this
no code needed|d2e3fc|You can help without running code
looks done|cccccc|Seems finished. A maintainer will look and close it
LABELS

for file in .github/rulesets/*.json; do
  name=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["name"])' "$file")
  id=$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name == \"$name\") | .id")
  if [ -n "$id" ]; then gh api -X PUT "repos/$repo/rulesets/$id" --input "$file" >/dev/null
  else gh api -X POST "repos/$repo/rulesets" --input "$file" >/dev/null; fi
  echo "Rules: $name"
done
