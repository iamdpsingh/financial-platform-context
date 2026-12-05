"""Reproducible ML/DL/GBDT alpha experiments (HistGradientBoosting, RandomForest, Ridge, PyTorch MLP)."""

import numpy as np
import torch
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge

from .common import digest


def run_ml_experiment(request: dict) -> dict:
    """Train and evaluate a causal tabular alpha model on strict chronological train/val/test splits."""
    features = np.asarray(request["features"], dtype=float)
    targets = np.asarray(request["targets"], dtype=float)
    feature_names = list(request["feature_names"])
    model_type = request.get("model_type", "hist_gbm")
    seed = int(request.get("seed", 42))

    if (
        features.ndim != 2
        or len(features) != len(targets)
        or features.shape[1] != len(feature_names)
    ):
        raise ValueError("Aligned 2D features, 1D targets, and feature_names required")
    n = len(targets)
    if n < 30:
        raise ValueError("At least 30 rows required for chronological train/val/test experiment")

    train_end = int(request.get("train_end", int(0.6 * n)))
    val_end = int(request.get("val_end", int(0.8 * n)))
    if not (10 <= train_end < val_end < n):
        raise ValueError("Invalid chronological split indices")

    x_tr, y_tr = features[:train_end], targets[:train_end]
    x_va, y_va = features[train_end:val_end], targets[train_end:val_end]
    x_te, y_te = features[val_end:], targets[val_end:]

    mean = np.mean(x_tr, axis=0)
    scale = np.where(np.std(x_tr, axis=0) > 1e-12, np.std(x_tr, axis=0), 1.0)
    x_tr_s = (x_tr - mean) / scale
    x_va_s = (x_va - mean) / scale
    x_te_s = (x_te - mean) / scale

    exported_artifact = None
    if model_type == "hist_gbm":
        reg = HistGradientBoostingRegressor(
            max_iter=int(request.get("max_iter", 60)),
            max_depth=int(request.get("max_depth", 4)),
            learning_rate=float(request.get("learning_rate", 0.08)),
            random_state=seed,
        )
        reg.fit(x_tr, y_tr)
        pred_va = reg.predict(x_va)
        pred_te = reg.predict(x_te)
    elif model_type == "random_forest":
        reg = RandomForestRegressor(
            n_estimators=int(request.get("n_estimators", 25)),
            max_depth=int(request.get("max_depth", 4)),
            random_state=seed,
        )
        reg.fit(x_tr, y_tr)
        pred_va = reg.predict(x_va)
        pred_te = reg.predict(x_te)
    elif model_type == "ridge":
        reg = Ridge(alpha=float(request.get("alpha", 1.0)))
        reg.fit(x_tr_s, y_tr)
        pred_va = reg.predict(x_va_s)
        pred_te = reg.predict(x_te_s)
        exported_artifact = {
            "format": "finplatform-model-v2",
            "framework": "linear_v1",
            "weights_payload": {"weights": reg.coef_.tolist(), "bias": float(reg.intercept_)},
        }
    elif model_type == "pytorch_mlp":
        torch.manual_seed(seed)
        hidden = int(request.get("hidden", 16))
        epochs = int(request.get("epochs", 80))
        lr = float(request.get("lr", 0.02))
        net = torch.nn.Sequential(
            torch.nn.Linear(features.shape[1], hidden),
            torch.nn.Tanh(),
            torch.nn.Linear(hidden, 1),
        )
        opt = torch.optim.Adam(net.parameters(), lr=lr)
        tx_tr = torch.tensor(x_tr_s, dtype=torch.float32)
        ty_tr = torch.tensor(y_tr[:, None], dtype=torch.float32)
        for _ in range(epochs):
            opt.zero_grad()
            loss = torch.mean((net(tx_tr) - ty_tr) ** 2)
            loss.backward()
            opt.step()
        with torch.no_grad():
            pred_va = net(torch.tensor(x_va_s, dtype=torch.float32)).squeeze(-1).numpy()
            pred_te = net(torch.tensor(x_te_s, dtype=torch.float32)).squeeze(-1).numpy()
        exported_artifact = {
            "format": "finplatform-model-v2",
            "framework": "pytorch_mlp",
            "weights_payload": {
                "activation": "tanh",
                "layers": [
                    {
                        "weight": net[0].weight.detach().tolist(),
                        "bias": net[0].bias.detach().tolist(),
                    },
                    {
                        "weight": net[2].weight.detach().tolist(),
                        "bias": net[2].bias.detach().tolist(),
                    },
                ],
            },
        }
    else:
        raise ValueError(f"Unsupported model_type '{model_type}'")

    def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
        mse = float(np.mean((y_true - y_pred) ** 2))
        ic_raw = float(spearmanr(y_true, y_pred).statistic)
        ic = 0.0 if np.isnan(ic_raw) else ic_raw
        dir_acc = float(np.mean((y_true >= 0) == (y_pred >= 0)))
        return {"mse": mse, "spearman_ic": ic, "directional_accuracy": dir_acc}

    return {
        "action": "ml-experiment",
        "model_type": model_type,
        "seed": seed,
        "splits": {"train_end": train_end, "val_end": val_end, "total": n},
        "train_digest": digest(x_tr.tolist()),
        "validation_metrics": metrics(y_va, pred_va),
        "test_metrics": metrics(y_te, pred_te),
        "exported_artifact": exported_artifact,
    }
