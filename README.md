# CVCheck: CV Analysis with ML and XAI

AoL Software Engineering, Kelompok 9 (LA09), BINUS University.

**Live app:** https://check-cv-feedback.streamlit.app

- **Increment 1**: data processing, training of four classifiers on two feature representations, evaluation with
  macro F1 and McNemar tests, and the SHAP industry standards per position (`artifacts/`).
- **Increment 2**: rule checks on the CV, structured findings, LLM feedback with a traceability check, and the
  evaluation kit (faithfulness rate, two-rater correctness with Cohen's kappa).
- **Increment 3**: the Streamlit dashboard CVCheck (F1-F8), PDF report, black-box test sheet, and UAT scoring.

## Repository layout

```
cvmodel/                    the package
  preprocessing.py          cleaning, non-CV filter, templated-reason filter, role normalisation,
                            anonymisation (regex, spaCy checked against a name lexicon, names from the CV header),
                            template cleaning, TF-IDF text
  embedding.py              SBERT all-MiniLM-L6-v2, 254-token chunks + mean pooling, cosine similarity
  features.py               R1 = TF-IDF + one-hot position, R2 = R1 + SBERT similarity
  training.py               LR / Linear SVM / RF / XGBoost, search spaces, Brier-based calibration
  evaluation.py             macro F1 and supporting metrics, McNemar, macro F1 per position
  explain.py                SHAP: industry standards per position (mean SHAP over selected CVs) and local explanations
  term_review.py            words removed from advice after review and the "excel" sense check
  inference.py              CVAnalyzer: loads artifacts/ and analyses one CV (F3-F6, F8)
  leaked_names.json         person names still in the TF-IDF vocabulary (removed from advice)
  rules.py                  section segmentation and rule checks (empty sections, measurable results,
                            action verbs, ATS readability)
  findings.py               structured findings with ID, jenis, bukti, sumber
  llm_feedback.py           LLM feedback writer, traceability filter, faithfulness rate
  pipeline.py               analyze_cv(): model + SHAP + rules + LLM in one call
  agreement.py              Cohen's kappa and the Increment 2 review criteria
  document.py               reads uploaded PDF/DOCX and the layout signals for the ATS check
  report.py                 PDF report (F7)
app.py                      Streamlit dashboard CVCheck
assets/style.css            dashboard style
.streamlit/                 theme and upload limit; copy secrets.toml.example to secrets.toml for the API key
eval_feedback.py            Increment 2: traceability on 40 test CVs and the rating sheets
review_feedback.py          Increment 2: kappa, correct items and the review decision
tests/                      pytest suite and tests/fixtures/make_fixtures.py (sample files for black-box tests)
uat/                        UAT questionnaire and score_uat.py (SUS and feedback items)
01_training_models.ipynb    the whole experiment end to end
run_full.py                 resumable full search (uses the cache the notebook builds)
eval_full.py                test-set evaluation, McNemar, fairness, standards, artifacts, latency
figures.py                  result charts for the report
term_evidence.txt           evidence for the word review
dataset.csv                 Resume-Screening-Dataset (AzharAli05, Hugging Face)
all-MiniLM-L6-v2/           SBERT model, saved with sentence-transformers 6.3.0
artifacts/                  final model and files for the dashboard
results/                    the five trained models, final_results.json, figures
diagrams/                   TikZ sources of the method and preprocessing diagrams
docs/                       increment review notes, the black-box test sheet, and its results
```

## Setup (Windows)

```bat
py -m pip install -r requirements-dev.txt
py -c "import nltk; nltk.download('stopwords')"
```

- `requirements.txt` holds what the app needs and is what Streamlit Cloud installs. It includes the spaCy
  model `en_core_web_sm` and the CPU build of PyTorch.
- `requirements-dev.txt` adds the notebook, evaluation and test packages.
- Both pin the exact versions used for the experiment. Keep scikit-learn at 1.9.1: the `.joblib` models may not
  load in another version.

## Run the dashboard

```bat
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
rem edit .streamlit\secrets.toml and fill in your Gemini API key
py -m streamlit run app.py
```

Without an API key the dashboard still works: the feedback then shows the findings' own sentences.
Uploaded CVs are processed in memory only and never written to disk.

## Deployment

The dashboard runs on Streamlit Community Cloud at https://check-cv-feedback.streamlit.app. It is built from
the `main` branch, so every merged pull request is redeployed automatically within a few minutes. The Gemini
key is stored in the app's **Settings > Secrets** on Streamlit Cloud, never in the repo.

To deploy your own copy:

1. Sign in at https://share.streamlit.io with a GitHub account that can read the repo.
2. **Create app**, then **Deploy a public app from GitHub**: repository `RichieDarrian/cv-screening-models`,
   branch `main`, main file `app.py`.
3. **Advanced settings**: Python 3.13, and paste the three lines of `.streamlit/secrets.toml.example` into
   **Secrets** with your own Gemini key. Never commit the key.
4. **Deploy**. The first build installs `requirements.txt` and takes a few minutes. NLTK stopwords are
   downloaded on the first run.

## Increment 2 evaluation

See `docs/increment-2-review.md`. In short:

```bat
set OPENAI_API_KEY=sk-...
py eval_feedback.py            &rem faithfulness rate and two rating sheets
py review_feedback.py          &rem after both raters filled their sheets
py review_feedback.py --resolved
```

## Tests, black-box testing and UAT

```bat
py -m pytest -q                                &rem unit tests and black-box scenarios 1-5, 7-12
py tests/fixtures/make_fixtures.py             &rem sample files for the manual black-box test
py uat/score_uat.py uat/responses.csv          &rem SUS and feedback usefulness from the Google Forms CSV
```

The manual test sheet is `docs/blackbox-testing.md`, and the questionnaire is `uat/kuesioner.md`.

Black-box testing was run by five students outside the team: all 12 scenarios passed for every tester
(60 of 60). The summary is in `docs/blackbox-results.md`, with the per-tester results in
`docs/blackbox/blackbox_results.csv`.

UAT ran from 14 to 19 December 2026 with 30 valid responses from students outside the team. The mean SUS score is
82.75 (the benchmark is 68), and 96.7% and 90.0% of the respondents scored 4 or 5 on the two feedback items. The data
and the scores are in `uat/responses.csv`, `results/uat/` and `docs/uat-results.md`.

## Project documents

- `docs/survey-results.md` summarises the needs survey (53 respondents) and the decisions that followed from it
- `docs/expert-interview.md` records the expert review of Increment 1
- `docs/increment-2-review.md` holds the Increment 2 review (traceability 100%, Cohen's kappa 0.620, 86.3% correct items)
- `docs/project-management.md` holds the Gantt chart and the risk register

## Use the trained model

```python
from cvmodel.inference import CVAnalyzer

analyzer = CVAnalyzer.load("artifacts")
res = analyzer.analyze(cv_text, role="data analyst", job_posting=None)
res["probability_select"], res["sbert_similarity"], res["shap_up"], res["shap_down"], res["missing_keywords"]

from cvmodel.pipeline import analyze_cv       # adds rule findings and LLM feedback
full = analyze_cv(analyzer, cv_text, role="data analyst")
full["findings"], full["feedback"], full["feedback_meta"]["faithfulness"]
```

The SBERT model is read from `all-MiniLM-L6-v2/` in the repo. If that folder is missing it is downloaded from
Hugging Face.

## Reproduce the experiment

Open `01_training_models.ipynb` and run all cells.

- `QUICK_MODE = True` runs a small search (about 10 minutes) to check the setup.
- `QUICK_MODE = False` is the full experiment. The RF and XGBoost searches take a few hours on a
  laptop CPU. Anonymisation and SBERT embeddings are cached in `cache/`, so a re-run after a crash is faster.

The fitted searches are saved in `results/`. With `REUSE_SEARCH = True` the notebook loads them instead of
searching again, so a full run takes about 10 minutes. Random seed 42 everywhere.

## Results on the test set (534 CVs)

| Model | Macro F1 CV (5-fold) | Macro F1 test | ROC-AUC test |
|---|---|---|---|
| Logistic Regression, R1 (final) | 0.642 ± 0.022 | 0.630 | 0.728 |
| Logistic Regression, R2 | 0.640 ± 0.021 | 0.620 | 0.729 |
| Linear SVM, R1 | 0.646 ± 0.018 | 0.615 | 0.728 |
| Random Forest, R1 | 0.660 ± 0.021 | 0.612 | 0.714 |
| XGBoost, R1 | 0.671 ± 0.014 | 0.611 | 0.722 |

All scores in the table use the decision threshold 0.5 so the models are compared under the same rule.

- Model choice: the simplest model that is not significantly worse than the best CV score (corrected resampled
  t-test on the 5 CV folds, training data only). LR vs XGBoost gives p = 0.11, so LR is used.
- RQ1: on the test set no model differs significantly from LR either (McNemar p = 0.36, 0.28, 0.55).
- RQ2: adding SBERT similarity (R2) does not help (p = 0.44), so the dashboard uses R1 and shows the SBERT
  similarity separately (F4).
- Decision threshold: 0.53, the value with the highest out-of-fold macro F1 on the training set (0.646 vs 0.633
  at 0.5). On the test set macro F1 stays at 0.629, while reject recall rises from 0.484 to 0.561 and select
  recall falls from 0.773 to 0.697. The dashboard labels a CV "select" from 0.53.
- The model input drops the generator's template text (section headings, persona paragraphs, notes about the
  resume, placeholders), and anonymisation no longer masks tools such as Java or Docker as names. Both lowered
  the scores compared with the first run (test macro F1 0.659) because part of that signal was template text.
- Bigrams are built inside one line, sentence, or bullet only, so the end of one bullet and the start of the next
  no longer form a term. The vocabulary of the final model shrinks from 13,955 to 11,898 terms at the same score.
- A bigram is only shown as advice if its two words stand next to each other in the CV. "python javascript"
  (from "Python, JavaScript") and "developed deployed" (from "developed and deployed") stay model features but are
  never shown: the word chart, the industry standards, and the job-posting match all apply this check.
- Analysing one CV takes about 0.4 seconds on 2 CPU cores (preprocessing, SBERT, prediction, and SHAP).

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
- The model has not been tested on real CVs labelled by recruiters. It should not be used for any real hiring
  decision before such a test.
- 39% of the kept rows have a decision reason of one to four words ("experience", "cultural fit") that the CV text
  cannot show. The model is at chance level on them (50.5% accuracy against 72.7% on rows with a specific reason),
  and they cause most errors of the weakest positions, UI Engineer and Product Manager.
- spaCy misses names written in lower case. Anonymisation therefore also reads the owner's name from the CV header
  (`preprocessing.declared_names`) and masks it everywhere in that CV. Names that still survive are removed from advice.
- 16 of 25 positions have fewer than 30 training CVs and are flagged as limited data in the dashboard.
