# Oracle ARM64 deployment — short-deadline path

Target: an existing **Ubuntu 24.04 ARM64 (aarch64)** Oracle instance, **2 OCPU / 8 GB RAM**, with working SSH access and outbound package/model downloads. **Python 3.12–3.13 is required** by the pinned dependency set; Ubuntu 24.04's default Python 3.12 is the recommended path. Ubuntu 22.04 is accepted **only** with a separately installed Python 3.12/3.13 selected explicitly using `PYTHON_BIN`; its default Python 3.10 is not supported. These scripts do **not** support Oracle Linux or Windows, install third-party repositories/Python, provision an instance, change firewall rules, or configure a service. They intentionally run a single app process with two CPU threads. No ARM64 server deployment or performance benchmark has been verified from this Windows workstation.

For the two-hour deadline, use **OCR-only first** (`RESCUE_SEMANTIC=0`), then enable embeddings only if the full model and all pinned ARM64 wheels are available. OCR-only retains OCR text/amount retrieval; it does not provide visual/semantic embeddings. Neither mode has a promised latency or collection size on this server.

## 1. Upload the clean bundle from Windows

The project bundle `screenshot-rescue-oracle.zip` should contain the application source, `deploy/`, dependency files, `static/`, `demo-screenshots/`, and `models/`. **Never transfer `.venv/`, `.venv-linux/`, `.cache/`, `__pycache__/`, or personal `data/`.** Windows-installed packages are not Linux packages. The embedding weights must be included if you intend to use semantic mode; the complete model folder is required, not only its JSON files.

Replace **every** placeholder below: `USER` with your ordinary SSH account (often `ubuntu`), `SERVER_IP` with the server address, and `KEY_PATH` with the absolute local private-key path (for example `C:/Users/yourname/.ssh/oracle.key`). Build the archive locally with `.venv\Scripts\python.exe package_oracle.py` (full model bundle), or add `--ocr-only` for a much smaller bundle without model weights. The OCR-only archive is named `screenshot-rescue-oracle-ocr.zip`; substitute that filename in the upload/extract commands when using it.

Run in Windows PowerShell or Git Bash with OpenSSH available:

```sh
scp -i "KEY_PATH" "E:/hackthon jai bharath screenshot/oracel/screenshot-rescue-oracle.zip" USER@SERVER_IP:~/screenshot-rescue-oracle.zip
ssh -i "KEY_PATH" USER@SERVER_IP
```

## 2. Prepare Ubuntu, extract, and run read-only checks

On the server, logged in as your ordinary SSH user (not root):

```sh
# Explicit administrator actions: scripts never run sudo/apt for you.
sudo apt update
sudo apt install python3-venv python3-pip libgomp1 fonts-dejavu-core unzip tmux
mkdir -p ~/screenshot-rescue
unzip ~/screenshot-rescue-oracle.zip -d ~/screenshot-rescue
cd ~/screenshot-rescue
ls app.py deploy/setup-oracle.sh requirements-ocr.txt requirements-oracle.txt
bash deploy/setup-oracle.sh --check
```

The archive is expected to have `app.py` at its root, not an extra enclosing directory. If `ls` fails, locate the extracted project root before proceeding. Use a fresh destination rather than mixing files from an older deployment.

`--check` only prints prerequisite instructions and reads host/Python/package state. It does not invoke apt/pip, source `server.env`, create caches, download models, or start the application. It exits nonzero for Windows/Git Bash, non-ARM64, root, unsupported Ubuntu/Python, or missing prerequisites. It is **not** a wheel-availability or model-completeness test. Python **3.12–3.13** is accepted; Ubuntu 24.04's default Python 3.12 is recommended. Do not copy the laptop's Python installation.

For Ubuntu 22.04 **only if a suitable Python has already been installed separately**, supply its real executable path for both checks and setup; replace `/absolute/path/to/python3.12` below. Its `venv`, `ensurepip`, and `sqlite3` modules must also work. The default `python3-venv` package on 22.04 does not supply these modules for a separately installed Python 3.12. Selecting Ubuntu 24.04 avoids that additional provisioning task; no third-party repository is added by these scripts.

```sh
PYTHON_BIN=/absolute/path/to/python3.12 bash deploy/setup-oracle.sh --check
PYTHON_BIN=/absolute/path/to/python3.12 bash deploy/setup-oracle.sh
```

For repeat setup, you may add that same `PYTHON_BIN` assignment to trusted `deploy/server.env`; `--check` deliberately does not read it, so pass `PYTHON_BIN` explicitly when checking. Start uses the created `.venv-linux`, not the system Python.

## 3. Install and warm up OCR

```sh
cp deploy/server.env.example deploy/server.env
# Defaults in this file: RESCUE_CPU_THREADS=2, RESCUE_SEMANTIC=0.
bash deploy/setup-oracle.sh
```

`deploy/server.env` is a **trusted shell file**, executed by setup/start, not a secrets store. Keep it to environment assignments; never use an untrusted downloaded version. If the file exists, its settings override the invoking shell. Without it, semantic mode defaults to `1`; therefore copy the example for the recommended OCR-only path.

Setup discovers the project root from its own location, creates a fresh `.venv-linux` when absent, and keeps temporary files and pip/Hugging Face/bytecode caches under project `.cache/`. It uses `requirements-ocr.txt` when semantic mode is `0`, otherwise `requirements-oracle.txt`. Every pip installation uses `--only-binary=:all:`; a missing compatible wheel stops installation rather than compiling a large package or substituting an older embedding library. Full semantic setup additionally installs `torchvision==0.29.1` from the official PyTorch CPU wheel index, then checks Torch/torchvision imports. This avoids the missing ARM torchvision wheel on the default PyPI route. It also runs `pip check`.

First setup requires outbound network access unless all wheels and OCR models are already available. RapidOCR loads engines lazily: setup performs **real OCR** on `demo-screenshots/01-python-error.png`, using `Global.model_root_dir` set to the project's `models/ocr`, then checks that text, engines, and ONNX files exist. Merely constructing `RapidOCR` is not considered a successful warm-up. This does not import a screenshot into the app database.

If installation fails, read the actual pip package/index error. Do not remove the wheel-only guard or randomly downgrade model libraries. If semantic dependencies fail, set `RESCUE_SEMANTIC=0` in `deploy/server.env` and rerun setup. If an OCR dependency has no compatible wheel, or the OCR warm-up fails, stop and fix that dependency/network issue; OCR-only is not a workaround for broken OCR dependencies.

## 4. Start one process, then connect through SSH

For a foreground run on the server:

```sh
bash deploy/start-oracle.sh
```

Keep this session open; Ctrl+C stops the app. Alternatively use one tmux session:

```sh
tmux new -s screenshot-rescue
cd ~/screenshot-rescue
bash deploy/start-oracle.sh
# Detach with Ctrl+B, then D. Reattach: tmux attach -t screenshot-rescue
```

Choose **one**, not both. Do not start multiple workers or another copy against the same SQLite library. Startup does not imply OCR/model readiness; inspect status below. No systemd unit, reboot persistence, public bind, or reverse proxy is configured.

From a **second terminal on the Windows laptop**, keep this tunnel open:

```sh
ssh -i "KEY_PATH" -o ExitOnForwardFailure=yes -N -L 8765:127.0.0.1:8765 USER@SERVER_IP
```

Open **http://127.0.0.1:8765** on the laptop. The app remains bound to server loopback `127.0.0.1:8765`. Do **not** open port 8765 in Oracle security rules or the server firewall. Existing SSH permissions must already work; this guide does not modify them. If local port 8765 is occupied, stop the local laptop app or old tunnel first. Keep the browser on the documented port because the app's origin checks use it.

## 5. Essential check only

In another SSH session on the server:

```sh
cd ~/screenshot-rescue
.venv-linux/bin/python -c 'import json,urllib.request; print(json.dumps(json.load(urllib.request.urlopen("http://127.0.0.1:8765/api/status", timeout=10)), indent=2))'
```

Wait for OCR readiness. In OCR-only mode the semantic model should be disabled; do not wait for semantic readiness. In semantic mode, inspect `model_status` and `model_error` instead of assuming the presence of weights proves they loaded.

In the browser, import one synthetic demo image, wait for indexing, search a visible word/amount, open the result, and delete it. This confirms the actual deployed path without a benchmark. Optionally run the repository's existing small smoke test while the app is running:

```sh
.venv-linux/bin/python smoke_test.py
```

A failure must be investigated; these instructions do not certify an unrun server test. If a first real OCR import triggers a model download, inspect setup/warm-up output rather than claiming the deployment is fully offline.

## Optional: enable semantic embeddings

1. Stop the app and edit `deploy/server.env` to `RESCUE_SEMANTIC=1`.
2. If using the full ZIP, model files are included: run `bash deploy/setup-oracle.sh`. If using the small ZIP, run **`bash deploy/setup-oracle.sh --download-model`** to install dependencies and download the pinned model directly to the server. This avoids uploading the model from your laptop; server download speed is not measured.
3. Inspect `/api/status`; embeddings must actually become ready. Runtime failure can still leave OCR retrieval available; report that limitation honestly.

The app loads embeddings locally. Only the explicit `--download-model` setup option fetches the pinned upstream model revision; it never substitutes another model. No token is required for the public revision used in the local dry-run. Existing OCR-only records may not gain embeddings automatically: for the demo, delete/re-import a non-sensitive sample after semantic startup to verify the intended mode.

## Persistence and privacy

SQLite and uploaded screenshots live under server project `data/`; models remain under `models/`. Restarting does not erase these files. Avoid deleting `.venv-linux` or clearing `data/` as a generic repair. Keep backups private and do not bundle personal screenshots in a redistribution archive.

**This is a remote deployment, not on-device processing.** Images uploaded through the laptop browser travel over SSH to the Oracle server and are processed/stored there. SSH forwarding avoids exposing an unauthenticated app publicly; it does not encrypt the SQLite files at rest, create user accounts, or provide a production security audit. Only share the SSH account/tunnel with people authorized to access the library.

## Verification scope

The scripts can be checked with `bash -n deploy/common.sh deploy/setup-oracle.sh deploy/start-oracle.sh`. Windows rejection can be exercised with `bash deploy/setup-oracle.sh --check`, which should exit nonzero before any install or directory creation. Actual ARM64 package installation, OCR execution, embedding startup, server networking, and browser import must be verified on the target server; they are not claimed as executed on this Windows workstation.
