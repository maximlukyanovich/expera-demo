#!/usr/bin/env sh
set -eu

# Backward-compatible wrapper.
# Prefer using /app/docker/entrypoint.sh as ENTRYPOINT.
exec /app/docker/entrypoint.sh "$@"
