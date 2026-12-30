#!/bin/bash
# remember.sh igMediaId=... : saves what was posted, at once, so a rerun never posts it twice. Needs SLUG and SLOT.
set -euo pipefail
export ID="$1" SLUG SLOT
[ -n "${ID#*=}" ] || { echo "no id to remember"; exit 1; }
"$(git rev-parse --show-toplevel)/factory/push-state.sh" "state: $SLUG ${ID%%=*}" '
  node "$REPO/factory/world/post-state.mjs" record state/queue.json state/history.json "staging/$SLUG.json" "$ID" at="$SLOT" publishedAt="$SLOT"'
