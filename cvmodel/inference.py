"""Load the saved artefacts and analyse a single CV (backs dashboard F2-F6, F8).

Usage (e.g. in the Streamlit app):

    from cvmodel.inference import CVAnalyzer
    analyzer = CVAnalyzer.load("artifacts")
    result = analyzer.analyze(cv_text, role="data scientist", job_posting=optional_text)
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .term_review import SENSE_CHECK
from .embedding import SbertEmbedder, cosine_rows
from .explain import ShapModule
from .features import columns_for
from .preprocessing import display_term, preprocess_single, tfidf_text, adjacent_bigrams


class CVAnalyzer:
    def __init__(self, model, shap_module, roles: dict, standards: dict, meta: dict, embedder=None):
        self.model = model
        self.shap = shap_module
        self.roles = roles            # role -> {display, reference_text, n_train, limited_data}
        self.standards = standards    # role -> [{term, mean_shap}]
        self.meta = meta
        self.representation = meta["representation"]
        self._embedder = embedder

    # --------------------------------------------------------------- loading
    @classmethod
    def load(cls, artifact_dir: str = "artifacts", embedder=None) -> "CVAnalyzer":
        d = Path(artifact_dir)
        bundle = joblib.load(d / "model_bundle.joblib")  # {"model": Pipeline, "background": DataFrame}
        roles = json.loads((d / "role_catalog.json").read_text(encoding="utf-8"))
        standards = json.loads((d / "industry_standards.json").read_text(encoding="utf-8"))
        meta = json.loads((d / "metadata.json").read_text(encoding="utf-8"))
        meta["_artifacts_dir"] = str(d.resolve())
        ex_path = d / "excluded_terms.json"
        if ex_path.exists():
            ex = json.loads(ex_path.read_text(encoding="utf-8"))
            meta["excluded_terms"] = sorted(set(ex["label_pure"]) | set(ex["reviewed"]) | set(ex.get("leaked_names", [])))
        shap_module = ShapModule(bundle["model"], bundle["background"])
        return cls(bundle["model"], shap_module, roles, standards, meta, embedder)

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = SbertEmbedder(self._sbert_path())
        return self._embedder

    def _sbert_path(self) -> str:
        """Local all-MiniLM-L6-v2 folder if it exists (artifacts/../all-MiniLM-L6-v2), else download from Hugging Face."""
        name = self.meta.get("sbert_model", "all-MiniLM-L6-v2")
        for cand in (Path(name), Path(self.meta.get("_artifacts_dir", ".")).parent / Path(name).name):
            if cand.is_dir():
                return str(cand)
        return "sentence-transformers/all-MiniLM-L6-v2"

    def role_options(self) -> list[str]:
        return sorted(self.roles)

    # --------------------------------------------------------------- scoring
    def _similarity(self, text_a: str, text_b: str) -> float:
        e = self.embedder.encode([text_a, text_b])
        return float(cosine_rows(e[:1], e[1:])[0])

    def analyze(self, raw_text: str, role: str, job_posting: str | None = None, top_k: int = 10) -> dict:
        if role not in self.roles:
            raise KeyError(f"Unknown role {role!r}")
        info = self.roles[role]
        pre = preprocess_single(raw_text)
        sim = self._similarity(pre["resume_anon"], info["reference_text"])  # F4, always shown

        row = pd.DataFrame([{"text_tfidf": pre["text_tfidf"], "role": role, "sbert_sim": sim}])
        X = row[columns_for(self.representation)]
        proba = float(self.model.predict_proba(X)[0, 1])

        # ambiguous words (e.g. "excel" used as the verb "to excel in") count as absent when not used in their skill sense
        wrong_sense = {t for t, used_as_skill in SENSE_CHECK.items() if not used_as_skill(raw_text)}
        hide = set(self.meta.get("excluded_terms", [])) | wrong_sense
        # bigrams whose words are not next to each other in this CV ("Python, JavaScript") are not shown as advice
        vec = self.model.named_steps["features"].named_transformers_["tfidf"]
        adjacent = adjacent_bigrams(raw_text)
        hide |= {t for t in set(vec.build_analyzer()(pre["text_tfidf"])) if " " in t and t not in adjacent}
        local = self.shap.explain_one(X, top_k=top_k, exclude_terms=hide)
        present = local["present_terms"] - wrong_sense
        missing = [s["term"] for s in self.standards.get(role, []) if s["term"] not in present]

        show = lambda items: [{**d, "term": display_term(d["term"])} for d in items]   # "cplusplus" -> "C++"
        out = {
            "probability_select": proba,                                    # F3
            "label": "select" if proba >= self.meta.get("threshold", 0.5) else "reject",   # threshold tuned with CV
            "sbert_similarity": sim,                                        # F4
            "shap_up": show(local["up"]), "shap_down": show(local["down"]),             # F6
            "missing_keywords": [display_term(t) for t in missing],                                    # F5 (kata kunci kurang)
            "industry_standard": show(self.standards.get(role, [])),
            "limited_data": bool(info["limited_data"]),                     # F2 / skenario 7
            "resume_anon": pre["resume_anon"],                              # for the LLM module (anonymised)
        }
        if job_posting and job_posting.strip():                             # F8
            out["job_match"] = self.match_job_posting(pre, job_posting)
        return out

    # words common to almost every job posting; they say nothing about the skills asked for (F8)
    POSTING_STOP = frozenset("""
        hiring hire hired join joining required require requires requirement requirements preferred plus
        knowledge ability abilities able candidate candidates looking seeking seek role position opportunity
        responsibilities responsibility responsible include including includes work working year years team
        teams strong excellent good great new must will well within across help ensure using use based
        company apply applicant job description qualifications qualified bonus nice minimum least
        write build""".split())

    def match_job_posting(self, pre: dict, job_posting: str, top_n: int = 10) -> dict:
        """F8: SBERT similarity CV vs pasted posting + top TF-IDF posting terms missing from the CV."""
        sim = self._similarity(pre["resume_anon"], job_posting)
        vec = self.model.named_steps["features"].named_transformers_["tfidf"]
        jd_vec = vec.transform([tfidf_text(job_posting)]).toarray()[0]
        cv_terms = set(vec.build_analyzer()(pre["text_tfidf"]))
        vocab = vec.get_feature_names_out()
        order = np.argsort(-jd_vec)
        adjacent = adjacent_bigrams(job_posting)
        missing = [vocab[j] for j in order if jd_vec[j] > 0 and vocab[j] not in cv_terms
                   and (" " not in vocab[j] or vocab[j] in adjacent)
                   and len(vocab[j]) > 2 and not (set(vocab[j].split()) & self.POSTING_STOP)][:top_n]
        return {"similarity": sim, "missing_terms": missing}
