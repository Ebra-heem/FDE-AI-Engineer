#!/usr/bin/env bash
# Usage: bash first_call.sh "Your question" [max_completion_tokens]
# Prints the full JSON response so that every field can be inspected.
set -euo pipefail

: "${OPENAI_API_KEY:?Set OPENAI_API_KEY first}"
: "${MODEL:?Set MODEL to a model name your account can use}"
BASE_URL="${OPENAI_BASE_URL:-https://api.openai.com/v1}"
QUESTION="${1:?Usage: bash first_call.sh \"Your question\" [max_completion_tokens]}"
LIMIT="${2:-2000}"

# jq builds the JSON, so quotes inside the question cannot break it
BODY=$(jq -n --arg model "$MODEL" --arg question "$QUESTION" --argjson limit "$LIMIT" \
  '{model: $model,
    messages: [{role: "user", content: $question}],
    max_completion_tokens: $limit}')

curl --silent --show-error --fail-with-body --max-time 60 \
  "$BASE_URL/chat/completions" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d "$BODY"
