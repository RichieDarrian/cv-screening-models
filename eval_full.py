"""Evaluate the saved full-run models, compute SHAP standards, export artefacts, time inference, draw figures."""
import os, json, time, warnings
import joblib, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer

warnings.filterwarnings("ignore")
from cvmodel import SEED
from cvmodel import preprocessing as prep
from cvmodel.features import columns_for
from cvmodel.training import MODEL_NAMES
from cvmodel.evaluation import classification_metrics, mcnemar, per_role_macro_f1
from cvmodel.explain import ShapModule
from cvmodel.term_review import REVIEWED_EXCLUDE, CATEGORY, LEAKED_NAMES, SENSE_CHECK

R, FIG, ART = "results", "results/fig", "artifacts"
os.makedirs(FIG, exist_ok=True); os.makedirs(ART, exist_ok=True)
df = pd.read_parquet("cache/preprocessed.parquet")
df, tlog = prep.drop_templated_reasons(df)
sims = pd.read_parquet("cache/sbert_sim.parquet")
df["sbert_sim"] = df["resume_anon"].map(dict(zip(sims.resume_anon, sims.sbert_sim))).astype("float32")
tr, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)
tr, te = tr.reset_index(drop=True), te.reset_index(drop=True)
y_tr, y_te = tr.y.values, te.y.values

res, proba, out = {}, {}, {"models": {}}
for f in sorted(os.listdir(R)):
    if f.endswith(".joblib"):
        r = joblib.load(f"{R}/{f}"); key = (r.name, r.representation); res[key] = r
        proba[key] = r.model.predict_proba(te[columns_for(r.representation)])[:, 1]
        m = classification_metrics(y_te, proba[key])
        out["models"][f"{r.name}_{r.representation}"] = {**m, "cv_mean": r.cv_mean, "cv_std": r.cv_std,
            "minutes": r.seconds / 60, "calibration": r.calibration,
            "best_params": {k: str(v) for k, v in r.best_params.items()}}
pred = {k: (p >= 0.5).astype(int) for k, p in proba.items()}
out["mcnemar_rq1"] = {n: mcnemar(y_te, pred[("LR", "R1")], pred[(n, "R1")]) for n in MODEL_NAMES if n != "LR"}
r1 = {n: out["models"][f"{n}_R1"]["macro_f1"] for n in MODEL_NAMES}
BEST = max(r1, key=r1.get); out["best"] = BEST
m1, m2 = out["models"][f"{BEST}_R1"], out["models"][f"{BEST}_R2"]
out["mcnemar_rq2"] = mcnemar(y_te, pred[(BEST, "R1")], pred[(BEST, "R2")])
FINAL = "R2" if (m2["macro_f1"] > m1["macro_f1"] and out["mcnemar_rq2"]["p_value"] < 0.05) else "R1"
out["final_rep"] = FINAL
final = res[(BEST, FINAL)]; cols = columns_for(FINAL)

# fairness
fair = per_role_macro_f1(te.role, y_te, pred[(BEST, FINAL)])
counts = tr.role.value_counts()
fair["n_train"] = fair.role.map(counts).fillna(0).astype(int)
out["fairness"] = fair.to_dict("records")

# leaky terms (train only) and SHAP standards
v = TfidfVectorizer(tokenizer=str.split, token_pattern=None, lowercase=False, min_df=5, sublinear_tf=True)
X = v.fit_transform(tr.text_tfidf); voc = v.get_feature_names_out()
n = np.asarray((X > 0).sum(0)).ravel(); s = np.asarray((X[y_tr == 1] > 0).sum(0)).ravel(); rate = s / n
LEAKY = set(voc[(n >= 50) & ((rate >= .97) | (rate <= .03))])
shap_mod = ShapModule(final.model, tr[cols], n_background=200, seed=SEED)
t0 = time.time()
EXCLUDE = LEAKY | set(REVIEWED_EXCLUDE) | LEAKED_NAMES
SENSE = {t: tr.resume_clean.apply(fn).values for t, fn in SENSE_CHECK.items()}
standards, long = shap_mod.industry_standards(tr[cols], y_tr, tr.role.values, exclude_terms=EXCLUDE, sense_masks=SENSE)
out["shap_seconds"] = time.time() - t0
long.to_csv(f"{R}/industry_standards.csv", index=False)
out["standards"] = {r: [d["term"] for d in standards[r]] for r in standards}

# artefacts for the dashboard
rep_jd = tr.groupby("role")["Job_Description"].agg(lambda s: s.value_counts().index[0])
disp = {r: prep.display_role(r) for r in counts.index}
catalog = {r: {"display": disp[r], "job_description": rep_jd[r], "reference_text": f"{disp[r]}. {rep_jd[r]}",
               "n_train": int(counts[r]), "limited_data": bool(counts[r] < prep.LIMITED_DATA_THRESHOLD)} for r in counts.index}
joblib.dump({"model": final.model, "background": tr[cols].sample(200, random_state=SEED)}, f"{ART}/model_bundle.joblib", compress=3)
json.dump(catalog, open(f"{ART}/role_catalog.json", "w"), indent=1)
json.dump(standards, open(f"{ART}/industry_standards.json", "w"), indent=1)
json.dump({"label_pure": sorted(LEAKY), "leaked_names": sorted(LEAKED_NAMES), "sense_checked": sorted(SENSE_CHECK), "reviewed": {w: {"category": CATEGORY[w], "reason": REVIEWED_EXCLUDE[w]} for w in sorted(REVIEWED_EXCLUDE)}},
          open(f"{ART}/excluded_terms.json", "w"), indent=1, ensure_ascii=False)
out["leaky_terms"] = sorted(LEAKY)
json.dump({"best_model": BEST, "representation": FINAL, "sbert_model": "/home/claude/models/all-MiniLM-L6-v2", "seed": SEED},
          open(f"{ART}/metadata.json", "w"))

# inference latency (preprocess + SBERT + predict + SHAP), 20 test CVs
from cvmodel.inference import CVAnalyzer
an = CVAnalyzer.load(ART)
an.analyze(te.Resume.iloc[0], te.role.iloc[0])  # warm-up (model load)
ts = []
for i in range(20):
    t0 = time.time(); an.analyze(te.Resume.iloc[i], te.role.iloc[i], job_posting=te.Job_Description.iloc[i]); ts.append(time.time() - t0)
out["latency"] = {"mean": float(np.mean(ts)), "max": float(np.max(ts)), "median": float(np.median(ts))}
json.dump(out, open(f"{R}/final_results.json", "w"), indent=1, default=str)

import figures  # noqa: E402  (draws Gambar 4.1-4.5 from the saved results)
