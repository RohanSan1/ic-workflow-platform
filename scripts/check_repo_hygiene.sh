#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[hygiene] Checking tracked .env files"
tracked_env_files="$(git ls-files | grep -E '(^|/)\.env(\..+)?$' || true)"

# Allow only .env.example to be tracked.
if [[ -n "$tracked_env_files" ]]; then
  disallowed_env_files="$(printf '%s\n' "$tracked_env_files" | grep -Ev '(^|/)\.env\.example$' || true)"
  if [[ -n "$disallowed_env_files" ]]; then
    echo "[hygiene] ERROR: Disallowed .env file(s) are tracked:" >&2
    printf '%s\n' "$disallowed_env_files" >&2
    exit 1
  fi
fi

echo "[hygiene] Scanning tracked files for high-risk token patterns"
# Common token/secret prefixes. Keep this list focused to reduce false positives.
secret_pattern='hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{20,}'
tmp_hits_file="$(mktemp)"

if git grep -nEI "$secret_pattern" -- . >"$tmp_hits_file"; then
  echo "[hygiene] ERROR: Potential secrets detected in tracked files:" >&2
  cat "$tmp_hits_file" >&2
  rm -f "$tmp_hits_file"
  exit 1
fi

rm -f "$tmp_hits_file"
echo "[hygiene] PASS"
