# Screenshot Rescue — Oracle ARM64 Deployment Plan

## Current target (supersedes the historical phase outline below)

- Local source: `E:\hackthon jai bharath screenshot`.
- Server: **Oracle ARM64, 8 GB RAM, 2 OCPUs**, as supplied by the user.
- OS assumption: **Ubuntu 24.04 ARM64, Python 3.12**. Ubuntu 22.04 requires a separately installed Python 3.12/3.13 chosen with `PYTHON_BIN`; Oracle Linux is not covered by these apt-based scripts.
- Two-hour deadline: preserve the complete demo; **do not run the old 100-image/20-query evaluation**.
- Deployment handoff is collected under **`E:\hackthon jai bharath screenshot\oracel`**, as requested. The user will deploy it themselves; no remote login is required for this local handoff.
- New direct-download route: upload the small ZIP, set `RESCUE_SEMANTIC=1`, then run `bash deploy/setup-oracle.sh --download-model` to obtain the exact pinned model on the server. Dry-run metadata lookup passed locally.
- Local demo: all six synthetic screenshots indexed successfully. Browser import, text search, original preview, amount isolation, and confirmed deletion were exercised. Detailed results are in `BUILD_REPORT.md`.
- Files are prepared locally. **No deployment or test on the Oracle machine has occurred.**

### Updated six-phase implementation and completion checks

| Phase | Deliverable | Essential completion check |
|---|---|---|
| 1. ARM deployment preparation | `deploy/setup-oracle.sh`, wheel-only install, `.venv-linux`, project-local caches, portable fonts | Run prerequisite check and setup on the actual Oracle machine; this remote gate remains open |
| 2. Import and persistence | Upload validation, thumbnails, duplicate detection, real OCR, SQLite text/vectors, retry | Import one screenshot, reject duplicate, check persistence after one restart |
| 3. Search | OCR keywords, exact currency amounts, optional image/text semantic search, rank fusion | Text query, correct and wrong amount, one semantic query when ready |
| 4. Interface | Responsive no-build gallery, status, upload/drop, search, original inspector, zoom, deletion | Complete import → search → preview → delete through browser |
| 5. Minimal server verification | One smoke check and one memory observation | `.venv-linux/bin/python smoke_test.py`, inspect `/api/status` and `free -h`; no large benchmark |
| 6. Transfer and live demo | `package_oracle.py`, ZIP, `ORACLE_DEPLOY.md`, startup script | Transfer, install, start, SSH tunnel and rehearse on actual server |

### Architecture and resource policy

```text
Laptop browser → authenticated SSH tunnel → Oracle 127.0.0.1:8765
                                                │
                                      Single FastAPI process
                                      One indexing worker
                                                │
                                RapidOCR + optional EmbeddingGemma 2
                                                │
                                  SQLite / originals / thumbnails
```

- Default **two numerical CPU threads**, one Torch/ONNX inter-op thread; no extra Uvicorn workers or reload.
- CPU float32, audio encoder disabled, text context capped at 1024 tokens. Pre-index a small demo collection before presenting.
- Full semantic setup requires torchvision from the **official PyTorch CPU wheel index**, not just the default PyPI install.
- Explicit fallback: `RESCUE_SEMANTIC=0` skips the embedding model and PyTorch imports. Keep OCR, keyword and amount search; remove visual-only search claims.
- Do not transfer Windows `.venv`, caches, or private `data/`; build a fresh Linux environment.
- Keep port 8765 bound to loopback. Access using SSH local port forwarding. Do not open public ingress for this demo.
- Screenshots are uploaded to and processed on the server. Describe this as **self-hosted**, not “screenshots never leave your laptop.”
- No ARM speed, RAM, accuracy, or privacy-audit claims until actually checked there.
- Actual local checks belong in `BUILD_REPORT.md`; copy/run commands are in `ORACLE_DEPLOY.md`.

## Historical longer plan (reference only; current target above takes precedence)

Project root: `E:\hackthon jai bharath screenshot`

Status: expedited hackathon implementation in progress. User has a two-hour build window; the longer evaluation targets below are deferred, not completion requirements for this demo. See README.md and BUILD_REPORT.md for actual scope and verified results.

## Two-hour scope adjustment

- Preserve import → OCR/image/text indexing → search → preview → delete.
- Use a no-build HTML/CSS/JavaScript frontend instead of React/Vite to reduce setup overhead.
- Reuse the model files already present; keep package downloads and model caches under this project.
- Run one compact end-to-end smoke check plus a UI walkthrough. Do not create a 100-image benchmark now.
- Document unverified retrieval accuracy and privacy claims honestly.

## Goal

Build a local-first screenshot search app: import screenshots, search using natural language or exact text, and open the matching original.

## Scope and assumptions

- Laptop-based web app, with a user-selected screenshot collection.
- No accounts, cloud sync, background gallery access, chatbot, or fine-tuning in the MVP.
- All project-owned files belong under the project root, including environment, model downloads, uploads, indexes, tests, and documentation. Configure caches explicitly during setup; record any unavoidable external tool dependencies.
- Candidate stack: React/Vite frontend, FastAPI backend, local OCR, SQLite metadata/text index, NumPy vector search.
- EmbeddingGemma 2 text-and-vision is a candidate from the earlier discussion, not a validated dependency. Verify its official availability, license, installation instructions, hardware needs, and retrieval API in Phase 1 before selecting it.
- If the multimodal route is impractical, use OCR plus a verified text embedding model; remove claims about visual-only search.
- No fixed schedule until team size and hackathon duration are known.

## Phase 1 — Validate retrieval and hardware

Objective: establish that the search approach works before building the interface.

Tasks:
- Check the actual laptop hardware and available runtime/toolchain.
- Verify candidate model and OCR documentation, licenses, and supported APIs.
- Configure project-local model and package caches before downloading dependencies.
- Select 20–30 non-sensitive screenshots spanning errors, receipts, payment proofs, and visual designs.
- Label expected matches for a small query set before tuning.
- Run OCR, text retrieval, and image retrieval where supported.
- Measure indexing time, warm search latency, memory use, and top-five retrieval results.
- Record the chosen model, dependencies, limitations, and fallback decision.

Deliverables: runnable retrieval experiment and a measured feasibility report.

Exit gate: a model actually runs on the intended machine and returns useful results for labeled queries. This phase is not complete based on documentation alone. If image retrieval fails its gate, explicitly narrow scope to OCR/text retrieval before proceeding.

## Phase 2 — Build reliable import and storage

Objective: turn user-selected files into a persistent, searchable collection.

Tasks:
- Create backend project structure and explicit local configuration.
- Accept PNG/JPEG initially, validating file content, size, and image dimensions.
- Use generated internal IDs; never trust upload filenames as filesystem paths.
- Store originals and thumbnails in project-local data directories.
- Detect byte-identical duplicates using file hashes.
- Extract OCR text, produce embeddings, and persist associated metadata.
- Track queued, processing, ready, and failed states per image.
- Support retrying failed images without reprocessing ready images.
- Record embedding model version and preprocessing settings so incompatible indexes can be rebuilt.
- Save import timestamps; do not label these as capture or transaction dates.

Deliverables: import API, local database/index, and representative integration tests.

Exit gate: imports persist across restart, duplicates are handled, and one invalid file does not stop the batch. Persisted jobs are resumed or clearly marked retryable after restart.

## Phase 3 — Build natural-language and exact search

Objective: retrieve useful originals from the indexed collection.

Tasks:
- Embed queries using the selected model's documented retrieval convention.
- Search image embeddings if Phase 1 validated that path.
- Search OCR-text embeddings and OCR keywords.
- Recognize explicit amounts conservatively; preserve surrounding OCR context.
- Combine ranked candidate lists and compare with each baseline separately.
- Return screenshot IDs, thumbnails, match type, and matched text where available.
- Provide explicit filters with clearly labeled date sources; natural-language date parsing is out of scope initially.
- Avoid automatic widening of strict filters without telling the user.
- Handle empty, failed, and unindexed collections cleanly.
- Do not present raw similarity as calibrated confidence or promise reliable absence detection from a nearest-neighbor result alone.

Deliverables: search API, retrieval comparison report, and search tests.

Exit gate: natural-language and exact queries retrieve expected images from the real collection. Retain rank fusion only if evaluation supports it.

## Phase 4 — Build the complete interface

Objective: make the whole flow usable without developer tools.

Tasks:
- Build batch upload with per-file indexing status and retry controls.
- Add a search box, example queries, filters, and responsive results grid.
- Build original-image preview with zoom, OCR text, and match explanation.
- Show honest empty/loading/error states.
- Add deletion with confirmation; remove the original, thumbnail, OCR, metadata, and embeddings.
- Keep the UI usable on narrow screens even though processing runs on the laptop.

Deliverables: connected React interface for import, search, preview, and deletion.

Exit gate: a user can complete import → search → open original → delete entirely through the UI; deleted items do not reappear after restart.

## Phase 5 — Evaluate, secure, and optimize

Objective: establish measurable quality and verify local-first claims.

Tasks:
- Expand to a proposed 100 non-sensitive screenshots and 20 labeled test queries.
- Include similar-looking images, blurry text, duplicates, wrong amounts, and no-match queries.
- Compare exact search, semantic search, and hybrid retrieval.
- Measure warm latency and indexing cost on the actual demo machine.
- Test invalid/oversized files, restart, retry, deletion, and corrupted inputs.
- Bind the service to localhost by default; restrict filesystem access and origin permissions.
- Avoid logging screenshot contents and user queries by default.
- Verify behavior offline after dependencies/model installation; inspect or block network access before claiming local-only processing.
- Optimize only measured bottlenecks.

Proposed acceptance targets (not measured results):
- Relevant result in the top five for at least 16 of the 20 labeled test queries.
- Warm query latency under two seconds on the intended demo laptop; define and report the measurement boundary.
- Complete deletion and successful persistence across restart.
- No external screenshot/query processing in the verified offline workflow.

Deliverables: evaluation report, bug fixes, and privacy/limitations documentation.

Exit gate: targets are measured, failures are disclosed, and unsupported claims are removed. Narrow scope if necessary rather than hiding poor results.

## Phase 6 — Package and rehearse the hackathon demo

Objective: make the project easy to run and credible to present.

Tasks:
- Document prerequisites, setup, model installation, startup, data reset, and offline limitations.
- Pin tested dependencies and provide startup scripts appropriate to the host.
- Include a consented/synthetic demo collection and query list with expected results.
- Rehearse cold startup and warm search on the presentation machine.
- Present natural-language retrieval, exact amount matching, original preview, and deletion.
- Show measured results, architecture, and known limitations.
- Keep a backup recording, but clearly distinguish recorded output from a live demo.

Deliverables: README, startup scripts, architecture note, demo script, and tested runnable app.

Exit gate: the documented startup procedure works on the intended machine and the end-to-end demo has been rehearsed successfully.

## Milestones

1. Phase 1: search feasibility demonstrated.
2. Phases 2–3: searchable backend MVP.
3. Phase 4: complete user-facing MVP.
4. Phases 5–6: evaluated and presentation-ready build.

## Scope cut order if time is short

1. Cut natural-language date interpretation and extra file formats.
2. Cut elaborate filters and visual polish, not basic error handling or deletion.
3. If hardware blocks image retrieval, ship explicitly labeled OCR/text search.
4. Preserve the complete import → search → original-preview workflow.

## Future work (not MVP)

Phone gallery integration, desktop packaging, capture-date enrichment, multilingual tuning, optional captions, background indexing, encrypted storage, and cross-device sync.
