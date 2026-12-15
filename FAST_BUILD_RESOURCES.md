# Fast-build resource check — one hour remaining

## Decision

Keep the current app. The live local service reports OCR and EmbeddingGemma 2 ready, and the critical-path smoke check already passed. The remaining risk is deployment on Oracle, not finding another screenshot-search implementation. No replacement repo was installed, no new inference backend was introduced, and no third-party benchmark was treated as our own result.

## Sources checked

### 1. RapidOCR — use now, already integrated

https://github.com/RapidAI/RapidOCR

Read the upstream README. Its supported Python path is `rapidocr` plus `onnxruntime`; it directly returns OCR output for image input. This matches our current integration. Use its docs for actual OCR errors; do not switch to a heavier OCR stack during the deadline.

### 2. Hugging Face download tooling — useful deployment shortcut

https://huggingface.co/docs/huggingface_hub/guides/download

Read the upstream download guide source. `hf download` and `snapshot_download` support a destination directory, revision pinning, file filters, and dry-run. This offers an alternative to uploading our full model bundle from the laptop: upload the small source-only/OCR bundle, then obtain the embedding model directly on Oracle if needed. This may help if laptop upload is the bottleneck; server download speed and access have not been measured.

Local artifact sizes checked: full bundle 1,531,210,390 bytes; OCR/source bundle 296,113 bytes. The OCR-only ZIP deliberately omits embedding weights. It can still be upgraded to semantic mode after downloading model files and rerunning full setup.

Use the exact model revision recorded in our local metadata if downloading anew: `google/embeddinggemma-2` revision `f9972ac22e696a105c482202646979e33e4b5a1e`. Preserve the complete model folder/config/tokenizer structure. Do not download a different model into the existing index.

Do not add this download step unless required. The full bundle already contains the model that ran locally; using it avoids new model-download setup.

### 3. Glimpse — close product reference, not a drop-in

https://github.com/cgranier/glimpse

Read upstream README. This is a Windows/.NET/WinUI screenshot-search app using Windows OCR, SQLite, visual embeddings and hybrid ranking. Relevant ideas: clear match badges, exact-text priority, and preview highlights. Our app already has match labels and hybrid retrieval. Its Windows desktop implementation is not an Oracle ARM64 web-app replacement. Do not adopt it now or borrow its reported benchmark numbers.

### 4. Recall — close Linux reference, not a deadline shortcut

https://github.com/pdstn12/Recall

Read upstream README. Uses EmbeddingGemma 2, RapidOCR/PaddleOCR, SQLite and a Rust/llama.cpp engine with a GTK interface. It validates that similar architectures exist, but adopting it requires a different runtime/build chain. Keep it as a post-hackathon reference, not a migration during the last hour. No ARM runtime guarantee was inferred from its README.

### 5. Sentence Transformers efficiency guide — later, not now

https://sbert.net/docs/sentence_transformer/usage/efficiency.html

Official guidance documents ONNX and quantized backends. That is not evidence that our exact multimodal model can be converted and run on this Oracle host without additional compatibility checks. Do not start quantization/export/backend migration during the deadline.

## Recommended final-hour order

1. Deploy our existing OCR-only bundle through the documented SSH route. Confirm the server is Ubuntu 24.04 ARM64 with Python 3.12 before installing.
2. Import a few non-sensitive screenshots. Verify text/amount search, original preview, and deletion once.
3. Enable full semantic mode only if deployment and dependencies are working; use existing full bundle or direct server model download depending on the actual transfer bottleneck.
4. Pre-index the demo screenshots and rehearse. Stop adding features.
5. Preserve the verified laptop build as fallback if Oracle setup stalls.

## Honest limits

Repository findings above are based on source/README inspection, not installing or benchmarking those applications. Actual Oracle access, ARM installation, memory use, networking, and runtime remain unverified. “Self-hosted on Oracle” means screenshots leave the laptop and are processed on that server.
