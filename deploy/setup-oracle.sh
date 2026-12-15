#!/usr/bin/env bash
set -euo pipefail
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/common.sh"
CHECK=0
DOWNLOAD=0
case "${1:-}" in
    --check) CHECK=1 ;;
    --download-model) DOWNLOAD=1 ;;
    '') ;;
    *) fail 'Usage: bash deploy/setup-oracle.sh [--check | --download-model]' ;;
esac
[[ $# -le 1 ]] || fail 'Too many arguments.'
printf '%s\n' 'Prerequisites: Ubuntu 22.04/24.04 ARM64, non-root SSH user, Python 3.12-3.13.' 
printf '%s\n' 'Administrator command (NOT run by this script):' '  sudo apt update' '  sudo apt install python3-venv python3-pip libgomp1 fonts-dejavu-core unzip tmux'
platform_check
# --check never sources user shell settings, creates directories, or installs.
if (( CHECK )); then
    export PYTHONDONTWRITEBYTECODE=1
else
    load_settings
fi
PYTHON=''
if [[ "$UBUNTU_VERSION" == 22.04 && -z "${PYTHON_BIN:-}" ]]; then
    fail 'Ubuntu 22.04 requires a separately installed Python 3.12/3.13 selected explicitly with PYTHON_BIN=/absolute/path/to/python3.12. No repository or Python installer is run automatically.'
fi
if [[ -n "${PYTHON_BIN:-}" ]]; then
    PYTHON="$(command -v "$PYTHON_BIN")" || fail "PYTHON_BIN executable not found: $PYTHON_BIN"
else
    PYTHON="$(command -v python3)" || fail 'Python 3 is missing.'
fi
"$PYTHON" -c 'import sys; assert (3,12) <= sys.version_info[:2] <= (3,13), "Pinned dependencies require Python 3.12-3.13"' || fail 'Use Ubuntu 24.04 default Python 3.12, or select an installed Python 3.12/3.13 with PYTHON_BIN.'
"$PYTHON" -c 'import sys, venv, ensurepip, sqlite3; print("Python:", sys.version.split()[0], "venv/ensurepip/sqlite3 available")' || fail 'The selected Python needs working venv, ensurepip, and sqlite3 modules. Install its matching venv package; Ubuntu default python3-venv alone does not fix a separate Python.'
missing=0
for package in python3-venv python3-pip libgomp1 fonts-dejavu-core; do
    if ! dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -qx 'install ok installed'; then
        printf 'Missing Ubuntu prerequisite: %s\n' "$package" >&2; missing=1
    fi
done
(( missing == 0 )) || fail 'Ask the administrator to run the prerequisite commands above, then retry.'
[[ -f "$ROOT/app.py" ]] || fail 'Project app.py is missing.'
if (( CHECK )); then
    printf '%s\n' 'CHECK PASSED: no directories created, installs performed, models downloaded, or services started.' 'server.env was not sourced; run setup without --check to validate its selected requirements/models.'
    exit 0
fi
cd -- "$ROOT"
REQUIREMENTS="$ROOT/requirements-oracle.txt"
if [[ "$RESCUE_SEMANTIC" == 0 ]]; then REQUIREMENTS="$ROOT/requirements-ocr.txt"; fi
[[ -f "$REQUIREMENTS" ]] || fail "Missing dependency file: $REQUIREMENTS"
if (( DOWNLOAD )) && [[ "$RESCUE_SEMANTIC" != 1 ]]; then fail '--download-model requires RESCUE_SEMANTIC=1 in deploy/server.env (or environment without that file).'; fi
prepare_dirs
if [[ ! -d "$ROOT/.venv-linux" ]]; then
    "$PYTHON" -m venv "$ROOT/.venv-linux"
fi
VENV_PY="$ROOT/.venv-linux/bin/python"
[[ -x "$VENV_PY" ]] || fail '.venv-linux is not a valid Linux venv. Do not upload a Windows venv.'
"$VENV_PY" -c 'import sys; assert (3,12) <= sys.version_info[:2] <= (3,13)' || fail 'Existing Linux venv uses an unsupported Python version.'
"$VENV_PY" -m pip install --only-binary=:all: --upgrade pip || fail 'Could not obtain a pip wheel; check network/index access.'
if ! "$VENV_PY" -m pip install --only-binary=:all: -r "$REQUIREMENTS"; then
    fail 'Wheel-only install failed. No source builds or version substitutions were attempted. If semantic dependencies lack ARM64 wheels, set RESCUE_SEMANTIC=0 and rerun using requirements-ocr.txt. Otherwise inspect the failed package/network and stop.'
fi
if [[ "$RESCUE_SEMANTIC" == 1 ]]; then
    if (( DOWNLOAD )); then
        "$VENV_PY" "$ROOT/deploy/download_model.py" || fail 'Pinned model download failed. Check outbound access or upload the full bundle.'
    fi
    [[ -f "$ROOT/models/embeddinggemma-2/config.json" && -f "$ROOT/models/embeddinggemma-2/tokenizer_config.json" ]] || fail 'Embedding model missing. Rerun setup with --download-model or upload the complete model folder.'
    compgen -G "$ROOT/models/embeddinggemma-2/*.safetensors" >/dev/null || fail 'Embedding weights missing. Rerun setup with --download-model or upload the full bundle.'
    "$VENV_PY" -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu 'torchvision==0.29.1' || fail 'Official ARM64 torchvision CPU wheel installation failed. Use RESCUE_SEMANTIC=0 for OCR-only fallback.'
    "$VENV_PY" -c 'import torch, torchvision; print("Torch:", torch.__version__, "Torchvision:", torchvision.__version__)' || fail 'Torch/torchvision import failed; use OCR-only mode and inspect versions.'
fi
"$VENV_PY" -m pip check
# RapidOCR engines load lazily: run a real image, not just the constructor.
"$VENV_PY" - <<'PY'
from pathlib import Path
import os
from rapidocr import RapidOCR
root = Path.cwd() / 'models' / 'ocr'
threads = int(os.environ['RESCUE_CPU_THREADS'])
ocr = RapidOCR(params={
    'Global.model_root_dir': str(root),
    'Global.log_level': 'error',
    'EngineConfig.onnxruntime.intra_op_num_threads': threads,
    'EngineConfig.onnxruntime.inter_op_num_threads': 1,
})
sample = Path.cwd() / 'demo-screenshots' / '01-python-error.png'
if not sample.is_file():
    raise SystemExit('Missing demo-screenshots/01-python-error.png required for real OCR warm-up.')
result = ocr(str(sample))
if not getattr(result, 'txts', None):
    raise SystemExit('OCR warm-up returned no text; stop and inspect model/network errors.')
if any(getattr(ocr, name, None) is None for name in ('text_det', 'text_cls', 'text_rec')):
    raise SystemExit('Not all OCR engines initialized; inspect configuration before starting.')
if not any(root.rglob('*.onnx')):
    raise SystemExit('OCR warm-up did not produce ONNX models under models/ocr; stop and inspect configuration.')
print('Real OCR warm-up passed; model directory:', root)
PY
printf '%s\n' 'SETUP COMPLETE. No app/service was started.' 'Start: bash deploy/start-oracle.sh' 'Keep the same RESCUE_SEMANTIC setting for setup and start (prefer deploy/server.env).'
