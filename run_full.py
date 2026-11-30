"""Resumable full experiment (same protocol as the notebook, QUICK_MODE=False, SPECIFIC_REASONS_ONLY=True).
Saves each finished model to results/<name>_<rep>.joblib so an interrupted run resumes where it stopped."""
import os, sys, time, json, warnings
import joblib, numpy as np, pandas as pd
from joblib import Memory
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore")
from cvmodel import SEED
from cvmodel import preprocessing as prep
from cvmodel.training import MODEL_NAMES, run_search, finalize
from cvmodel.evaluation import classification_metrics

OUT = "results"; os.makedirs(OUT, exist_ok=True)
df = pd.read_parquet("cache/preprocessed.parquet")
df, tlog = prep.drop_templated_reasons(df)
sims = pd.read_parquet("cache/sbert_sim.parquet")
df["sbert_sim"] = df["resume_anon"].map(dict(zip(sims.resume_anon, sims.sbert_sim))).astype("float32")
tr, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)
tr, te = tr.reset_index(drop=True), te.reset_index(drop=True)
memory = Memory("cache/pipeline_cache", verbose=0)


def do(name, rep):
    path = f"{OUT}/{name}_{rep}.joblib"
    if os.path.exists(path):
        print("skip", path, flush=True); return joblib.load(path)
    t0 = time.time()
    r = finalize(run_search(name, tr, tr.y.values, rep, memory=memory, n_jobs=-1, verbose=0), tr, tr.y.values)
    r.search = None  # keep file small; cv numbers already stored
    joblib.dump(r, path)
    print(f"{name} {rep} done {r.cv_mean:.4f}±{r.cv_std:.4f} in {(time.time()-t0)/60:.1f} min", flush=True)
    return r


order = sys.argv[1:] or MODEL_NAMES
for n in order:
    do(n, "R1")
# RQ2: best R1 model by test macro F1
scores = {}
for n in MODEL_NAMES:
    p = f"{OUT}/{n}_R1.joblib"
    if os.path.exists(p):
        r = joblib.load(p)
        scores[n] = classification_metrics(te.y.values, r.model.predict_proba(te[["text_tfidf", "role"]])[:, 1])["macro_f1"]
if len(scores) == len(MODEL_NAMES):
    best = max(scores, key=scores.get)
    print("best R1:", best, scores, flush=True)
    do(best, "R2")
    print("ALL DONE", flush=True)
