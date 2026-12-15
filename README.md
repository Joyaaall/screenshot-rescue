# Screenshot Rescue

Screenshot Rescue is a web app for finding screenshots by what they contain, rather than by their filenames. Import a collection of screenshots, then search using a description, words visible in the image, or an exact Indian rupee amount.

It runs on a laptop or a self-hosted server and opens in a browser. Results are the screenshots themselves, with extracted text available for inspection. The app does not generate answers or act as a chatbot.

## The problem it solves

Screenshots are easy to save and difficult to find later. A payment confirmation, an error message, or a useful interface reference can disappear among files with names that say nothing about their contents. You may remember the amount you paid, the problem shown on screen, or the appearance of a page without remembering when you saved it.

Screenshot Rescue makes an imported collection searchable using those details. You do not have to rename every file or manually tag it before searching.

## Practical use cases

These are examples of how the app can be used, not claims of measured accuracy or existing customer deployments.

- Find a saved payment confirmation by searching `payment INR 850`. The amount constraint checks for a currency-marked value in the extracted text rather than treating any occurrence of `850` as a payment amount.
- Recover a screenshot of a development problem with a query such as `Python installation error`, even when you cannot remember the filename or the exact error wording.
- Look through saved UI references with a visual description such as `dark interface with purple buttons`.
- Retrieve a restaurant receipt or flight reservation by describing the document, then open the image to check its details.

The intended workflow is personal retrieval from a small screenshot collection. It is not a payment verification system, an accounting tool, or an automatic connection to your phone's gallery.

## How you use it

1. Start the app and open its browser interface.
2. Wait for the model indicator to become ready before importing screenshots for semantic search.
3. Drag PNG, JPEG, or WebP files into the import area.
4. Let the background worker extract text and build the search index.
5. Search, browse the matching thumbnails, and open a result to inspect the saved image and its extracted text.

You can delete imported screenshots and retry failed indexing jobs. Uploading the exact same file again is detected as a duplicate.

## How it is implemented

### Browser interface and API

FastAPI serves both the API and a plain HTML, CSS, and JavaScript interface. There is no frontend build step. By default, the app listens on `127.0.0.1:8765`.

### Import and indexing

For each uploaded screenshot, the app:

1. Computes a SHA-256 hash of the uploaded bytes to detect identical files.
2. Validates and decodes the image, saves a PNG copy without the original metadata, and creates a JPEG thumbnail.
3. Queues the screenshot for background processing.
4. Uses RapidOCR with ONNX Runtime to extract visible text.
5. Uses EmbeddingGemma 2 to create embeddings of the image and, when text is available, its OCR text.
6. Stores metadata, extracted text, and normalized float32 vectors in SQLite.

The embedding model runs on the CPU in float32, with audio disabled, and loads from `models/embeddinggemma-2`. OCR model files live under `models/ocr`.

A single background worker processes indexing jobs one at a time. The saved index persists across restarts, and unfinished queued work resumes when the app starts again. Because duplicate detection uses the original upload bytes, a resized or re-encoded copy of the same image is not necessarily detected as a duplicate.

### Search and ranking

The app supports three retrieval modes and an optional rupee-amount constraint:

- Hybrid search combines image similarity, OCR-text similarity, and keyword matches using reciprocal-rank fusion.
- Exact/text search uses token-based keyword ranking over OCR text and filenames. Despite the interface label, it is not strict quoted-phrase matching.
- Semantic search compares a query embedding with stored image and OCR-text embeddings to find related content without requiring identical wording.
- Amount filtering applies when a query includes an explicit `INR`, `₹`, or `Rs` amount, or when you fill in the amount field. It restricts results to screenshots whose OCR text contains the matching currency-marked amount.

Keyword retrieval uses a BM25-style scoring function. Semantic retrieval compares normalized vectors using dot products. SQLite stores the vectors alongside screenshot records; the app does not require a separate vector database.

Semantic results are nearest candidates, not proof that a relevant screenshot exists. Ranking is not a confidence percentage. Amount matching also depends on OCR reading both the number and its currency marker correctly, so inspect the image before relying on it.

## Running the app

### On the existing Windows laptop setup

Double-click `START.bat`, then open `http://127.0.0.1:8765` if the browser does not open automatically. Keep the terminal window open while using the app.

This assumes the project's Python environment, dependencies, and model files are already installed. See `README.md` for the existing environment's dependency reinstall command.

### On a self-hosted server

Deployment scripts target Ubuntu 24.04 ARM64 on an Oracle server with 8 GB RAM and 2 OCPUs. They use a separate Linux virtual environment and default to one application process, two numerical threads, and one indexing worker.

See `ORACLE_DEPLOY.md` for setup and authenticated SSH-tunnel access. An OCR-only fallback can disable semantic retrieval with `RESCUE_SEMANTIC=0` when memory is limited.

Actual execution on Oracle is not verified. These deployment scripts should not be presented as a tested production deployment.

## Data handling and privacy

On a laptop, screenshots and their search index are stored and processed on that laptop. With server deployment, screenshots leave the laptop and are stored and processed on the server.

- The embedding model loads with offline-only flags. Initial dependency installation and OCR model setup may require downloads.
- The application does not log screenshot or query request bodies, but its saved files and SQLite database are not encrypted.
- Saved images retain visible content, not the original uploaded bytes or EXIF metadata. Do not use the app as a byte-preserving archive.
- Deleting an item removes its saved image, thumbnail, metadata, OCR text, and vectors. Deletion is blocked while that image is actively being indexed.
- Deletion is not forensic secure erasure and does not remove external backups or guarantee removal of SSD remnants.
- The backend binds to localhost and rejects cross-origin requests. There are no user accounts or built-in authentication. Do not expose it publicly without adding authentication and reviewing the deployment's security.

The project has not undergone an exhaustive offline/network audit or an independent privacy audit.

## Scope and limitations

Screenshot Rescue is a hackathon-scale prototype for small collections, not a production photo library.

Imports are limited to 100 images per batch, 20 MB per image, 25 megapixels per image, and 150 MB per request. CPU indexing can take time, and batches queue behind one another.

OCR works best with clear text. Tiny, blurry, handwritten, or non-English text may not be read reliably. Imported dates represent upload times, not screenshot capture dates or transaction dates.

The app does not include cloud sync, phone gallery integration, generative answers, or natural-language date interpretation. No large real-world retrieval benchmark or measured accuracy percentage is claimed.

## Trying the demo

The repository includes synthetic screenshots for a repeatable demonstration. To regenerate them in the existing Windows environment, run `.venv\Scripts\python.exe create_demo.py`, then import the images from `demo-screenshots`.

Example searches include `Python installation error`, `payment INR 850`, `dark interface with purple buttons`, `a restaurant receipt`, and `a flight reservation`. The samples are explicitly fictional; use your own non-sensitive screenshots to evaluate whether the app fits your collection.

With the app running, `.venv\Scripts\python.exe smoke_test.py` exercises upload, duplicate detection, OCR, text search, amount isolation, and deletion using one generated image. It is a functional smoke test, not a retrieval accuracy benchmark.
