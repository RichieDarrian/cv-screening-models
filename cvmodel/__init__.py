"""CV analysis models — AoL Software Engineering Kelompok 9 (LA09).

Modules
-------
preprocessing : cleaning, role normalisation, anonymisation, TF-IDF/SBERT text paths (subbab 3.3.2)
embedding     : Sentence-BERT chunked embeddings and cosine similarity (subbab 2.1.5-2.1.6, 3.3.5)
features      : R1 / R2 feature pipelines (Persamaan 3.1)
training      : model zoo, hyperparameter search, calibration (subbab 3.3.5, Tabel 3.6)
evaluation    : metrics, McNemar, per-role fairness (subbab 3.3.9, 3.3.11)
explain       : SHAP global industry standards and local explanations (subbab 3.3.6)
inference     : load saved artefacts and score a single CV (used by the Streamlit dashboard)
"""

SEED = 42
