# CV Screening Models: Increment 1

AoL Software Engineering, Kelompok 9 (LA09), BINUS University.

Increment 1 of the CV analysis system: data processing, training of four classifiers on two feature
representations, evaluation with macro F1 and McNemar tests, and the SHAP industry standards per position.
The trained model in `artifacts/` is what the Streamlit dashboard (Increment 3) loads.
Section numbers (3.3.x, Tabel 4.x, Persamaan x.y) refer to the group report.

## Repository layout

```
cvmodel/                    the package
  preprocessing.py          3.3.2: cleaning, non-CV filter, templated-reason filter, role normalisation,
                            anonymisation (regex, spaCy, names from the CV header), TF-IDF text
  embedding.py              SBERT all-MiniLM-L6-v2, 254-token chunks + mean pooling, cosine similarity
  features.py               R1 = TF-IDF + one-hot position, R2 = R1 + SBERT similarity (Persamaan 3.1)
  training.py               LR / Linear SVM / RF / XGBoost, search spaces (Tabel 3.6), Brier-based calibration
  evaluation.py             macro F1 and supporting metrics, McNemar, macro F1 per position
  explain.py                SHAP: industry standards per position (Persamaan 3.2) and local explanations
  term_review.py            words removed from advice after review (Tabel 4.12) and the "excel" sense check
  inference.py              CVAnalyzer: loads artifacts/ and analyses one CV (F3-F6, F8)
  leaked_names.json         person names still in the TF-IDF vocabulary (removed from advice)
01_training_models.ipynb    the whole experiment end to end
run_full.py                 resumable full search (uses the cache the notebook builds)
eval_full.py                test-set evaluation, McNemar, fairness, standards, artifacts, latency
figures.py                  Gambar 4.1-4.5
term_evidence.txt           evidence for the word review (Tabel 4.12)
dataset.csv                 Resume-Screening-Dataset (AzharAli05, Hugging Face)
all-MiniLM-L6-v2/           SBERT model, saved with sentence-transformers 6.3.0
artifacts/                  final model and files for the dashboard
results/                    the five trained models, final_results.json, figures
diagrams/                   TikZ sources of Gambar 3.7 and 3.8
docs/                       increment review notes
```

## Setup (Windows)

```bat
py -m pip install -r requirements.txt
py -m spacy download en_core_web_sm
py -c "import nltk; nltk.download('stopwords')"
```

`requirements.txt` pins the exact versions used in the report. Keep scikit-learn at 1.9.1: the `.joblib`
models may not load in another version.

## Use the trained model

```python
from cvmodel.inference import CVAnalyzer

analyzer = CVAnalyzer.load("artifacts")
res = analyzer.analyze(cv_text, role="data analyst", job_posting=None)
res["probability_select"], res["sbert_similarity"], res["shap_up"], res["shap_down"], res["missing_keywords"]
```

The SBERT model is read from `all-MiniLM-L6-v2/` in the repo. If that folder is missing it is downloaded from
Hugging Face.

## Reproduce the experiment

Open `01_training_models.ipynb` and run all cells.

- `QUICK_MODE = True` runs a small search (about 10 minutes) to check the setup.
- `QUICK_MODE = False` is the full experiment in the report. The RF and XGBoost searches take a few hours on a
  laptop CPU. Anonymisation and SBERT embeddings are cached in `cache/`, so a re-run after a crash is faster.

The report's numbers came from the same protocol split into scripts: run the notebook once to build `cache/`,
then `py run_full.py` (saves each model to `results/` and resumes if interrupted) and `py eval_full.py`.
Random seed 42 everywhere.

## Results on the test set (534 CVs)

| Model | Macro F1 CV (5-fold) | Macro F1 test | ROC-AUC test |
|---|---|---|---|
| Logistic Regression, R1 (final) | 0.676 ± 0.024 | 0.659 | 0.757 |
| Logistic Regression, R2 | 0.675 ± 0.027 | 0.660 | 0.758 |
| Linear SVM, R1 | 0.671 ± 0.024 | 0.654 | 0.752 |
| Random Forest, R1 | 0.686 ± 0.019 | 0.643 | 0.756 |
| XGBoost, R1 | 0.687 ± 0.021 | 0.644 | 0.767 |

- RQ1: no model differs significantly from LR (McNemar p = 1.00, 0.33, 0.60).
- RQ2: adding SBERT similarity (R2) does not help (p = 0.72), so the dashboard uses R1 and shows the SBERT
  similarity separately (F4).
- Analysing one CV takes about 0.4 seconds on 2 CPU cores (preprocessing, SBERT, prediction and SHAP).

## Data decisions

- **Non-CV rows removed.** 503 rows of the `Resume` column are interviewer notes, not CVs, and 99.8% of them are
  labelled reject.
- **Templated reasons removed.** 72% of the rows use one of 10 generic `Reason_for_decision` texts spread evenly
  over all positions. A model scores chance level on them, so only the 2,670 rows with specific reasons are kept
  (25 positions, 58.5% select). `Reason_for_decision` selects rows only and is never a feature.
- **Words removed from advice only.** Label-pure words (e.g. "noteworthy"), the reviewed words in
  `term_review.py` and leaked names stay in the model but are never shown as advice. "excel" is kept, counted only in
  CVs that use it as the application (Microsoft Excel), not the verb "to excel in".
- **Calibration.** Platt scaling is kept only if it lowers the Brier score on a 20% slice of the training data.
  The test set is used once.

## Known limitations

- The dataset is synthetic. Some words separate the classes because of how the generator wrote select CVs.
- spaCy misses names written in lower case. Anonymisation therefore also reads the owner's name from the CV header
  (`preprocessing.declared_names`) and masks it everywhere in that CV. Names that still survive are removed from advice.
- 16 of 25 positions have fewer than 30 training CVs and are flagged as limited data in the dashboard.
