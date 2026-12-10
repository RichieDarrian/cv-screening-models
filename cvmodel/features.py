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


LINE_BREAK = "<br>"


def _split(s: str) -> list[str]:
    """Tokens of a tfidf_text string, with a marker at every segment end so bigrams can be kept inside one segment."""
    out = []
    for line in s.split("\n"):
        out.extend(line.split())
        out.append(LINE_BREAK)
    return out


class SegmentTfidfVectorizer(TfidfVectorizer):
    """TfidfVectorizer whose n-grams never cross a line of preprocessing.tfidf_text (a line, sentence or bullet)."""

    def _word_ngrams(self, tokens, stop_words=None):
        grams = super()._word_ngrams(tokens, stop_words)
        return [g for g in grams if LINE_BREAK not in g.split(" ")]


def make_features(representation: str = "R1") -> ColumnTransformer:
    tfidf = SegmentTfidfVectorizer(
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
