#!/bin/bash
# enqueue.sh dir slug: puts dir/slug.{mp4,json,txt,youtube.txt} on the reels branch, last in the queue.
# Also lets go of the files of films posted more than three days ago.
set -euo pipefail
export DIR=$(cd "$1" && pwd) SLUG="$2"
for x in mp4 json txt youtube.txt; do [ -s "$DIR/$SLUG.$x" ] || { echo "missing $SLUG.$x"; exit 1; }; done
"$(git rev-parse --show-toplevel)/factory/push-state.sh" "queue: $SLUG" '
  P="$REPO/factory/world/post-state.mjs"
  for x in mp4 json txt youtube.txt; do cp "$DIR/$SLUG.$x" staging/; done
  node "$P" stale state/history.json | while read -r s; do [ -z "$s" ] || rm -f "staging/$s.mp4" "staging/$s.json" "staging/$s.txt" "staging/$s.youtube.txt"; done
  node "$P" add state/queue.json "staging/$SLUG.json"; cat state/queue.json'
