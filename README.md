# P01 · Agentic RAG on GCP + LLM Security

> A bank-policy assistant that answers from internal documents with an agentic RAG pipeline and a full LLM security layer, deployed on Google Cloud Run.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Tests](https://img.shields.io/badge/tests-offline%20%E2%9C%93-brightgreen)
![Status](https://img.shields.io/badge/status-portfolio%20project-informational)

## Overview

Bank staff need fast, trustworthy answers from long policy documents. This project ingests the documents into Qdrant, answers with a LangGraph agent that plans, retrieves and re-ranks before responding, and wraps every request in input/output guardrails, a groundedness check and a tamper-evident audit log. Answer quality is measured with RAGAS against a golden question set.

## Architecture

```mermaid
flowchart LR
    D["Policy docs<br/>local or GCS"] --> I["Ingest<br/>chunk + embed"] --> Q[("Qdrant")]
    U["User<br/>Streamlit / API"] --> G1["Input rails"] --> P["Planner"] --> R["Retriever<br/>+ FlashRank re-rank"] --> A["Responder"]
    Q --> R
    A --> J["Groundedness judge"] --> G2["Output rails"] --> U
    G1 & J & G2 -.-> L["Hash-chained audit log"]
```

## Highlights

- LangGraph agent with planner → retriever → responder nodes and FlashRank re-ranking
- Security layer: input/output guardrails, groundedness judge, optional NVIDIA NeMo Guardrails, hash-chained audit log
- RAGAS evaluation against a golden question set, written to a CSV report
- Pluggable LLM provider (OpenAI, Vertex AI, Databricks or LiteLLM) through one setting
- Cloud Run deployment with Artifact Registry, a dedicated service account and Secret Manager, plus a cleanup script

## Tech stack

| Area | Tools |
|---|---|
| Orchestration | LangGraph, LangChain |
| Retrieval | Qdrant, FlashRank |
| LLMs | Vertex AI Gemini, OpenAI |
| Security | Guardrails, NeMo Guardrails (optional), audit log |
| Evaluation | RAGAS |
| Serving | FastAPI, Streamlit |
| Cloud | GCP Cloud Run, Cloud Storage, Secret Manager, Artifact Registry |

## Repository layout

| Path | Purpose |
|---|---|
| `app/ingest.py` | Phase 1: local or GCS documents → chunks → embeddings → Qdrant |
| `app/graph.py` | Phase 2: LangGraph planner / retriever / responder with re-ranking |
| `app/security.py` | Phase 3: guardrails, groundedness check, audit log, optional NeMo |
| `app/api.py`, `app/ui.py` | FastAPI service and Streamlit chat |
| `eval/` | RAGAS golden set and evaluation script |
| `guardrails_config/` | NeMo Guardrails configuration |
| `deploy/` | Cloud Run deploy and cleanup scripts |
| `libs/aicommon/` | Shared library (see below) |
| `tests/` | Offline tests with fake LLMs and in-memory stores |

## Quick start

Requires Python 3.11+. Copy `.env.example` to `.env` and fill in the provider keys you use.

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

## Tests

The test suite runs fully offline with fake LLMs and in-memory stores, so no API keys or cloud resources are needed.

```bash
make install && make test
```

## Shared library

`libs/aicommon/` is a small shared package used across the series: typed settings, an LLM factory (`LLM_PROVIDER` = `openai`, `vertex`, `databricks` or `litellm`), guardrails, a hash-chained audit log, chunking helpers and Qdrant utilities.

## About

Part of a 13-project series of end-to-end GenAI systems built by [@rsreddy-chereddy](https://github.com/rsreddy-chereddy), following Krish Naik Academy course outlines. All sample data is synthetic.
