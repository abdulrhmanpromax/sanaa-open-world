#!/usr/bin/env bash
# Push the built game to itch.io with butler.
# The API key is read from a file (never passed on the command line, never printed):
#   ITCH_KEY_FILE=/home/sandbox/.vault/itch-api-key/password ./push-itch.sh
set -euo pipefail
KEY_FILE="${ITCH_KEY_FILE:-/home/sandbox/.vault/itch-api-key/password}"
BUTLER="${BUTLER:-/tmp/butler/butler}"
TARGET="${ITCH_TARGET:-aldharhani/sanaa-open-world:html}"
SRC="${ITCH_SRC:-$(dirname "$0")/dist}"

[ -x "$BUTLER" ] || { echo "butler not found at $BUTLER"; exit 1; }
[ -r "$KEY_FILE" ] || { echo "itch API key not found at $KEY_FILE"; exit 1; }
[ -f "$SRC/index.html" ] || { echo "no index.html in $SRC"; exit 1; }

export ITCHIO_API_KEY="$(cat "$KEY_FILE")"
"$BUTLER" push "$SRC" "$TARGET" --userversion "$(date +%Y%m%d-%H%M)"
echo "pushed $SRC -> $TARGET"
