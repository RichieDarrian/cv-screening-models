"""Sentence-BERT embeddings with 256-token chunking (subbab 3.3.2 step 7, 3.3.5)."""
from __future__ import annotations

import numpy as np

SBERT_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class SbertEmbedder:
    """Embeds full (anonymised, not stopword-filtered) text.

    all-MiniLM-L6-v2 truncates at 256 tokens, so long CVs are split into
    windows of `max_tokens` word-pieces, each window is embedded, and the
    window embeddings are averaged (Persamaan 2.3).
    """

    def __init__(self, model_name: str = SBERT_MODEL_NAME, device: str | None = None, max_tokens: int = 254):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, device=device)
        self.tok = self.model.tokenizer
        self.max_tokens = max_tokens  # 256 minus [CLS] and [SEP]

    def _chunks(self, text: str) -> list[str]:
        ids = self.tok(text, add_special_tokens=False, truncation=False, verbose=False)["input_ids"]
        if len(ids) <= self.max_tokens:
            return [text]
        return [self.tok.decode(ids[i : i + self.max_tokens]) for i in range(0, len(ids), self.max_tokens)]

    def encode(self, texts, batch_size: int = 64, show_progress_bar: bool = False) -> np.ndarray:
        texts = list(texts)
        pieces, owner = [], []
        for i, t in enumerate(texts):
            ch = self._chunks(t)
            pieces.extend(ch)
            owner.extend([i] * len(ch))
        emb = self.model.encode(pieces, batch_size=batch_size, show_progress_bar=show_progress_bar,
                                convert_to_numpy=True, normalize_embeddings=False)
        owner = np.asarray(owner)
        out = np.zeros((len(texts), emb.shape[1]), dtype=np.float32)
        np.add.at(out, owner, emb)
        out /= np.bincount(owner, minlength=len(texts))[:, None]
        return out


def cosine_rows(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Row-wise cosine similarity between two equally shaped matrices (Persamaan 2.4)."""
    a = a / np.clip(np.linalg.norm(a, axis=1, keepdims=True), 1e-12, None)
    b = b / np.clip(np.linalg.norm(b, axis=1, keepdims=True), 1e-12, None)
    return (a * b).sum(axis=1)
