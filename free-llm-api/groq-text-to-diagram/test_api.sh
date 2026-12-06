#!/usr/bin/env bash
# Call the Groq API directly with curl (macOS / Linux / Git Bash).
# Needs: export GROQ_API_KEY="your_key"
set -euo pipefail

if [ -z "${GROQ_API_KEY:-}" ]; then
  echo "GROQ_API_KEY is not set. See README.md, step 2." >&2
  exit 1
fi

curl -sS "https://api.groq.com/openai/v1/chat/completions" \
  -H "Authorization: Bearer ${GROQ_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": "Explain AI in one line"}]}'
echo
