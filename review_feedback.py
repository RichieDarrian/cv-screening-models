"""Increment 2 evaluation, part 2: agreement, correctness and the internal review decision.

    py review_feedback.py                       # after both raters filled their sheets
    py review_feedback.py --resolved            # after the disagreements were decided together

1. Reads results/feedback_eval/rating_rater1.xlsx and rating_rater2.xlsx (column "benar": 1/0 or ya/tidak).
2. Cohen's kappa between the two raters (Persamaan 2.26), before any discussion.
3. Writes disagreements.xlsx with an empty column "keputusan_bersama". Decide those items together, fill
   the column, then run again with --resolved.
4. Proportion of correct items from the final ratings and the decision against the three criteria
   (FR >= 90%, kappa >= 0.61, correct >= 80%). Saved to review_summary.json for the iteration log (Tabel 3.11).
"""
import argparse
import json
import os

import pandas as pd

from cvmodel.agreement import (REVIEW_CRITERIA, cohen_kappa, final_ratings, landis_koch, parse_rating,
                               proportion_correct, review_decision)

OUT = "results/feedback_eval"


def load(r: int) -> pd.DataFrame:
    df = pd.read_excel(f"{OUT}/rating_rater{r}.xlsx", dtype=str)
    df["nilai"] = df["benar"].map(parse_rating)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resolved", action="store_true", help="read keputusan_bersama from disagreements.xlsx")
    args = ap.parse_args()

    r1, r2 = load(1), load(2)
    if list(r1.item_id) != list(r2.item_id):
        raise SystemExit("Urutan atau jumlah butir pada kedua lembar berbeda. Jangan ubah kolom item_id.")
    missing = r1.item_id[r1.nilai.isna()].tolist() + r2.item_id[r2.nilai.isna()].tolist()
    if missing:
        raise SystemExit(f"{len(missing)} butir belum dinilai, misalnya: {', '.join(missing[:5])}")

    a, b = r1.nilai.astype(int).tolist(), r2.nilai.astype(int).tolist()
    k = cohen_kappa(a, b)
    dis = r1.loc[[x != y for x, y in zip(a, b)], ["item_id", "cv_id", "id_temuan", "bukti_temuan",
                                                  "butir_umpan_balik"]].copy()
    dis["penilai_1"] = [a[i] for i in dis.index]
    dis["penilai_2"] = [b[i] for i in dis.index]

    resolved = {}
    dis_path = f"{OUT}/disagreements.xlsx"
    if args.resolved:
        d = pd.read_excel(dis_path, dtype=str)
        dec = dict(zip(d.item_id, d.keputusan_bersama.map(parse_rating)))
        idx = {item: i for i, item in enumerate(r1.item_id)}
        resolved = {idx[it]: v for it, v in dec.items() if v is not None}
    elif len(dis):
        dis["keputusan_bersama"] = ""
        dis.to_excel(dis_path, index=False)

    final = final_ratings(a, b, resolved)
    correct = proportion_correct(final)
    fr = json.load(open(f"{OUT}/traceability.json", encoding="utf-8"))["faithfulness_rate"]
    decision = review_decision(fr if fr is not None else 0.0, k["kappa"], correct)

    summary = {"n_butir": k["n"], "kappa": k["kappa"], "p_o": k["p_o"], "p_e": k["p_e"],
               "kategori_kappa": landis_koch(k["kappa"]), "n_beda": len(dis), "persen_benar": correct,
               "faithfulness_rate": fr, "kriteria": REVIEW_CRITERIA, **decision}
    json.dump(summary, open(f"{OUT}/review_summary.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    print(f"Butir dinilai           : {k['n']}")
    print(f"Cohen's kappa           : {k['kappa']:.3f} ({landis_koch(k['kappa'])}), p_o={k['p_o']:.3f}, p_e={k['p_e']:.3f}")
    print(f"Butir dengan nilai beda : {len(dis)}")
    if correct is None:
        print(f"Persen butir benar      : menunggu keputusan bersama di {dis_path}, lalu jalankan dengan --resolved")
    else:
        print(f"Persen butir benar      : {correct:.1f}%")
    print(f"Tingkat keterlacakan    : {fr}")
    for name, c in decision["kriteria"].items():
        print(f"  {name:<13} {c['nilai']} (batas {c['batas']}) -> {'lolos' if c['lolos'] else 'tidak lolos'}")
    print(f"Keputusan: {decision['keputusan']}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main()
