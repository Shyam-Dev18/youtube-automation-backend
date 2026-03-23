#!/bin/sh
set -eu

# Materialize Google OAuth secrets from env when deploying on platforms like Render.
write_secret_file() {
  target="$1"
  raw_value="$2"
  b64_value="$3"

  if [ -n "$raw_value" ]; then
    mkdir -p "$(dirname "$target")"
    printf '%s' "$raw_value" > "$target"
    return 0
  fi

  if [ -n "$b64_value" ]; then
    mkdir -p "$(dirname "$target")"
    printf '%s' "$b64_value" | base64 -d > "$target"
    return 0
  fi

  return 1
}

: "${GOOGLE_CREDENTIALS_FILE:=/run/secrets/google/client_secrets.json}"
: "${GOOGLE_TOKEN_FILE:=/var/data/token.json}"

write_secret_file "$GOOGLE_CREDENTIALS_FILE" "${GOOGLE_CREDENTIALS_JSON:-}" "${GOOGLE_CREDENTIALS_JSON_B64:-}" || true
write_secret_file "$GOOGLE_TOKEN_FILE" "${GOOGLE_TOKEN_JSON:-}" "${GOOGLE_TOKEN_JSON_B64:-}" || true

if [ -f "$GOOGLE_TOKEN_FILE" ]; then
  chmod 600 "$GOOGLE_TOKEN_FILE" || true
fi

export GOOGLE_CREDENTIALS_FILE
export GOOGLE_TOKEN_FILE

exec "$@"
