"""Model zoo, hyperparameter search and calibration (subbab 3.3.5, Tabel 3.6)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from xgboost import XGBClassifier

from . import SEED
from .features import columns_for, make_features

MODEL_NAMES = ["LR", "LinearSVM", "RF", "XGBoost"]

# ---- Tabel 3.6 -------------------------------------------------------------
TFIDF_SPACE = {
    "features__tfidf__ngram_range": [(1, 1), (1, 2)],
    "features__tfidf__min_df": [2, 5],
    "features__tfidf__max_features": [20_000, 50_000],
    "features__tfidf__sublinear_tf": [True],
}
MODEL_SPACE = {
    # penalty is L2, the sklearn default (passing penalty= is deprecated from sklearn 1.8)
    "LR": {"clf__C": [0.01, 0.1, 1, 10], "clf__solver": ["liblinear"]},
    "LinearSVM": {"clf__C": [0.01, 0.1, 1, 10]},  # Platt scaling (5-fold) applied after the search
    "RF": {
        "clf__n_estimators": [200, 500],
        "clf__max_depth": [None, 30],
        "clf__min_samples_leaf": [1, 2],
        "clf__max_features": ["sqrt"],
    },
    "XGBoost": {
        "clf__n_estimators": [200, 500],
        "clf__max_depth": [4, 6, 8],
        "clf__learning_rate": [0.05, 0.1],
        "clf__subsample": [0.8],
        "clf__colsample_bytree": [0.8],
        "clf__reg_lambda": [1, 5],
    },
}
SEARCH_TYPE = {"LR": "grid", "LinearSVM": "grid", "RF": "random", "XGBoost": "random"}
N_RANDOM_ITER = 30
CV_FOLDS = 5


def base_estimator(name: str, n_jobs: int = -1):
    if name == "LR":
        return LogisticRegression(max_iter=2000, random_state=SEED)
    if name == "LinearSVM":
        return LinearSVC(dual="auto", max_iter=5000, random_state=SEED)
    if name == "RF":
        return RandomForestClassifier(random_state=SEED, n_jobs=n_jobs)
    if name == "XGBoost":
        return XGBClassifier(
            tree_method="hist", eval_metric="logloss", random_state=SEED, n_jobs=n_jobs, verbosity=0
        )
    raise ValueError(name)


def make_pipeline(name: str, representation: str = "R1", memory=None) -> Pipeline:
    return Pipeline([("features", make_features(representation)), ("clf", base_estimator(name))], memory=memory)


@dataclass
class SearchResult:
    name: str
    representation: str
    search: object
    best_params: dict
    cv_mean: float
    cv_std: float
    seconds: float
    fold_scores: list = field(default_factory=list)  # macro F1 of the best setting on each CV fold
    calibration: dict = field(default_factory=dict)
    model: Pipeline | None = None


def run_search(
    name: str,
    X: pd.DataFrame,
    y: np.ndarray,
    representation: str = "R1",
    memory=None,
    n_iter: int = N_RANDOM_ITER,
    n_jobs: int = -1,
    verbose: int = 1,
    space_override: dict | None = None,
) -> SearchResult:
    """Stratified 5-fold CV search on the training set, scored by macro F1."""
    pipe = make_pipeline(name, representation, memory)
    space = {**TFIDF_SPACE, **MODEL_SPACE[name], **(space_override or {})}
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED)
    # tree models parallelise internally; LR/SVM parallelise across CV fits
    search_jobs = n_jobs if name in ("LR", "LinearSVM") else 1
    common = dict(scoring="f1_macro", cv=cv, n_jobs=search_jobs, refit=True, verbose=verbose,
                  return_train_score=False, error_score="raise")
    if SEARCH_TYPE[name] == "grid":
        search = GridSearchCV(pipe, space, **common)
    else:
        search = RandomizedSearchCV(pipe, space, n_iter=n_iter, random_state=SEED, **common)

    t0 = time.time()
    search.fit(X[columns_for(representation)], y)
    i = search.best_index_
    return SearchResult(
        name=name,
        representation=representation,
        search=search,
        best_params=search.best_params_,
        cv_mean=float(search.cv_results_["mean_test_score"][i]),
        cv_std=float(search.cv_results_["std_test_score"][i]),
        seconds=time.time() - t0,
        fold_scores=[float(search.cv_results_[f"split{k}_test_score"][i]) for k in range(CV_FOLDS)],
    )


def _calibrated(pipe: Pipeline) -> Pipeline:
    return Pipeline([
        ("features", clone(pipe.named_steps["features"])),
        ("clf", CalibratedClassifierCV(clone(pipe.named_steps["clf"]), method="sigmoid", cv=CV_FOLDS)),
    ])


def finalize(res: SearchResult, X: pd.DataFrame, y: np.ndarray) -> SearchResult:
    """Decide on calibration and fit the final model on the whole training set.

    * LinearSVM has no predict_proba, so it is always Platt-scaled (sigmoid, 5-fold).
    * LR / RF / XGBoost: compare Brier score (Persamaan 2.12) of the raw model and
      its Platt-scaled version on a stratified 20% validation slice of the
      *training* data (the test set is never touched). Keep the calibrated
      version only if it has the lower Brier score.
    """
    cols = columns_for(res.representation)
    best = res.search.best_estimator_  # already refit on the full training set
    best = Pipeline(best.steps)        # drop the joblib memory so the saved model is self-contained

    if res.name == "LinearSVM":
        final = _calibrated(best).fit(X[cols], y)
        res.calibration = {"calibrated": True, "reason": "LinearSVC has no probabilities -> Platt scaling"}
        res.model = final
        return res

    X_a, X_b, y_a, y_b = train_test_split(X[cols], y, test_size=0.2, stratify=y, random_state=SEED)
    raw = clone(best).fit(X_a, y_a)
    cal = _calibrated(best).fit(X_a, y_a)
    b_raw = brier_score_loss(y_b, raw.predict_proba(X_b)[:, 1])
    b_cal = brier_score_loss(y_b, cal.predict_proba(X_b)[:, 1])
    use_cal = b_cal < b_raw
    res.calibration = {"calibrated": bool(use_cal), "brier_raw_val": float(b_raw), "brier_cal_val": float(b_cal)}
    res.model = (_calibrated(best) if use_cal else clone(best)).fit(X[cols], y)
    return res
