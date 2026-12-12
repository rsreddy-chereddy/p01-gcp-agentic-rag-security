# P01 · Agentic RAG on GCP + LLM Security

Bank-policy assistant: documents → Qdrant → LangGraph (planner → retriever + FlashRank → responder)
→ security layer (input/output rails, groundedness judge, audit) → FastAPI + Streamlit → Cloud Run.

```bash
pip install -e libs/aicommon[all] && pip install -r requirements.txt
cp .env.example .env                       # fill GCP + Qdrant values
python -m app.ingest --path data/sample    # or --gcs-bucket <bucket>
uvicorn app.api:app --port 8080            # API
API_URL=http://localhost:8080 streamlit run app/ui.py
python -m eval.ragas_eval                  # RAGAS report -> eval/ragas_report.csv
PYTHONPATH=. pytest -q tests               # offline tests
PROJECT_ID=... QDRANT_URL=... bash deploy/deploy_cloud_run.sh   # from repo root
bash deploy/cleanup.sh
```
| File | Purpose |
|---|---|
| `app/ingest.py` | Phase 1: local/GCS docs → chunks → embeddings → Qdrant |
| `app/graph.py` | Phase 2: LangGraph planner/retriever/responder with re-ranking |
| `app/security.py` | Phase 3: guardrails, groundedness check, audit log, optional NeMo |
| `app/api.py`, `app/ui.py` | FastAPI service and Streamlit chat |
| `eval/` | RAGAS golden set and evaluation script |
| `deploy/` | Cloud Run deploy (Artifact Registry, service account, Secret Manager) and cleanup |

---
Part of a set of 13 GenAI end-to-end projects, written from Krish Naik Academy course outlines.
`libs/aicommon/` is the shared library (settings, LLM factory with `LLM_PROVIDER` = openai, vertex,
databricks or litellm, guardrails, hash-chained audit log, chunking, Qdrant helpers).

Run the offline tests (fake LLMs, in-memory stores): `make install && make test`
