"""SHAP explanations and "standar industri" per position (subbab 3.3.6, Persamaan 3.2).

All SHAP values are computed on the *uncalibrated* score of the best model
(log-odds for LR/XGBoost, SVM margin, class-1 probability for RF). Platt scaling
is a monotonic transform, so word rankings are unchanged. If the final model
is a CalibratedClassifierCV, the SHAP values of its fold models are averaged.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp
import shap
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from xgboost import XGBClassifier

TOP_K_STANDARD = 15
MIN_DOC_SHARE = 0.10  # a standard word must appear in >= 10% of the position's select CVs


def _bases(clf):
    if isinstance(clf, CalibratedClassifierCV):
        return [c.estimator for c in clf.calibrated_classifiers_]
    return [clf]



def _words(term: str) -> set:
    # singular form so that "model" and "models" count as the same word
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in term.split()}


def overlaps(term: str, chosen) -> bool:
    """True if `term` and a chosen term are one inside the other, word by word ("ai" and "ai models",
    "model" and "models")."""
    w = _words(term)
    return any(w <= _words(c) or _words(c) <= w for c in chosen)


# a bigram replaces the word it contains when its mean SHAP is at least this share of the word's
BIGRAM_KEEP_RATIO = 0.8


def select_terms(candidates, top_k, ratio=BIGRAM_KEEP_RATIO):
    """Pick up to `top_k` non-overlapping terms from `candidates` = [(key, term, score)] sorted by score.

    A term that overlaps an earlier pick (see overlaps) is skipped, with one exception: a longer term that
    contains the earlier pick replaces it when its score is at least `ratio` times the pick's score, because
    the longer term is the more specific advice ("incident response" instead of "incident").
    Returns the chosen keys, highest score first."""
    slots = []        # [key, term, score]
    covered = {}      # every term seen in a slot -> slot index
    for key, term, score in candidates:
        hits = {j for t, j in covered.items() if overlaps(term, [t])}
        if not hits:
            if len(slots) == top_k:
                break
            covered[term] = len(slots)
            slots.append([key, term, score])
            continue
        if len(hits) == 1:
            j = hits.pop()
            cur = slots[j]
            if _words(cur[1]) < _words(term) and score >= ratio * cur[2]:
                slots[j] = [key, term, score]
                covered[term] = j
    return [k for k, _, _ in sorted(slots, key=lambda x: -x[2])]


def _distinct(indices, terms, scores, top_k):
    """Local explanation: same rule as the industry standards (select_terms)."""
    return select_terms([(j, str(terms[j]), abs(float(scores[j]))) for j in indices], top_k)

class ShapModule:
    """ModulSHAP in the class diagram: explains ModelKlasifikasi."""

    def __init__(self, pipe: Pipeline, background_df: pd.DataFrame, n_background: int = 200, seed: int = 42):
        self.features = pipe.named_steps["features"]
        self.feature_names = np.array(self.features.get_feature_names_out())
        self.tfidf_mask = np.char.startswith(self.feature_names.astype(str), "tfidf__")
        self.terms = np.array([n.split("__", 1)[1] for n in self.feature_names])
        bg_df = background_df.sample(min(n_background, len(background_df)), random_state=seed)
        bg = sp.csr_matrix(self.features.transform(bg_df))
        self._explainers = []
        for b in _bases(pipe.named_steps["clf"]):
            if isinstance(b, (LogisticRegression, LinearSVC)):
                # interventional linear SHAP: phi_j = w_j * (x_j - E[x_j])
                w = np.asarray(b.coef_, dtype=np.float64).ravel()
                mu = np.asarray(bg.mean(axis=0)).ravel()
                self._explainers.append(("linear", (w, mu)))
            elif isinstance(b, XGBClassifier):
                self._explainers.append(("tree", shap.TreeExplainer(b)))
            elif isinstance(b, RandomForestClassifier):
                self._explainers.append(("rf", shap.TreeExplainer(b)))
            else:  # pragma: no cover
                raise TypeError(f"No SHAP explainer for {type(b).__name__}")

    def transform(self, X_df: pd.DataFrame):
        return sp.csr_matrix(self.features.transform(X_df))

    def shap_values(self, Xt) -> np.ndarray:
        """Dense (n_rows, n_features) SHAP matrix averaged over fold models."""
        Xt = sp.csr_matrix(Xt)
        out = np.zeros(Xt.shape, dtype=np.float64)
        for kind, ex in self._explainers:
            if kind == "linear":
                w, mu = ex
                out += Xt.multiply(w).toarray() - (mu * w)[None, :]
            elif kind == "tree":
                out += np.asarray(ex.shap_values(Xt), dtype=np.float64)
            else:  # RF: TreeExplainer needs dense input; take class "select"
                sv = ex.shap_values(Xt.toarray(), check_additivity=False)
                sv = sv[..., 1] if np.ndim(sv) == 3 else (sv[1] if isinstance(sv, list) else sv)
                out += np.asarray(sv, dtype=np.float64)
        return out / len(self._explainers)

    # ------------------------------------------------------------------ global
    def industry_standards(
        self, X_df: pd.DataFrame, y: np.ndarray, roles: np.ndarray, top_k: int = TOP_K_STANDARD,
        min_doc_share: float = MIN_DOC_SHARE, chunk: int = 256, exclude_terms=None,
        sense_masks: dict | None = None,
    ) -> tuple[dict, pd.DataFrame]:
        """Persamaan 3.2: mean SHAP of each word over the *select* CVs of position p.

        Ranking uses Persamaan 3.2 unchanged, but a word is only eligible when
        (a) it appears in >= `min_doc_share` of D_p and (b) its mean SHAP over the
        CVs that *contain* it is positive. Without (b), words whose *absence*
        raises the score (e.g. "lack", typical of reject texts) would get a
        positive mean simply because most select CVs do not contain them.

        `exclude_terms` (e.g. label-pure generation artefacts such as "noteworthy", "hindi") stay in the
        model but are never offered as a standard word, because they would be meaningless advice.

        `sense_masks` maps an ambiguous word to a boolean array over the rows of X_df that says in which CVs
        the word is used in its skill sense (e.g. "excel" as the application, not the verb "to excel in").
        In the other CVs the word is treated as absent: its SHAP value is not counted and it does not count
        towards the document share.

        A word and a bigram that contains it are not both listed (select_terms): the bigram takes the word's place
        when its mean SHAP is at least 80% of the word's ("incident response" instead of "incident"), otherwise
        the word stays and the next eligible term fills the list.

        Returns ({role: [{term, mean_shap, doc_share}, ...top_k]}, long DataFrame).
        """
        sel = np.asarray(y) == 1
        Xs, rs = X_df[sel], np.asarray(roles)[sel]
        terms_all = list(self.terms[self.tfidf_mask])
        masks = {terms_all.index(t): np.asarray(m)[sel] for t, m in (sense_masks or {}).items() if t in terms_all}
        uniq = np.unique(rs)
        idx = {r: i for i, r in enumerate(uniq)}
        n_terms = int(self.tfidf_mask.sum())
        sums = np.zeros((len(uniq), n_terms))
        sums_present = np.zeros((len(uniq), n_terms))
        n_present = np.zeros((len(uniq), n_terms))
        counts = np.zeros(len(uniq))
        for s in range(0, len(Xs), chunk):
            part = Xs.iloc[s : s + chunk]
            Xt = self.transform(part)
            sv = self.shap_values(Xt)[:, self.tfidf_mask]
            present = (Xt[:, np.where(self.tfidf_mask)[0]].toarray() > 0)
            for j, m in masks.items():
                keep = m[s : s + chunk]
                sv[:, j] = sv[:, j] * keep
                present[:, j] &= keep
            r_ids = np.array([idx[r] for r in rs[s : s + chunk]])
            np.add.at(sums, r_ids, sv)
            np.add.at(sums_present, r_ids, sv * present)
            np.add.at(n_present, r_ids, present.astype(float))
            np.add.at(counts, r_ids, 1)
        means = sums / counts[:, None]
        share = n_present / counts[:, None]
        mean_when_present = np.divide(sums_present, n_present, out=np.zeros_like(sums), where=n_present > 0)
        eligible = (share >= min_doc_share) & (mean_when_present > 0)
        terms = self.terms[self.tfidf_mask]
        if exclude_terms:
            ex = set(exclude_terms)
            # a bigram is excluded when it is listed itself or any of its words is excluded
            eligible &= ~np.array([t in ex or any(w in ex for w in t.split()) for t in terms])[None, :]
        standards, rows = {}, []
        for r, i in idx.items():
            score = np.where(eligible[i], means[i], -np.inf)
            order = np.argsort(-score)
            cand = [(j, str(terms[j]), float(means[i, j])) for j in order
                    if np.isfinite(score[j]) and means[i, j] > 0]
            top = [(str(terms[j]), float(means[i, j]), float(share[i, j])) for j in select_terms(cand, top_k)]
            standards[r] = [{"term": t, "mean_shap": v, "doc_share": d} for t, v, d in top]
            rows += [{"role": r, "rank": k + 1, "term": t, "mean_shap": v, "doc_share": d, "n_select": int(counts[i])}
                     for k, (t, v, d) in enumerate(top)]
        return standards, pd.DataFrame(rows)

    # ------------------------------------------------------------------- local
    def explain_one(self, X_row_df: pd.DataFrame, top_k: int = 10, exclude_terms=None) -> dict:
        """Words present in the CV that push the probability up / down most (excluded words are not shown)."""
        Xt = self.transform(X_row_df)
        sv = self.shap_values(Xt)[0]
        x = Xt.toarray()[0]
        present = self.tfidf_mask & (x > 0)
        if exclude_terms:
            ex = set(exclude_terms)
            present &= ~np.array([t in ex or any(w in ex for w in t.split()) for t in self.terms])
        cand = np.where(present)[0]
        order = cand[np.argsort(-sv[cand])]
        up = _distinct([j for j in order if sv[j] > 0], self.terms, sv, top_k)
        down = _distinct([j for j in order[::-1] if sv[j] < 0], self.terms, sv, top_k)
        up = [{"term": str(self.terms[j]), "shap": float(sv[j])} for j in up]
        down = [{"term": str(self.terms[j]), "shap": float(sv[j])} for j in down]
        other = {self.feature_names[j]: float(sv[j]) for j in np.where(~self.tfidf_mask)[0] if x[j] != 0}
        return {"up": up, "down": down, "non_text": other, "present_terms": {str(t) for t in self.terms[self.tfidf_mask & (x > 0)]}}
