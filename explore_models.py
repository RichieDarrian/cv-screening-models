"""Model exploration after the Inkremen 1 review (catatan Bapak Jeffrey, 17 Desember 2026).

Compares the final model (LR, R1) with three richer representations under the
same protocol as the notebook: the same 80/20 split, stratified 5-fold CV on the
training set scored by macro F1, the test set used once, McNemar against LR, the
corrected resampled t-test on paired fold scores, and the time to score one CV.

  E0  LR + word TF-IDF + one-hot position (final model, R1)
  E1  E0 + character n-grams (char_wb 3-5)
  E2  LR + Sentence-BERT embedding (all-MiniLM-L6-v2, chunked) + one-hot position
  E3  LR + word TF-IDF + Sentence-BERT embedding + one-hot position

Adoption rule (decided before running): a candidate replaces LR only if its CV
macro F1 is at least 0.02 higher, it is significantly better than LR on the test
set (McNemar p < 0.05), it scores one CV in under 30 seconds, and word-level SHAP
explanations still work. Writes results/exploration/exploration_results.csv.

Usage:  python explore_models.py
"""
from __future__ import annotations

import json
import os
import time
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from cvmodel import SEED
from cvmodel import preprocessing as prep
from cvmodel.evaluation import classification_metrics, mcnemar
from cvmodel.features import SegmentTfidfVectorizer, _split

warnings.filterwarnings("ignore")
OUT = "results/exploration"
os.makedirs(OUT, exist_ok=True)
K = 5
SBERT_DIR = "all-MiniLM-L6-v2"
EMB_CACHE = "cache/sbert_embeddings.npy"


def word_tfidf():
    # best R1 setting from the notebook search (Tabel 4.x): (1,2)-grams inside a segment, min_df 5, 20k terms
    return SegmentTfidfVectorizer(analyzer="word", tokenizer=_split, preprocessor=None, lowercase=False,
                                  token_pattern=None, ngram_range=(1, 2), min_df=5, max_features=20_000,
                                  sublinear_tf=True, dtype=np.float32)


def role_onehot():
    return OneHotEncoder(handle_unknown="ignore", dtype=np.float32)


def corrected_t(a, b):
    d = np.asarray(a) - np.asarray(b)
    if d.var(ddof=1) == 0:
        return 0.0, 1.0
    t = d.mean() / np.sqrt((1 / K + 1 / (K - 1)) * d.var(ddof=1))
    return float(t), float(2 * stats.t.sf(abs(t), K - 1))


def load_data():
    df = pd.read_parquet("cache/preprocessed.parquet")
    df, _ = prep.drop_templated_reasons(df)
    if os.path.exists(EMB_CACHE):
        emb = np.load(EMB_CACHE)
    else:
        from cvmodel.embedding import SbertEmbedder
        emb = SbertEmbedder(SBERT_DIR, device="cpu").encode(df["resume_anon"].tolist(), batch_size=32)
        np.save(EMB_CACHE, emb)
    assert len(emb) == len(df)
    ecols = [f"e{i}" for i in range(emb.shape[1])]
    df = pd.concat([df.reset_index(drop=True), pd.DataFrame(emb, columns=ecols)], axis=1)
    tr, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)
    return tr.reset_index(drop=True), te.reset_index(drop=True), ecols


def candidates(ecols):
    lr = lambda: LogisticRegression(max_iter=3000, solver="liblinear", random_state=SEED)
    return {
        "E0": (Pipeline([("features", ColumnTransformer([("tfidf", word_tfidf(), "text_tfidf"),
                                                        ("pos", role_onehot(), ["role"])])),
                         ("clf", lr())]), {"clf__C": [10]}),
        "E1": (Pipeline([("features", ColumnTransformer([
                    ("tfidf", word_tfidf(), "text_tfidf"),
                    ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=5,
                                             max_features=50_000, sublinear_tf=True, dtype=np.float32), "text_tfidf"),
                    ("pos", role_onehot(), ["role"])])),
                ("clf", lr())]), {"clf__C": [1, 10]}),
        "E2": (Pipeline([("features", ColumnTransformer([("sbert", StandardScaler(), ecols),
                                                        ("pos", role_onehot(), ["role"])])),
                         ("clf", lr())]), {"clf__C": [0.01, 0.1, 1]}),
        "E3": (Pipeline([("features", ColumnTransformer([("tfidf", word_tfidf(), "text_tfidf"),
                                                        ("sbert", StandardScaler(), ecols),
                                                        ("pos", role_onehot(), ["role"])])),
                         ("clf", lr())]), {"clf__C": [0.1, 1, 10]}),
    }


def seconds_per_cv(name, model, te, ecols, n=100):
    """Time to score one CV, one at a time, including the SBERT embedding when the model needs it."""
    sample = te.head(n)
    emb = None
    if name in ("E2", "E3"):
        from cvmodel.embedding import SbertEmbedder
        emb = SbertEmbedder(SBERT_DIR, device="cpu")
    t0 = time.perf_counter()
    for i in range(len(sample)):
        row = sample.iloc[[i]].copy()
        if emb is not None:
            row.loc[:, ecols] = emb.encode([row["resume_anon"].iloc[0]])
        model.predict_proba(row)
    return (time.perf_counter() - t0) / len(sample)


def finalize_like_notebook(best, tr):
    """Same rule as cvmodel.training.finalize: keep Platt scaling only if it lowers the Brier score
    on a 20% validation slice of the training data. The final LR model was built this way, so the
    test scores of E0-E3 stay comparable with Tabel 4.x."""
    best = Pipeline(best.steps)
    cal = lambda: Pipeline([("features", clone(best.named_steps["features"])),
                            ("clf", CalibratedClassifierCV(clone(best.named_steps["clf"]), method="sigmoid", cv=K))])
    a, b = train_test_split(tr, test_size=0.2, stratify=tr["y"], random_state=SEED)
    b_raw = brier_score_loss(b["y"], clone(best).fit(a, a["y"]).predict_proba(b)[:, 1])
    b_cal = brier_score_loss(b["y"], cal().fit(a, a["y"]).predict_proba(b)[:, 1])
    use_cal = bool(b_cal < b_raw)
    return (cal() if use_cal else clone(best)).fit(tr, tr["y"].values), use_cal


def main():
    tr, te, ecols = load_data()
    cv = StratifiedKFold(n_splits=K, shuffle=True, random_state=SEED)
    rows, preds = [], {}
    for name, (pipe, grid) in candidates(ecols).items():
        t0 = time.time()
        search = GridSearchCV(pipe, grid, scoring="f1_macro", cv=cv, n_jobs=1, refit=True)
        search.fit(tr, tr["y"].values)
        i = search.best_index_
        folds = [float(search.cv_results_[f"split{k}_test_score"][i]) for k in range(K)]
        model, calib = finalize_like_notebook(search.best_estimator_, tr)
        proba = model.predict_proba(te)[:, 1]
        m = classification_metrics(te["y"].values, proba, 0.5)
        preds[name] = (proba >= 0.5).astype(int)
        rows.append({"model": name, "best_params": json.dumps(search.best_params_),
                     "cv_macro_f1": float(search.cv_results_["mean_test_score"][i]),
                     "cv_std": float(search.cv_results_["std_test_score"][i]), "folds": folds,
                     "test_macro_f1": m["macro_f1"], "test_accuracy": m["accuracy"], "test_roc_auc": m["roc_auc"],
                     "fit_minutes": (time.time() - t0) / 60,
                     "calibrated": calib,
                     "seconds_per_cv": seconds_per_cv(name, model, te, ecols)})
        joblib.dump(model, f"{OUT}/{name}.joblib", compress=3)
        print(name, rows[-1]["cv_macro_f1"], rows[-1]["test_macro_f1"], flush=True)
    res = pd.DataFrame(rows).set_index("model")
    base = res.loc["E0"]
    for name in res.index:
        t, p = corrected_t(res.loc[name, "folds"], base["folds"])
        mc = mcnemar(te["y"].values, preds["E0"], preds[name])
        res.loc[name, ["cv_gain", "t_vs_E0", "p_t_vs_E0", "mcnemar_n01", "mcnemar_n10", "mcnemar_p"]] = [
            res.loc[name, "cv_macro_f1"] - base["cv_macro_f1"], t, p, mc["n01"], mc["n10"], mc["p_value"]]
    # E0 explains every feature as a word or phrase. E1 adds character pieces and E3 adds 384 embedding
    # dimensions, so only their word part can still be shown as words. E2 has no word features at all.
    res["word_shap"] = res.index.map({"E0": "full", "E1": "partial", "E2": "none", "E3": "partial"})
    res["adopt"] = ((res["cv_gain"] >= 0.02) & (res["mcnemar_p"] < 0.05) & (res["seconds_per_cv"] < 30)
                    & (res["word_shap"] != "none"))
    res.to_csv(f"{OUT}/exploration_results.csv")
    pd.DataFrame({"y": te["y"].values, **{k: v for k, v in preds.items()}}).to_csv(f"{OUT}/test_predictions.csv",
                                                                                     index=False)
    print(res.drop(columns=["folds"]).round(4).to_string())


if __name__ == "__main__":
    main()
