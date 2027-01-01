#!/bin/bash
# enqueue.sh dir slug [puppet]: puts a finished film last in the queue. The words go on the reels branch; the film gets
# a branch of its own, film-<slug>, with no history, so nothing ever downloads old films again.
# Also drops the branches and words of films posted more than three days ago.
set -euo pipefail
export DIR=$(cd "$1" && pwd) SLUG="$2" KIND="${3:-}" GONE=$(mktemp)
for x in mp4 json txt youtube.txt; do [ -s "$DIR/$SLUG.$x" ] || { echo "missing $SLUG.$x"; exit 1; }; done
cd "$(git rev-parse --show-toplevel)"
BLOB=$(git hash-object -w "$DIR/$SLUG.mp4")
TREE=$(printf '100644 blob %s\tfilm.mp4\n' "$BLOB" | git mktree)
COMMIT=$(git -c user.name=media-monkey-bot -c user.email=anzalabidi@gmail.com commit-tree "$TREE" -m "film: $SLUG")
git push -q --force origin "$COMMIT:refs/heads/film-$SLUG"
factory/push-state.sh "queue: $SLUG" '
  P="$REPO/factory/world/post-state.mjs"
  for x in json txt youtube.txt; do cp "$DIR/$SLUG.$x" staging/; done
  node "$P" stale state/history.json > "$GONE"
  while read -r s; do [ -z "$s" ] || rm -f "staging/$s.mp4" "staging/$s.json" "staging/$s.txt" "staging/$s.youtube.txt"; done < "$GONE"
  node "$P" add state/queue.json "staging/$SLUG.json" $KIND; cat state/queue.json'
while read -r s; do
  if [ -n "$s" ] && git ls-remote --exit-code -q origin "refs/heads/film-$s" > /dev/null; then git push -q origin --delete "film-$s"; echo "dropped film-$s"; fi
done < "$GONE"
