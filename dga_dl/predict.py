"""Run a trained model on arbitrary domains (inference / demo)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import numpy as np
import torch

from .data.benign import extract_sld
from .evaluate import load_checkpoint
from .features import encode_batch
from .utils import get_device


def predict_domains(checkpoint: Path, domains: List[str], device=None):
    device = device or get_device()
    model, ckpt, vocab = load_checkpoint(Path(checkpoint), device)
    slds = [extract_sld(d) for d in domains]
    x = torch.from_numpy(encode_batch(slds, vocab, ckpt["max_len"])).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1).cpu().numpy()
    preds = probs.argmax(1)
    class_names = ckpt["class_names"]
    results = []
    for domain, sld, pred, prob in zip(domains, slds, preds, probs):
        results.append(
            {
                "domain": domain,
                "sld": sld,
                "prediction": class_names[pred],
                "confidence": float(prob[pred]),
            }
        )
    return results


def main() -> None:
    p = argparse.ArgumentParser(description="Predict on domains")
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("domains", nargs="*", help="domains to classify")
    p.add_argument("--file", type=Path, help="file with one domain per line")
    p.add_argument("--cpu", action="store_true")
    args = p.parse_args()

    domains = list(args.domains)
    if args.file:
        domains += [l.strip() for l in args.file.read_text().splitlines() if l.strip()]
    if not domains:
        domains = ["google.com", "facebook.com", "kwtoestnessbiophysicalohax.com",
                   "1q2w3e4r5t6y7u.info", "paypal.com"]

    device = torch.device("cpu") if args.cpu else get_device()
    for r in predict_domains(args.checkpoint, domains, device):
        print(f"{r['domain']:45s} -> {r['prediction']:12s} ({r['confidence']:.3f})")


if __name__ == "__main__":
    main()
