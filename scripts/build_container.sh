#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
gpsfuzzer_revision="$(git -C "${repo_root}" rev-parse HEAD)"

docker buildx build \
  --build-arg "GPSFUZZER_REVISION=${gpsfuzzer_revision}" \
  --tag gpsfuzzer-sitl:local \
  "${repo_root}" \
  "$@"
