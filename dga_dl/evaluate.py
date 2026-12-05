"""Evaluate a trained DGA model on the test split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import torch

from .datasets import DomainDataset, make_loader
from .features import Vocab
from .models import build_model
from .utils import (
    binary_metrics,
    get_device,
    multiclass_metrics,
    plot_confusion_matrix,
    plot_roc_curve,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_checkpoint(path: Path, device: torch.device):
    ckpt = torch.load(path, map_location=device, weights_only=False)
    itos = ckpt["vocab_itos"]
    vocab = Vocab(stoi={ch: i for i, ch in enumerate(itos)}, itos=itos)
    model = build_model(
        ckpt["model_name"], vocab.size, ckpt["num_classes"],
        pad_idx=vocab.pad_idx, **ckpt["model_kwargs"],
    ).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model, ckpt, vocab


@torch.no_grad()
def _predict(model, loader, device) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    all_logits, all_targets = [], []
    for x, y in loader:
        logits = model(x.to(device))
        all_logits.append(logits.cpu())
        all_targets.append(y)
    logits = torch.cat(all_logits)
    targets = torch.cat(all_targets).numpy()
    probs = torch.softmax(logits, dim=1).numpy()
    preds = probs.argmax(1)
    return targets, preds, probs


def evaluate(
    checkpoint: Path, data_dir: Path, out_dir: Path, device: torch.device | None = None
) -> Dict:
    device = device or get_device()
    model, ckpt, vocab = load_checkpoint(checkpoint, device)
    task = ckpt["task"]
    class_names = ckpt["class_names"]
    label_map = ckpt.get("label_map")

    test_ds = DomainDataset(
        data_dir / "test.csv", task, vocab, ckpt["max_len"], label_map
    )
    loader = make_loader(test_ds, batch_size=512, shuffle=False)
    targets, preds, probs = _predict(model, loader, device)

    out_dir.mkdir(parents=True, exist_ok=True)
    results: Dict = {"task": task, "model": ckpt["model_name"]}

    if task == "binary":
        results["metrics"] = binary_metrics(targets, preds, probs[:, 1])
        plot_roc_curve(
            targets, probs[:, 1], out_dir / "roc.png",
            title=f"ROC — {ckpt['model_name']} (binary)",
        )
    else:
        results["metrics"] = multiclass_metrics(targets, preds)
        from sklearn.metrics import classification_report

        report = classification_report(
            targets, preds, labels=list(range(len(class_names))),
            target_names=class_names, zero_division=0, output_dict=True,
        )
        results["per_class"] = report
        with (out_dir / "classification_report.txt").open("w") as fh:
            fh.write(
                classification_report(
                    targets, preds, labels=list(range(len(class_names))),
                    target_names=class_names, zero_division=0,
                )
            )

    plot_confusion_matrix(
        targets, preds, class_names, out_dir / "confusion_matrix.png",
        normalize=True, title=f"Confusion matrix — {ckpt['model_name']} ({task})",
    )
    with (out_dir / "metrics.json").open("w") as fh:
        json.dump(results, fh, indent=2)

    print(f"[{task}/{ckpt['model_name']}] test metrics:")
    for k, v in results["metrics"].items():
        print(f"  {k:16s}: {v:.4f}")
    print(f"  artifacts -> {out_dir}")
    return results


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluate a DGA model")
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    p.add_argument("--out-dir", type=Path, default=None)
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()
    out_dir = args.out_dir or args.checkpoint.parent / "eval"
    device = torch.device("cpu") if args.cpu else get_device()
    evaluate(args.checkpoint, args.data_dir, out_dir, device)


if __name__ == "__main__":
    main()
