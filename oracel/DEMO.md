# Screenshot Rescue — live demo

## One-sentence pitch

“Find the screenshot you remember—even when you don't remember its exact words.”

## Before presenting

- Start with `START.bat` on the laptop, or follow `ORACLE_DEPLOY.md` for Oracle.
- Wait until OCR is ready. Visual/semantic search requires model ready as well.
- Import the six images in `demo-screenshots` if the library is empty. They explicitly say **synthetic demo**; do not present them as real transactions.
- Index beforehand; do not make the audience wait for a cold model start.
- If using Oracle, keep both the server process and laptop SSH-tunnel session open.
- If Oracle setup fails, use the already-verified laptop build instead of rebuilding the stack.

## Presentation flow

1. **Problem:** screenshots get saved, then disappear into an unsearchable pile.
2. **Text:** search `Python installation error`. Open the error screenshot and inspect extracted text.
3. **Meaning:** choose Visual meaning and search `a dark interface with purple buttons`. Explain that the model ranks candidates, not calibrated confidence. Skip this step if OCR-only mode is selected.
4. **Precision:** search `payment INR 850` in Exact text mode. Open the payment screenshot. There is also a separate INR 1,250 sample; do not conflate them.
5. **Trust:** show the actual screenshot, OCR text, and match label; this is retrieval, not a generated chatbot answer.
6. **Control:** reimport the same file to show deduplication, then delete one synthetic item with confirmation. Reimport afterward if you want all six samples for the next run.
7. **Architecture:** browser → FastAPI → OCR + optional image/text embeddings → SQLite/files. One indexing worker; no hosted vector database.
8. **Limitations:** OCR may miss text/currency; semantic search can return irrelevant nearest neighbors. No accuracy percentage is claimed.

## Deployment claim

- Laptop mode: processing/storage on the laptop, subject to the documented unverified network/privacy limitations.
- Oracle mode: processing/storage on your server, reached over an authenticated SSH tunnel. **Screenshots leave the laptop.**
- Do not claim Oracle compatibility or performance was tested until the actual instance has run it.

## Quick failure recovery

- Model still loading: use text mode while waiting; don't click visual search repeatedly.
- Model unavailable: inspect the visible error. Use OCR-only fallback rather than switching inference frameworks during the demo.
- Screenshot processing: wait for Ready before searching it.
- Empty semantic result: try a known indexed sample and inspect status; don't invent a result.
- Tunnel port occupied: stop the laptop's local app or old tunnel before opening the Oracle tunnel on port 8765.
- Retry failed files from the UI. Don't erase `data/` as a generic fix.
