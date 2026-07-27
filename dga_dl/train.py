"""Train a DGA detection (binary) or classification (multiclass) model."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from .datasets import DomainDataset, load_label_map, make_loader
from .features import DEFAULT_MAX_LEN, build_vocab
from .models import build_model
from .utils import count_parameters, get_device, plot_history, set_seed

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: Optional[torch.optim.Optimizer] = None,
) -> tuple[float, float]:
    train = optimizer is not None
    model.train(train)
    total_loss, correct, total = 0.0, 0, 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        with torch.set_grad_enabled(train):
            logits = model(x)
            loss = criterion(logits, y)
            if train:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
        total_loss += loss.item() * x.size(0)
        correct += (logits.argmax(1) == y).sum().item()
        total += x.size(0)
    return total_loss / total, correct / total


def _class_weights(dataset: DomainDataset, num_classes: int) -> torch.Tensor:
    counts = np.bincount(dataset.targets.numpy(), minlength=num_classes).astype(float)
    counts[counts == 0] = 1.0
    weights = counts.sum() / (num_classes * counts)
    return torch.tensor(weights, dtype=torch.float32)


def train_model(
    task: str,
    model_name: str,
    data_dir: Path,
    out_dir: Path,
    epochs: int = 12,
    batch_size: int = 256,
    lr: float = 1e-3,
    max_len: int = DEFAULT_MAX_LEN,
    patience: int = 4,
    seed: int = 42,
    use_class_weights: bool = True,
    model_kwargs: Optional[Dict] = None,
    device: Optional[torch.device] = None,
) -> Dict:
    set_seed(seed)
    device = device or get_device()
    vocab = build_vocab()
    model_kwargs = dict(model_kwargs or {})

    label_map = None
    if task == "multiclass":
        label_map = load_label_map(data_dir / "label_map.json")
        num_classes = len(label_map)
        class_names = [c for c, _ in sorted(label_map.items(), key=lambda kv: kv[1])]
    else:
        num_classes = 2
        class_names = ["benign", "dga"]

    train_ds = DomainDataset(data_dir / "train.csv", task, vocab, max_len, label_map)
    val_ds = DomainDataset(data_dir / "val.csv", task, vocab, max_len, label_map)
    train_loader = make_loader(train_ds, batch_size, shuffle=True)
    val_loader = make_loader(val_ds, batch_size, shuffle=False)

    model = build_model(model_name, vocab.size, num_classes, pad_idx=vocab.pad_idx,
                        **model_kwargs).to(device)

    weight = None
    if use_class_weights:
        weight = _class_weights(train_ds, num_classes).to(device)
    criterion = nn.CrossEntropyLoss(weight=weight)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    print(f"[{task}/{model_name}] params={count_parameters(model):,} "
          f"train={len(train_ds):,} val={len(val_ds):,} device={device}")

    history: Dict[str, List[float]] = {
        "train_loss": [], "val_loss": [], "train_acc": [], "val_acc": []
    }
    best_val, best_state, wait, best_epoch = float("inf"), None, 0, 0
    for epoch in range(1, epochs + 1):
        t0 = time.time()
        tr_loss, tr_acc = _run_epoch(model, train_loader, criterion, device, optimizer)
        va_loss, va_acc = _run_epoch(model, val_loader, criterion, device)
        history["train_loss"].append(tr_loss)
        history["val_loss"].append(va_loss)
        history["train_acc"].append(tr_acc)
        history["val_acc"].append(va_acc)
        print(f"  epoch {epoch:2d}/{epochs}  "
              f"train_loss={tr_loss:.4f} acc={tr_acc:.4f}  "
              f"val_loss={va_loss:.4f} acc={va_acc:.4f}  ({time.time()-t0:.1f}s)")
        if va_loss < best_val - 1e-4:
            best_val, best_epoch, wait = va_loss, epoch, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            wait += 1
            if wait >= patience:
                print(f"  early stopping at epoch {epoch} (best={best_epoch})")
                break

    if best_state is not None:
        model.load_state_dict(best_state)

    out_dir.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "model_state": model.state_dict(),
        "model_name": model_name,
        "task": task,
        "num_classes": num_classes,
        "max_len": max_len,
        "model_kwargs": model_kwargs,
        "class_names": class_names,
        "label_map": label_map,
        "vocab_itos": vocab.itos,
    }
    torch.save(checkpoint, out_dir / "model.pt")
    with (out_dir / "history.json").open("w") as fh:
        json.dump(history, fh, indent=2)
    plot_history(history, out_dir / "history.png")
    print(f"  saved checkpoint -> {out_dir/'model.pt'}")
    return {"history": history, "best_epoch": best_epoch, "checkpoint": out_dir / "model.pt"}


def main() -> None:
    p = argparse.ArgumentParser(description="Train a DGA model")
    p.add_argument("--task", choices=["binary", "multiclass"], default="binary")
    p.add_argument("--model", default="cnn", help="cnn | lstm | cnn_lstm")
    p.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    p.add_argument("--out-dir", type=Path, default=None)
    p.add_argument("--epochs", type=int, default=12)
    p.add_argument("--batch-size", type=int, default=256)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--max-len", type=int, default=DEFAULT_MAX_LEN)
    p.add_argument("--patience", type=int, default=4)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--no-class-weights", action="store_true")
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()

    out_dir = args.out_dir or (REPO_ROOT / "runs" / f"{args.task}_{args.model}")
    device = torch.device("cpu") if args.cpu else get_device()
    train_model(
        task=args.task,
        model_name=args.model,
        data_dir=args.data_dir,
        out_dir=out_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        max_len=args.max_len,
        patience=args.patience,
        seed=args.seed,
        use_class_weights=not args.no_class_weights,
        device=device,
    )


if __name__ == "__main__":
    main()
