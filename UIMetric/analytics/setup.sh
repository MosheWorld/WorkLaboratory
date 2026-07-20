#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
umask 077
if [[ ! -e .env ]]; then
  {
    for name in POSTGRES_PASSWORD APP_SECRET TWO_FACTOR_ENCRYPTION_KEY; do
      printf '%s=%s\n' "$name" "$(openssl rand -hex 32)"
    done
    echo 'UMAMI_WEBSITE_ID=7fc0d776-a6d7-4a1a-8d12-730190895351'
  } > .env
fi
docker compose up -d --build --wait
