# CV Analysis Models: Increment 1 (AoL Software Engineering, Kelompok 9 LA09)

This code builds and evaluates the CV pass-prediction models from proposal subbab 3.3.1–3.3.6, then exports the
artefacts that the Streamlit dashboard (Increment 3) will load.

```
cvmodel/
  preprocessing.py   3.3.2: cleaning, role normalisation, non-CV filter, anonymisation, TF-IDF text path
  embedding.py       SBERT all-MiniLM-L6-v2 with 254-token chunking + mean pooling, cosine similarity
  features.py        R1 = TF-IDF ‖ one-hot posisi,  R2 = R1 ‖ s_cos   (Persamaan 3.1)
  training.py        LR / Linear SVM / RF / XGBoost, Tabel 3.6 search spaces, Brier-based calibration
  evaluation.py      macro F1 and supporting metrics, McNemar (Persamaan 2.19), per-role macro F1
  explain.py         SHAP: industry standards per role (Persamaan 3.2) + local explanations
  inference.py       CVAnalyzer: load artefacts, analyse one CV (F3, F4, F5 missing keywords, F6, F8)
01_training_models.ipynb   runs the whole experiment end to end
```

## Running it

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('stopwords')"
# put dataset.csv next to the notebook, then:
jupyter notebook 01_training_models.ipynb
```

1. Set `QUICK_MODE = True` and run everything once (about 10 minutes) to check the setup.
2. Set `QUICK_MODE = False` for the real experiment. **The full search takes a long time.**
   One XGBoost fit at the largest setting (500 trees, depth 8, 50k bigram features) took about 4.5 minutes on 2 CPU cores.
   The XGBoost search is 150 fits and RF is another 150. Expect a few hours on a laptop, so run it overnight or on Colab.
   Set `SBERT_MODEL` in the config cell to your local `all-MiniLM-L6-v2` folder to skip the download.
   SBERT encoding of ~9.7k CVs took ~14 min on 2 CPU cores. Anonymisation, SBERT embeddings and TF-IDF fits are cached in `cache/`, so a re-run after a crash is faster.

## Outputs (`artifacts/`)

| File | Use |
|---|---|
| `model_bundle.joblib` | final calibrated model + SHAP background sample |
| `role_catalog.json` | F2 role list, representative job description, `limited_data` flag (< 30 training CVs) |
| `industry_standards.json/.csv` | 15 standard words per role (Persamaan 3.2) |
| `results_all_models.csv` | CV mean ± std, test metrics, best hyperparameters, calibration decision |
| `mcnemar_rq1.csv`, `mcnemar_rq2.csv` | McNemar tests (RQ1: each model vs LR; RQ2: R2 vs R1) |
| `fairness_per_role.csv` | macro F1 per role (subbab 3.3.11) |
| `metadata.json` | best model, representation, seed, library versions (reproducibility) |

Using the artefacts in the dashboard:

```python
from cvmodel.inference import CVAnalyzer
analyzer = CVAnalyzer.load("artifacts")
res = analyzer.analyze(cv_text, role="data scientist", job_posting=pasted_text_or_None)
res["probability_select"], res["sbert_similarity"], res["shap_up"], res["missing_keywords"], res.get("job_match")
```

## Decisions not spelled out in the proposal

- **Templated-reason filter (`SPECIFIC_REASONS_ONLY = True`).** 72% of rows (6,998) use one of 10 generic reasons
  (5 select, 5 reject, listed in `preprocessing.TEMPLATED_REASONS`) spread evenly over every position regardless of
  the CV. On those rows a TF-IDF model scores macro F1 ≈ 0.50 (chance), against ≈ 0.67 on the rows with specific reasons.
  Only the 2,670 rows with specific reasons are kept. Consequences: 12 of 37 positions disappear (listed in
  `metadata.json → template_log.roles_dropped`), only 9 positions keep ≥ 30 rows, and the select rate becomes 58.5%.
  `Reason_for_decision` chooses rows only; it is never a feature. Section 2b of the notebook saves the evidence
  (`template_reasons_by_role.csv`, `template_probe.csv`). Set the flag to False to rerun on the full data.
- **Label-pure artefact words** (e.g. "noteworthy", "poised", "hindi"), which appear almost only in one class, stay in the
  model but are excluded from the industry-standard list. Removing them from the model costs only ~0.01–0.015 macro F1,
  so the remaining signal is mostly real.
- **Non-CV rows removed.** 503 rows (≈5%) of the `Resume` column are interviewer assessments, not CVs
  ("X lacked a clear understanding of…"). 99.8% of them are labelled reject, so they leak the label. They are dropped in
  `load_and_clean` (`drop_non_cv=True`). Suggest adding one sentence to 3.3.2 step 1.
- **Industry-standard eligibility filter.** Persamaan 3.2 is used for ranking, but a word must also (a) appear in ≥ 10% of the
  role's select CVs and (b) have positive mean SHAP in the CVs that contain it. Without (b), words like "lack" ranked as
  top standards, because their *absence* raises the score.
- **Calibration check** (LR/RF/XGBoost): Brier score of the raw vs Platt-scaled model on a 20% slice of the *training*
  data. The test set is used only once. Linear SVM is always Platt-scaled (5-fold).
- **SVM tuning:** C is tuned on `LinearSVC`, and the best one is then wrapped in Platt scaling.
- **SHAP** is computed on the uncalibrated score. Platt scaling is monotonic, so word rankings are unchanged.
  For calibrated models the fold models' SHAP values are averaged.
- **Final representation for the dashboard** is R2 only if it beats R1 on macro F1 **and** McNemar p < 0.05; otherwise R1.
  F4 (SBERT similarity) is shown either way.
- **Dashboard similarity reference:** at inference the CV is compared with "role name + the most frequent job description of
  that role in the training data". During training each row's own job description is used.
- Contact labels (`email`, `phone`, `linkedin`, …) left behind after anonymisation are removed from the TF-IDF text.
- `HR Specialist` → `human resources specialist` is the only alias merge beyond case/whitespace. Extend
  `ROLE_ALIASES` if the team decides more titles are the same position.

## Known validity threats to report (subbab 3.3.9)

- The notebook's leakage-check cell lists words that appear almost only in one class (e.g. "noteworthy", "poised",
  "enthusiasm" → ~100% select). These are artefacts of how the synthetic data was generated.
- spaCy NER misses lower-cased names (some dataset CVs are entirely lower-case). The regex catches email/phone/URL;
  names in lower-case text may survive anonymisation.
