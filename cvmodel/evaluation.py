"""Evaluation: metrics, McNemar test, per-role fairness (subbab 2.1.13-2.1.14, 3.3.9, 3.3.11)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classification_metrics(y_true, proba, threshold: float = 0.5) -> dict:
    y_pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_select": precision_score(y_true, y_pred, zero_division=0),
        "recall_select": recall_score(y_true, y_pred, zero_division=0),
        "f1_select": f1_score(y_true, y_pred, pos_label=1, zero_division=0),
        "f1_reject": f1_score(y_true, y_pred, pos_label=0, zero_division=0),
        "macro_f1": f1_score(y_true, y_pred, average="macro"),  # Persamaan 2.18
        "roc_auc": roc_auc_score(y_true, proba),
        "brier": brier_score_loss(y_true, proba),
        "TP": int(tp), "TN": int(tn), "FP": int(fp), "FN": int(fn),
    }


def mcnemar(y_true, pred_a, pred_b) -> dict:
    """McNemar test with continuity correction (Persamaan 2.19).

    n01 = A wrong & B right, n10 = A right & B wrong.
    """
    y_true, pred_a, pred_b = map(np.asarray, (y_true, pred_a, pred_b))
    a_ok, b_ok = pred_a == y_true, pred_b == y_true
    n01 = int(np.sum(~a_ok & b_ok))
    n10 = int(np.sum(a_ok & ~b_ok))
    if n01 + n10 == 0:
        return {"n01": n01, "n10": n10, "chi2": 0.0, "p_value": 1.0}
    stat = (abs(n01 - n10) - 1) ** 2 / (n01 + n10)
    return {"n01": n01, "n10": n10, "chi2": float(stat), "p_value": float(chi2.sf(stat, df=1))}


def per_role_macro_f1(roles, y_true, y_pred, min_n: int = 1) -> pd.DataFrame:
    df = pd.DataFrame({"role": roles, "y": y_true, "p": y_pred})
    rows = []
    for r, g in df.groupby("role"):
        if len(g) < min_n:
            continue
        rows.append({
            "role": r,
            "n_test": len(g),
            "macro_f1": f1_score(g["y"], g["p"], average="macro", labels=[0, 1], zero_division=0),
            "accuracy": accuracy_score(g["y"], g["p"]),
        })
    return pd.DataFrame(rows).sort_values("macro_f1").reset_index(drop=True)
