#!/usr/bin/env bash
set -euo pipefail

ARCHIFY="${ARCHIFY:-$HOME/.agents/skills/archify}"
TMP_DIR=".archify/readme"
TMP_HTML="$TMP_DIR/how-it-works.html"

mkdir -p "$TMP_DIR"
trap 'rm -rf .archify' EXIT

node "$ARCHIFY/bin/archify.mjs" finalize dataflow \
  assets/readme/source/how-it-works.json \
  "$TMP_HTML" \
  --repo-root . \
  --quality showcase \
  --json

rm -f assets/readme/how-it-works-light.svg assets/readme/how-it-works-dark.svg
node "$ARCHIFY/bin/export-svg.mjs" "$TMP_HTML" assets/readme/how-it-works-light.svg light
node "$ARCHIFY/bin/export-svg.mjs" "$TMP_HTML" assets/readme/how-it-works-dark.svg dark
