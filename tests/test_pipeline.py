"""End-to-end smoke test of train -> evaluate -> predict (offline, tiny data)."""

import torch

from dga_dl.evaluate import evaluate
from dga_dl.predict import predict_domains
from dga_dl.train import train_model


def test_train_eval_predict_binary(tiny_dataset, tmp_path):
    out_dir = tmp_path / "run"
    train_model(
        task="binary",
        model_name="cnn",
        data_dir=tiny_dataset,
        out_dir=out_dir,
        epochs=2,
        batch_size=64,
        patience=5,
        device=torch.device("cpu"),
    )
    ckpt = out_dir / "model.pt"
    assert ckpt.exists()

    results = evaluate(ckpt, tiny_dataset, out_dir / "eval", device=torch.device("cpu"))
    assert 0.0 <= results["metrics"]["accuracy"] <= 1.0
    assert (out_dir / "eval" / "confusion_matrix.png").exists()

    preds = predict_domains(ckpt, ["google.com", "asdkjfhqwe.com"], device=torch.device("cpu"))
    assert len(preds) == 2
    assert all(p["prediction"] in ("benign", "dga") for p in preds)


def test_train_multiclass(tiny_dataset, tmp_path):
    out_dir = tmp_path / "mc"
    train_model(
        task="multiclass",
        model_name="cnn_lstm",
        data_dir=tiny_dataset,
        out_dir=out_dir,
        epochs=2,
        batch_size=64,
        patience=5,
        device=torch.device("cpu"),
    )
    results = evaluate(
        out_dir / "model.pt", tiny_dataset, out_dir / "eval", device=torch.device("cpu")
    )
    assert "macro_f1" in results["metrics"]
