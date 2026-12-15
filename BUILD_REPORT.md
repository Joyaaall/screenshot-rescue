# Build report — Oracle deployment preparation

## Implemented locally

- Updated `PROJECT_PHASES.md` for the user's Oracle ARM64 / 8 GB RAM / 2 OCPU target and short deadline.
- `runtime_config.py`: validated one/two CPU threads, numerical-library limits applied before imports, explicit OCR-only mode with `RESCUE_SEMANTIC=0`.
- One backend process, one indexing worker, one Torch/ONNX inter-op thread. CPU embedding model omits audio and requests low-memory model loading.
- Portable demo and smoke-test fonts, Linux setup/start scripts, example server configuration, Ubuntu deployment guide, direct dependency pins, clean ZIP packager.
- Full semantic setup installs torchvision from the official PyTorch CPU wheel index. A real local startup initially failed because torchvision was absent; installing `0.29.1+cpu` fixed startup.
- Application remains bound to localhost; server access is via an authenticated SSH local-forward. Private uploaded data is not included in transfer bundles.

## Checks actually run on this Windows workstation

- `test_portability.py`: three tests passed (two-thread/explicit OCR-only configuration, invalid CPU setting rejection, font rendering).
- Real live-app smoke passed: generated image upload, duplicate detection, actual OCR, text search, exact amount match, wrong amount exclusion, deletion, and empty library afterward.
- Extended smoke passed with model ready: image/text indexing reported no warning and a real semantic query returned the imported image. This is an execution-path check using one image, **not** an accuracy benchmark.
- `/api/status` returned `model_status=ready`, `ocr_status=ready`, `cpu_threads=2`, `semantic_enabled=true`.
- Browser opened the live app: model-ready status, empty amount field, no horizontal overflow at the inspected viewport.
- Bash syntax checks passed for setup/start scripts; Windows prerequisite check rejected this non-Linux host before installation.
- Queried primary package metadata: Python 3.12 Linux aarch64 wheels were present for torch 2.15.0, ONNX Runtime 1.32.0, Pillow 13.0.0 and NumPy 2.5.5. Transformers 5.27.1 and Sentence Transformers 6.3.0 had universal wheels. Official PyTorch CPU index had a torchvision 0.29.1 CPU aarch64 wheel; the wheel metadata accepts torch >=2.14.0. This is not proof of a complete ARM dependency resolution or runtime compatibility.

## Still unverified / requires the actual server

- Oracle operating system, SSH access, installed Python, package permissions and disk capacity.
- Complete ARM64 dependency resolution/installation and Torch/torchvision binary runtime compatibility.
- Model loading, OCR, image embeddings, retrieval quality, throughput and memory use on the 8 GB ARM host.
- Browser workflow through the actual SSH tunnel, persistence across a server restart, and server offline/network behavior.
- No public production deployment, authentication system, HTTPS reverse proxy, encryption-at-rest guarantee, or security audit is claimed.

## Final-hour build additions

- Added a revision-pinned direct model downloader (`deploy/download_model.py`) and `setup-oracle.sh --download-model`; its real network dry-run resolved 14 model/config files successfully without downloading weights.
- Imported all six labeled synthetic demo screenshots through the actual browser file input. All six reached ready without indexing errors.
- Browser text search ranked the Python error screenshot first; its original loaded and OCR was visible in the preview.
- Exact `payment INR 850` returned only the INR 850 screenshot, not the INR 1,250 sample (21 ms in this one local run).
- Browser deletion confirmation removed that screenshot; read-back returned five records and no deleted file. The synthetic image was reimported to restore the demo.
- Visual-only query `a dark interface with purple buttons` ranked the purple interface screenshot first (379 ms in this one local run). Other nearest candidates were still returned; these are not calibrated confidence scores or a quality benchmark.
- Restarted the real backend process after indexing; all six ready demo records survived restart and model/OCR readiness recovered.
- Final frontend cleanup distinguishes deliberate OCR-only mode from model failure, disables visual search in that mode, and reports new-import counts separately from duplicates. Semantic results have an explicit candidate-not-confidence notice. JavaScript syntax and DOM-reference checks passed.
- Final live browser reload showed six cards, model ready, an empty optional amount filter, and no horizontal overflow.
- Deployment bundles and standalone instructions are collected in the requested `oracel` folder. The user will perform the actual server deployment.

## Scope

Only compact critical-path checks were used. The original 100-image benchmark and accuracy/performance targets are deferred. Use `ORACLE_DEPLOY.md`; default example configuration starts in OCR-only mode to minimize first-deploy risk, and full semantic mode remains available after setup and readiness checks.
