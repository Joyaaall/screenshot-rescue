# Screenshot Rescue

Find a screenshot by meaning, visible text, or an exact rupee amount. A laptop or self-hosted server web app, not a chatbot.

## Oracle ARM64 server (8 GB RAM / 2 OCPUs)

Read **ORACLE_DEPLOY.md**. Deployment scripts target Ubuntu 24.04 ARM64 with Python 3.12 (3.13 also accepted). Use a fresh `.venv-linux`, not the Windows environment. Default runtime is a single process with two numerical threads and one indexing worker. The server is accessed through an authenticated SSH tunnel; public hosting/authentication is out of scope.

```bash
bash deploy/setup-oracle.sh --check
bash deploy/setup-oracle.sh
bash deploy/start-oracle.sh
```

For a lower-memory OCR-only fallback, set `RESCUE_SEMANTIC=0` in the trusted `deploy/server.env` file before setup/start. This skips embedding dependencies when using `requirements-ocr.txt` and disables visual/semantic search. Full setup also installs torchvision from the official CPU wheel index. On server deployments screenshots leave the laptop and are stored/processed on the server. **Actual Oracle execution is not verified.**


## Run on this laptop

1. Double-click **START.bat** in this folder.
2. Open **http://127.0.0.1:8765** if the browser does not open automatically.
3. Wait for the model indicator to become ready before importing for visual/semantic search.
4. Drop PNG, JPEG, or WebP screenshots into the import area.
5. Wait for indexing, then search. Keep the terminal window open while presenting.

All project-owned code, environment, caches, models, demo images, and imported data live under `E:\hackthon jai bharath screenshot`.

## Demo (about two minutes)

Generate fictional samples if needed:

```bat
.venv\Scripts\python.exe create_demo.py
```

Import the six files in `demo-screenshots` (the images explicitly say synthetic demo). Try:

- `Python installation error`
- `payment INR 850`
- `dark interface with purple buttons`
- `a restaurant receipt`
- `a flight reservation`

Open a result, inspect its extracted text and original image, then delete an item. Upload a duplicate to demonstrate duplicate detection. Use your own non-sensitive real screenshots for the main demonstration; synthetic examples are only a fallback.

## Search modes

- **Hybrid:** reciprocal-rank fusion of image embeddings, OCR-text embeddings, and keyword matches.
- **Exact/text:** token-based OCR/filename matching; not a quoted-phrase or full-string-only search.
- **Semantic:** image and OCR text embeddings without keyword ranking.
- **Amount:** an explicit INR/₹/Rs amount in the query, or the amount field, constrains results to currency-marked OCR candidates. An arbitrary matching number is not enough. OCR may miss the marker; verify the image itself.

Semantic retrieval returns nearest candidates, not proof that a relevant screenshot exists. Rank is not a probability. Imported dates are upload times, not transaction dates or capture dates.

## Implementation

- FastAPI serves the app and API on localhost port 8765.
- Plain HTML/CSS/JavaScript interface avoids a frontend build step for the short deadline.
- EmbeddingGemma 2 is loaded from `models/embeddinggemma-2`, CPU float32, with audio disabled.
- RapidOCR/ONNX Runtime performs OCR. Its model files are stored under `models/ocr`.
- SQLite stores metadata, OCR text, and normalized float32 vectors together so they persist across restart.
- Originals are decoded and saved as PNG without original metadata; previews are JPEG thumbnails. Visible image content is retained, but original file bytes/EXIF are not.
- Byte-identical input uploads are deduplicated by SHA-256. Re-encoded copies are not deduplicated.
- Indexing runs one job at a time in the background. Queued jobs resume after restart. Failed jobs can be retried.

## Limits and privacy

- Designed for a small hackathon collection, not a production photo library.
- Maximum 100 images/batch, 20 MB/image, 25 megapixels/image, 150 MB/request.
- CPU indexing can take time. Large batches queue behind one another.
- OCR is best suited to clear text. Tiny, blurry, handwritten, and non-English text may fail.
- No accounts, cloud sync, generative answers, phone gallery integration, or natural-language date interpretation.
- Backend binds only to 127.0.0.1 and rejects cross-origin requests. Do not publish it through a tunnel without adding authentication.
- The app loads embeddings with offline-only flags. First OCR setup may need network downloads. Install dependencies and initialize OCR before disconnecting.
- No screenshot/query request bodies are logged by this application. The local database and files are **not encrypted**. This is not a forensic secure-erasure tool; filesystem backups and SSD remnants are outside its control.
- Deleting removes the saved image, thumbnail, metadata, text, and vectors. Deletion during active indexing is rejected until processing finishes.
- An exhaustive offline/network audit and large retrieval benchmark are deliberately out of scope for the deadline. Do not claim independently audited privacy or a measured retrieval accuracy percentage.

## Essential check only

With the app running:

```bat
.venv\Scripts\python.exe smoke_test.py
```

This exercises one generated image: upload, duplicate detection, real OCR, text retrieval, correct/wrong amount isolation, and deletion. It does not run a large benchmark or claim real-world accuracy.

## Reinstall dependencies if needed

Use the existing Python 3.13 environment:

```bat
.venv\Scripts\python.exe -m pip install --cache-dir .cache\pip -r requirements.txt
```

These are direct dependency pins from the local environment, **not** a fully resolved or ARM-tested lock. ARM setup resolves transitive dependencies on the server and stops if binary wheels are unavailable. The downloaded embedding model is already in the project; do not redownload it unless missing or corrupted. `PROJECT_PHASES.md` now prioritizes the Oracle deployment and minimal demo checks.
