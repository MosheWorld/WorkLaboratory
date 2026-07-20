#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
provider="${1:-}"
action="${2:-up}"
case "$provider:$action" in
  posthog:up|posthog:stop|posthog:ps|posthog:logs) ;;
  *) echo "Usage: bash analytics/providers.sh posthog [up|stop|ps|logs]" >&2; exit 2 ;;
esac

folder="analytics/posthog"
upstream="$folder/upstream"
local_dir="$folder/local"
env_file="$local_dir/.env"
umask 077
if [[ "$action" == up ]]; then
  mkdir -p "$local_dir"
  if [[ ! -d "$upstream/.git" ]]; then
    git -c core.autocrlf=false clone --depth 1 --filter=blob:none --sparse https://github.com/PostHog/posthog.git "$upstream"
  fi
fi

base="$upstream/uimetric.hobby.yml"
if [[ "$action" == up ]]; then
  revision=91bf421c3992a75773e7b2a5194978f76b57fa22
  git -C "$upstream" sparse-checkout set docker posthog/idl posthog/user_scripts
  if [[ "$(git -C "$upstream" rev-parse HEAD)" != "$revision" ]]; then
    git -C "$upstream" fetch --depth 1 origin "$revision"
    git -C "$upstream" checkout --detach "$revision"
  fi
  mkdir -p "$upstream/products" "$upstream/share"
  git -C "$upstream" show HEAD:products/db_routing.yaml > "$upstream/products/db_routing.yaml"
  for file in "$upstream"/docker/postgres-init-scripts/*.sh "$upstream/docker/kafka/topics.txt"; do
    tr -d '\r' < "$file" > "$local_dir/line-endings.tmp"
    cat "$local_dir/line-endings.tmp" > "$file"
  done
  rm "$local_dir/line-endings.tmp"
  sed -e 's|\./posthog/posthog/|./posthog/|g' -e 's|\./posthog/docker/|./docker/|g' -e 's|\./posthog/rust|./rust|g' -e 's|https://\$DOMAIN|http://$DOMAIN|g' -e 's|https://${DOMAIN}|http://${DOMAIN}|g' "$upstream/docker-compose.hobby.yml" > "$base"
  if [[ ! -e "$env_file" ]]; then
    {
      for key in POSTHOG_SECRET BROWSERLESS_SECRET INTERNAL_REQUEST_TOKEN RECORDING_API_JWT_SECRET OBJECT_STORAGE_ACCESS_KEY_ID OBJECT_STORAGE_SECRET_ACCESS_KEY OBJECT_STORAGE_REPLAY_ACCESS_KEY_ID OBJECT_STORAGE_REPLAY_SECRET_ACCESS_KEY OBJECT_STORAGE_CYMBAL_ACCESS_KEY_ID OBJECT_STORAGE_CYMBAL_SECRET_ACCESS_KEY; do
        printf '%s=%s\n' "$key" "$(openssl rand -hex 24)"
      done
      for key in ENCRYPTION_SALT_KEYS CDP_SEALED_STATE_KEYS; do
        printf '%s=%s\n' "$key" "$(openssl rand -base64 24)"
      done
      printf '%s\n' 'DOMAIN=localhost:3031' 'CADDY_HOST=http://' 'REGISTRY_URL=posthog/posthog' 'POSTHOG_APP_TAG=latest' 'TLS_BLOCK=' 'OPT_OUT_CAPTURE=true' 'GRANIAN_WORKERS=1' 'SEAWEEDFS_DOCKER_NAME=uimetric-posthog-objectstorage'
    } > "$env_file"
  fi
  if [[ ! -s "$upstream/share/GeoLite2-City.mmdb" ]]; then
    curl -fLsS --retry 3 https://mmdbcdn.posthog.net/ -o "$local_dir/GeoLite2-City.mmdb.br"
    docker run --rm -i node:22-alpine node -e 'process.stdin.pipe(require("node:zlib").createBrotliDecompress()).pipe(process.stdout)' < "$local_dir/GeoLite2-City.mmdb.br" > "$upstream/share/GeoLite2-City.mmdb.partial"
    mv "$upstream/share/GeoLite2-City.mmdb.partial" "$upstream/share/GeoLite2-City.mmdb"
    rm "$local_dir/GeoLite2-City.mmdb.br"
  fi
fi

compose=(docker compose -p uimetric-posthog --env-file "$env_file" -f "$base" -f "$folder/compose.local.yaml")
case "$action" in
  up)
    "${compose[@]}" up -d --no-build
    ;;
  logs) "${compose[@]}" logs --tail 30 ;;
  *) "${compose[@]}" "$action" ;;
esac
