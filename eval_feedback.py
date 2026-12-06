"""Increment 2 evaluation, part 1: traceability on 40 test CVs and the rating sheets for the two raters.

    py eval_feedback.py                 # needs OPENAI_API_KEY (and cache/ from the notebook)
    py eval_feedback.py --n 40 --seed 42

Steps
1. Rebuild the test split exactly as eval_full.py (seed 42) and draw 40 CVs, 20 select and 20 reject.
2. Run the full pipeline (model, SHAP, rule checks, LLM) on each CV.
3. Faithfulness rate (Persamaan 2.22) over all items the LLM returned, before untraceable items are dropped.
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
import json
import os
import warnings

import pandas as pd
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore")
from cvmodel import SEED
from cvmodel import preprocessing as prep
from cvmodel.inference import CVAnalyzer
from cvmodel.llm_feedback import FeedbackWriter, faithfulness_rate
from cvmodel.pipeline import analyze_cv

OUT = "results/feedback_eval"


def test_split():
    df = pd.read_parquet("cache/preprocessed.parquet")
    df, _ = prep.drop_templated_reasons(df)
    _, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)
    return te.reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--allow-fallback", action="store_true",
                    help="run without an API key (template sentences only, for checking the script)")
    args = ap.parse_args()

    writer = FeedbackWriter()
    if not writer.available and not args.allow_fallback:
        raise SystemExit("OPENAI_API_KEY belum diatur. Set dulu, misalnya: set OPENAI_API_KEY=sk-...")

    te = test_split()
    half = args.n // 2
    sample = pd.concat([te[te.y == 1].sample(half, random_state=args.seed),
                        te[te.y == 0].sample(args.n - half, random_state=args.seed)]).reset_index(drop=True)
    analyzer = CVAnalyzer.load("artifacts")
    os.makedirs(f"{OUT}/cv_texts", exist_ok=True)

    per_cv, all_items, rating_rows = [], [], []
    with open(f"{OUT}/findings.jsonl", "w", encoding="utf-8") as fj:
        for i, row in sample.iterrows():
            cv_id = f"cv_{i + 1:02d}"
            res = analyze_cv(analyzer, row.resume_clean, row.role, writer=writer)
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
               "model": writer.model, "per_cv": per_cv}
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
