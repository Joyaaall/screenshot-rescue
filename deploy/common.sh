#!/usr/bin/env bash
# Shared helpers; all managed state stays below the project directory.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
platform_check() {
    local os arch
    os="$(uname -s)"; arch="$(uname -m)"
    printf 'Host: %s %s\nProject: %s\n' "$os" "$arch" "$ROOT"
    [[ "$os" == Linux ]] || fail 'Linux ARM64 Ubuntu 22.04/24.04 is required; Windows/Git Bash is not supported.'
    [[ "$arch" == aarch64 || "$arch" == arm64 ]] || fail 'An ARM64 server is required; x86_64 is not supported by this deployment script.'
    [[ "$(id -u)" != 0 ]] || fail 'Run as your ordinary SSH user, not root or sudo.'
    [[ -r /etc/os-release ]] || fail 'Cannot identify Ubuntu release.'
    local ID='' VERSION_ID=''
    source /etc/os-release
    [[ "$ID" == ubuntu && ( "$VERSION_ID" == 22.04 || "$VERSION_ID" == 24.04 ) ]] || fail 'Supported target: Ubuntu 22.04/24.04 ARM64, not Oracle Linux.'
    UBUNTU_VERSION="$VERSION_ID"
}
load_settings() {
    # Trusted shell assignments only: this file is executed, not parsed.
    if [[ -f "$ROOT/deploy/server.env" ]]; then
        set -a
        source "$ROOT/deploy/server.env"
        set +a
    fi
    export RESCUE_CPU_THREADS="${RESCUE_CPU_THREADS:-2}"
    export RESCUE_SEMANTIC="${RESCUE_SEMANTIC:-1}"
    [[ "$RESCUE_CPU_THREADS" == 1 || "$RESCUE_CPU_THREADS" == 2 ]] || fail 'RESCUE_CPU_THREADS must be 1 or 2 for this server profile.'
    [[ "$RESCUE_SEMANTIC" == 0 || "$RESCUE_SEMANTIC" == 1 ]] || fail 'RESCUE_SEMANTIC must be 0 or 1.'
    export OMP_NUM_THREADS="$RESCUE_CPU_THREADS" MKL_NUM_THREADS="$RESCUE_CPU_THREADS"
    export OPENBLAS_NUM_THREADS="$RESCUE_CPU_THREADS" NUMEXPR_NUM_THREADS="$RESCUE_CPU_THREADS"
    export TMPDIR="$ROOT/.cache/tmp" PIP_CACHE_DIR="$ROOT/.cache/pip"
    export HF_HOME="$ROOT/.cache/huggingface" XDG_CACHE_HOME="$ROOT/.cache"
    export PYTHONPYCACHEPREFIX="$ROOT/.cache/pycache"
    export PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONNOUSERSITE=1
    export HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1
}
prepare_dirs() {
    mkdir -p "$TMPDIR" "$PIP_CACHE_DIR" "$HF_HOME" "$PYTHONPYCACHEPREFIX" "$ROOT/models/ocr" "$ROOT/data"
}
