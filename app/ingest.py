"""Phase 1 - data ingestion: read docs (local folder or GCS bucket) -> parse -> chunk -> embed -> Qdrant.

Usage:
    python -m app.ingest --path data/sample
    python -m app.ingest --gcs-bucket my-bucket --prefix policies/
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from aicommon import get_embeddings, get_settings, load_and_chunk
from aicommon.vectorstore import get_qdrant_store


def download_from_gcs(bucket: str, prefix: str, dest: Path) -> Path:
    from google.cloud import storage
    client = storage.Client()
    for blob in client.list_blobs(bucket, prefix=prefix):
        if blob.name.endswith("/"):
            continue
        target = dest / Path(blob.name).name
        blob.download_to_filename(target)
    return dest


def ingest(path: str | Path, embeddings=None, url: str | None = None):
    s = get_settings()
    docs = load_and_chunk(path, extra_metadata={"collection": s.qdrant_collection})
    if not docs:
        raise SystemExit(f"No .pdf/.md/.txt files found in {path}")
    store = get_qdrant_store(embeddings or get_embeddings(), s.qdrant_collection,
                             url=url or s.qdrant_url, api_key=s.qdrant_api_key, docs=docs)
    print(f"Ingested {len(docs)} chunks into '{s.qdrant_collection}'")
    return store


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="data/sample")
    ap.add_argument("--gcs-bucket")
    ap.add_argument("--prefix", default="")
    a = ap.parse_args()
    if a.gcs_bucket:
        with tempfile.TemporaryDirectory() as tmp:
            ingest(download_from_gcs(a.gcs_bucket, a.prefix, Path(tmp)))
    else:
        ingest(a.path)


if __name__ == "__main__":
    main()
