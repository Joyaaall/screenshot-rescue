#!/usr/bin/env bash
set -euo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/common.sh"
[[ $# == 0 ]] || fail 'Usage: bash deploy/start-oracle.sh'
platform_check
load_settings
[[ -x "$ROOT/.venv-linux/bin/python" ]] || fail 'Run bash deploy/setup-oracle.sh first.'
prepare_dirs
cd -- "$ROOT"
printf 'Starting one app process on 127.0.0.1:8765 (threads=%s semantic=%s). Ctrl+C stops it.\n' "$RESCUE_CPU_THREADS" "$RESCUE_SEMANTIC"
exec "$ROOT/.venv-linux/bin/python" "$ROOT/app.py"
