"""R1 / R2 feature representations (subbab 3.3.5, Persamaan 3.1).

R1 = [ x_tfidf || x_pos ]
R2 = [ x_tfidf || x_pos || s_cos ]

Everything that learns from data (TF-IDF vocabulary/idf, one-hot categories)
lives inside the sklearn Pipeline, so it is re-fitted on the training folds
only during cross-validation — no leakage into validation folds or the test set.
"""
from __future__ import annotations

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import OneHotEncoder

R1_COLUMNS = ["text_tfidf", "role"]
R2_COLUMNS = ["text_tfidf", "role", "sbert_sim"]


def _split(s: str) -> list[str]:
    return s.split()


def make_features(representation: str = "R1") -> ColumnTransformer:
    tfidf = TfidfVectorizer(
        analyzer="word",
        tokenizer=_split,
        preprocessor=None,
        lowercase=False,
        token_pattern=None,
        ngram_range=(1, 1),
        min_df=2,
        max_features=20_000,
        sublinear_tf=True,
        dtype=np.float32,
    )
    parts = [
        ("tfidf", tfidf, "text_tfidf"),
        ("pos", OneHotEncoder(handle_unknown="ignore", dtype=np.float32), ["role"]),
    ]
    if representation == "R2":
        parts.append(("sim", "passthrough", ["sbert_sim"]))
    elif representation != "R1":
        raise ValueError("representation must be 'R1' or 'R2'")
    return ColumnTransformer(parts, sparse_threshold=1.0)


def columns_for(representation: str) -> list[str]:
    return R2_COLUMNS if representation == "R2" else R1_COLUMNS
