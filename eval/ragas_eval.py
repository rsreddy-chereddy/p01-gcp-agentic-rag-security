"""Offline evaluation with RAGAS: faithfulness, answer relevancy, context precision/recall.

Usage: python -m eval.ragas_eval  (needs the API service env vars + an LLM key for the judge)
"""
import json
from pathlib import Path

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

from app.api import get_service


def main():
    golden = json.loads(Path(__file__).with_name("golden.json").read_text())
    svc = get_service()
    rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}
    for item in golden:
        res = svc.graph.invoke({"question": item["question"]})
        rows["question"].append(item["question"])
        rows["answer"].append(res["answer"])
        rows["contexts"].append([d.page_content for d in res.get("documents", [])])
        rows["ground_truth"].append(item["ground_truth"])
    report = evaluate(Dataset.from_dict(rows),
                      metrics=[faithfulness, answer_relevancy, context_precision, context_recall])
    print(report)
    report.to_pandas().to_csv("eval/ragas_report.csv", index=False)


if __name__ == "__main__":
    main()
