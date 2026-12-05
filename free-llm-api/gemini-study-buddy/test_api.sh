#!/usr/bin/env bash
# Call the Gemini Interactions API directly with curl (macOS / Linux / Git Bash).
# Needs: export GEMINI_API_KEY="your_key"
set -euo pipefail

if [ -z "${GEMINI_API_KEY:-}" ]; then
  echo "GEMINI_API_KEY is not set. See README.md, step 2." >&2
  exit 1
fi

curl -sS -X POST "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: ${GEMINI_API_KEY}" \
  -H "Content-Type: application/json" \
  -H "Api-Revision: 2026-05-20" \
  -d '{"model": "gemini-3.8-flash", "input": "Explain AI in one line"}'
echo
