"""Increment 2 evaluation, part 1: traceability on 40 test CVs and the rating sheets for the two raters.

    py eval_feedback.py                 # needs the LLM key in .streamlit/secrets.toml (and cache/ from the notebook)
    py eval_feedback.py --n 40 --seed 42
    py eval_feedback.py --pause 6 --retries 4      # free LLM tiers: wait between CVs, retry on 429/503

A run can be repeated: CVs whose LLM call already succeeded with the same model, the same prompt and the same
model artifacts are reused from results/feedback_eval/llm_runs/, so only the failed ones are sent again.
Rating sheets that raters have already started filling are never overwritten.

Steps
1. Rebuild the test split exactly as eval_full.py (seed 42) and draw 40 CVs, 20 select and 20 reject.
2. Run the full pipeline (model, SHAP, rule checks, LLM) on each CV.
3. Faithfulness rate (Persamaan 2.23) over all items the LLM returned, before untraceable items are dropped.
4. Write the shown items to two identical rating sheets, one per rater, plus the CV texts to check against.

Output in results/feedback_eval/:
    traceability.json       FR overall and per CV
    feedback_items.csv      every LLM item with its traceable flag
    findings.jsonl          the structured findings per CV
    rating_rater1.xlsx      sheet for rater 1  (fill column "benar" with 1 or 0)
    rating_rater2.xlsx      sheet for rater 2  (same rows, filled separately)
    cv_texts/cv_XX.txt      anonymised CV texts the raters check the items against
Then run review_feedback.py.
"""
import argparse
import hashlib
import json
import os
import re
import time
import warnings

import pandas as pd
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore")
from cvmodel import SEED
from cvmodel import preprocessing as prep
from cvmodel.inference import CVAnalyzer
from cvmodel.llm_feedback import SYSTEM_PROMPT, FeedbackWriter, faithfulness_rate
from cvmodel.pipeline import analyze_cv

OUT = "results/feedback_eval"


def run_version() -> str:
    """Changes when the prompt or the trained model changes, so older LLM runs are not reused."""
    meta = open("artifacts/metadata.json", "rb").read()
    return hashlib.sha256(SYSTEM_PROMPT.encode("utf-8") + meta).hexdigest()[:12]


def test_split():
    df = pd.read_parquet("cache/preprocessed.parquet")
    if int(df["preprocess_version"].iloc[0]) != prep.PREPROCESS_VERSION:
        raise SystemExit("cache/preprocessed.parquet berasal dari prapemrosesan lama. Jalankan ulang bagian "
                         "prapemrosesan di 01_training_models.ipynb dulu.")
    df, _ = prep.drop_templated_reasons(df)
    _, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)
    return te.reset_index(drop=True)


TRANSIENT = re.compile(r"429|500|502|503|504|RateLimit|InternalServer|ServiceUnavailable|Timeout|Connection|overloaded",
                       re.I)
DAILY = re.compile(r"per.?day|PerDay|daily", re.I)


def run_one(analyzer, row, writer, cv_id, args):
    """Analyse one CV; reuse a successful earlier LLM run, retry transient errors with growing waits."""
    cache = f"{OUT}/llm_runs/{cv_id}.json"
    if os.path.exists(cache):
        old = json.load(open(cache, encoding="utf-8"))
        if old["feedback_meta"]["used_llm"] and old["feedback_meta"]["model"] == writer.model \
                and old["role"] == row.role and old.get("run_version") == args.run_version:
            return old
    wait = max(args.pause, 10.0)
    for attempt in range(args.retries + 1):
        res = analyze_cv(analyzer, row.resume_clean, row.role, writer=writer)
        meta = res["feedback_meta"]
        err = meta["error"] or ""
        if meta["used_llm"] or not writer.available:
            break
        if DAILY.search(err):
            raise SystemExit(f"{cv_id}: kuota harian LLM habis ({err[:120]}). Jalankan lagi besok; "
                             "CV yang sudah berhasil tidak akan diulang.")
        if not TRANSIENT.search(err) or attempt == args.retries:
            break
        print(f"{cv_id}: {err[:60]} -> coba lagi dalam {wait:.0f} detik")
        time.sleep(wait)
        wait *= 2
    keep = {k: res[k] for k in ("role", "role_display", "resume_anon", "findings", "feedback", "feedback_meta")}
    keep["run_version"] = args.run_version
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False)
    if writer.available:
        time.sleep(args.pause)
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--pause", type=float, default=4.0, help="seconds to wait between LLM calls")
    ap.add_argument("--retries", type=int, default=4, help="retries per CV on 429/5xx/timeout errors")
    ap.add_argument("--allow-fallback", action="store_true",
                    help="run without an API key (template sentences only, for checking the script)")
    args = ap.parse_args()

    writer = FeedbackWriter()
    if not writer.available and not args.allow_fallback:
        raise SystemExit("Kunci LLM belum diatur. Salin .streamlit/secrets.toml.example ke .streamlit/secrets.toml "
                         "dan isi OPENAI_API_KEY dengan kunci Gemini.")
    args.run_version = run_version()
    for r in (1, 2):
        path = f"{OUT}/rating_rater{r}.xlsx"
        if os.path.exists(path) and pd.read_excel(path)["benar"].notna().any():
            raise SystemExit(f"{path} sudah mulai diisi penilai. Simpan atau pindahkan dulu file itu, "
                             "lalu jalankan lagi supaya hasil penilaian tidak tertimpa.")

    te = test_split()
    half = args.n // 2
    sample = pd.concat([te[te.y == 1].sample(half, random_state=args.seed),
                        te[te.y == 0].sample(args.n - half, random_state=args.seed)]).reset_index(drop=True)
    analyzer = CVAnalyzer.load("artifacts")
    os.makedirs(f"{OUT}/cv_texts", exist_ok=True)
    os.makedirs(f"{OUT}/llm_runs", exist_ok=True)

    per_cv, all_items, rating_rows = [], [], []
    with open(f"{OUT}/findings.jsonl", "w", encoding="utf-8") as fj:
        for i, row in sample.iterrows():
            cv_id = f"cv_{i + 1:02d}"
            res = run_one(analyzer, row, writer, cv_id, args)
            meta = res["feedback_meta"]
            fj.write(json.dumps({"cv_id": cv_id, "role": row.role, "label": int(row.y),
                                 "findings": res["findings"]}, ensure_ascii=False) + "\n")
            with open(f"{OUT}/cv_texts/{cv_id}.txt", "w", encoding="utf-8") as ft:
                ft.write(f"Posisi: {res['role_display']}\n\n{res['resume_anon']}")
            by_id = {f["id"]: f for f in res["findings"]}
            shown = res["feedback"]
            for it in shown:
                all_items.append({"cv_id": cv_id, "id_temuan": " ".join(it["id_temuan"]), "teks": it["teks"],
                                  "traceable": True, "sumber": it["sumber"]})
            for it in meta["dropped"]:
                all_items.append({"cv_id": cv_id, "id_temuan": " ".join(it["id_temuan"]), "teks": it["teks"],
                                  "traceable": False, "sumber": "llm"})
            for k, it in enumerate(shown, 1):
                rating_rows.append({
                    "item_id": f"{cv_id}-{k}", "cv_id": cv_id, "posisi": res["role_display"],
                    "id_temuan": ", ".join(it["id_temuan"]),
                    "bukti_temuan": " | ".join(json.dumps(by_id[x]["bukti"], ensure_ascii=False)
                                               for x in it["id_temuan"] if x in by_id),
                    "butir_umpan_balik": it["teks"], "benar": "", "catatan": ""})
            per_cv.append({"cv_id": cv_id, "role": row.role, "used_llm": meta["used_llm"],
                           "n_total": meta["n_total"], "n_traceable": meta["n_traceable"],
                           "faithfulness": meta["faithfulness"], "error": meta["error"]})
            print(f"{cv_id} {row.role:<28} items={len(shown):>2} FR={meta['faithfulness']}")

    n_total = sum(c["n_total"] for c in per_cv)
    n_trace = sum(c["n_traceable"] for c in per_cv)
    summary = {"n_cv": len(per_cv), "n_llm_items": n_total, "n_traceable": n_trace,
               "faithfulness_rate": faithfulness_rate(n_trace, n_total) if n_total else None,
               "cv_without_llm": [c["cv_id"] for c in per_cv if not c["used_llm"]],
               "model": writer.model, "run_version": args.run_version, "per_cv": per_cv}
    json.dump(summary, open(f"{OUT}/traceability.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    pd.DataFrame(all_items).to_csv(f"{OUT}/feedback_items.csv", index=False, encoding="utf-8-sig")
    sheet = pd.DataFrame(rating_rows)
    for r in (1, 2):
        sheet.to_excel(f"{OUT}/rating_rater{r}.xlsx", index=False)
    print(f"\nFR = {summary['faithfulness_rate']} ({n_trace}/{n_total} butir), {len(sheet)} butir untuk dinilai")
    if summary["cv_without_llm"]:
        print("CV tanpa kalimat LLM (gagal/tanpa kunci):", ", ".join(summary["cv_without_llm"]))


if __name__ == "__main__":
    main()
