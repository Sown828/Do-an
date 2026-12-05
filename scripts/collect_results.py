"""Collect metrics from all runs into a single summary (JSON + Markdown table)."""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS = REPO_ROOT / "runs"
OUT = REPO_ROOT / "reports"


def _load(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def main() -> None:
    summary = {"binary": [], "multiclass": []}

    for task in ("binary", "multiclass"):
        for model in ("cnn", "lstm", "cnn_lstm"):
            m = _load(RUNS / f"{task}_{model}" / "eval" / "metrics.json")
            if m:
                summary[task].append({"model": model, **m["metrics"]})
        b = _load(RUNS / "baseline" / task / "metrics.json")
        if b:
            summary[task].append({"model": "random_forest", **b["metrics"]})

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results_summary.json").write_text(json.dumps(summary, indent=2))

    lines = ["# Kết quả thực nghiệm\n"]
    lines.append("## Bài toán phát hiện (binary)\n")
    lines.append("| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |")
    lines.append("|---|---|---|---|---|---|")
    for r in summary["binary"]:
        lines.append(
            f"| {r['model']} | {r.get('accuracy',0):.4f} | {r.get('precision',0):.4f} "
            f"| {r.get('recall',0):.4f} | {r.get('f1',0):.4f} | {r.get('roc_auc',float('nan')):.4f} |"
        )
    lines.append("\n## Bài toán phân loại họ (multiclass)\n")
    lines.append("| Model | Accuracy | Macro-P | Macro-R | Macro-F1 | Weighted-F1 |")
    lines.append("|---|---|---|---|---|---|")
    for r in summary["multiclass"]:
        lines.append(
            f"| {r['model']} | {r.get('accuracy',0):.4f} | {r.get('macro_precision',0):.4f} "
            f"| {r.get('macro_recall',0):.4f} | {r.get('macro_f1',0):.4f} | {r.get('weighted_f1',0):.4f} |"
        )
    (OUT / "results_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nWritten -> {OUT/'results_summary.json'} and results_summary.md")


if __name__ == "__main__":
    main()
