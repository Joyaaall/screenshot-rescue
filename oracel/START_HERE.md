# START HERE — Oracle deployment handoff

Everything for server deployment is packaged in this folder. The working laptop source remains one directory above.

## Pick ONE bundle

- **screenshot-rescue-oracle-ocr.zip** — small application bundle without model weights. Recommended if your upload is slow. Supports OCR/text/amount search immediately after setup; full semantic mode can download its model directly on Oracle.
- **screenshot-rescue-oracle.zip** — full bundle with the embedding and OCR models already downloaded locally. Larger upload; no separate embedding download needed.

Both contain the application, interface, setup/start scripts, dependency lists, synthetic demo images, and detailed instructions. Neither contains private uploaded screenshots, the Windows environment, or local package caches. Do not upload both or extract one on top of an older deployment.

## Server requirements

Oracle ARM64 / 8 GB RAM / 2 OCPUs. Scripts target **Ubuntu 24.04 with Python 3.12**. Oracle Linux is not supported by these apt-based instructions. Ubuntu 22.04 needs a separately installed Python 3.12/3.13 as described in ORACLE_DEPLOY.md.

## 1. Upload from Windows

Replace USER, SERVER_IP and KEY_PATH with your own values. Never paste your private-key contents into chat or scripts.

```sh
scp -i "KEY_PATH" "E:/hackthon jai bharath screenshot/oracel/screenshot-rescue-oracle-ocr.zip" USER@SERVER_IP:~/screenshot-rescue-oracle-ocr.zip
ssh -i "KEY_PATH" USER@SERVER_IP
```

For the full bundle, substitute `screenshot-rescue-oracle.zip` in both upload and extraction commands.

## 2. Install on Oracle

Run as your normal SSH account, not root:

```bash
sudo apt update
sudo apt install python3-venv python3-pip libgomp1 fonts-dejavu-core unzip tmux
mkdir -p ~/screenshot-rescue
unzip ~/screenshot-rescue-oracle-ocr.zip -d ~/screenshot-rescue
cd ~/screenshot-rescue
bash deploy/setup-oracle.sh --check
cp deploy/server.env.example deploy/server.env
```

### Recommended: full semantic functionality

Edit `deploy/server.env` so it contains:

```bash
RESCUE_CPU_THREADS=2
RESCUE_SEMANTIC=1
```

With the **small bundle**, download the pinned model directly on the server:

```bash
bash deploy/setup-oracle.sh --download-model
```

With the **full bundle**, model files are already included:

```bash
bash deploy/setup-oracle.sh
```

If semantic installation or memory use prevents reliable operation, set `RESCUE_SEMANTIC=0` and rerun `bash deploy/setup-oracle.sh`. This is the documented OCR-only fallback; visual-only search is disabled.

## 3. Start and connect

On Oracle:

```bash
tmux new -s screenshot-rescue
cd ~/screenshot-rescue
bash deploy/start-oracle.sh
```

Detach with Ctrl+B then D. Reattach using `tmux attach -t screenshot-rescue`.

In a second terminal on your laptop:

```sh
ssh -i "KEY_PATH" -o ExitOnForwardFailure=yes -N -L 8765:127.0.0.1:8765 USER@SERVER_IP
```

Open **http://127.0.0.1:8765**. Stop the laptop's local app first if it occupies that port. Do not open port 8765 publicly in Oracle/firewall rules.

Wait for OCR and, if enabled, semantic model readiness. Import the six clearly labeled fictional images from the extracted `demo-screenshots` directory (or your own non-sensitive samples). On the laptop you can use the original project `demo-screenshots` folder for browser upload; server copies are not automatically indexed.

## 4. One essential check, then present

In another server SSH session:

```bash
cd ~/screenshot-rescue
.venv-linux/bin/python smoke_test.py
```

Use **DEMO.md** for the presentation flow. For troubleshooting, read **ORACLE_DEPLOY.md** and **BUILD_REPORT.md**.

## Verification boundary

The application and its OCR/semantic paths have run on the development laptop. Package/script checks were run locally. **No execution on your Oracle instance has occurred.** The deployed screenshots are processed and stored on the server, not kept solely on your laptop. No accuracy percentage or Oracle performance guarantee is claimed.
