"""Score the UAT questionnaire (RQ3 and RQ4).

    py uat/score_uat.py uat/responses.csv

SUS per respondent (Persamaan 2.23), compared with the benchmark 68:
    SUS = 2.5 * [ sum_{i odd} (r_i - 1) + sum_{i even} (5 - r_i) ]
Feedback usefulness items FB1-FB2: mean score (Persamaan 2.24) and the share of respondents answering 4 or 5.

Columns are found by code (SUS1 ... SUS10, FB1, FB2) or by the statement text in uat/kuesioner.md.
Writes results/uat/uat_summary.json and results/uat/feedback_likert.png (100% stacked bars).
"""
import json
import os
import sys

import pandas as pd

SUS_ITEMS = [
    "Saya rasa saya akan sering menggunakan sistem ini.",
    "Saya merasa sistem ini terlalu rumit.",
    "Saya merasa sistem ini mudah digunakan.",
    "Saya membutuhkan bantuan teknisi untuk dapat menggunakan sistem ini.",
    "Saya merasa fungsi-fungsi dalam sistem ini terintegrasi dengan baik.",
    "Saya merasa ada terlalu banyak ketidakkonsistenan dalam sistem ini.",
    "Saya rasa kebanyakan orang akan cepat belajar menggunakan sistem ini.",
    "Saya merasa sistem ini sangat merepotkan untuk digunakan.",
    "Saya merasa sangat percaya diri saat menggunakan sistem ini.",
    "Saya perlu mempelajari banyak hal sebelum dapat menggunakan sistem ini.",
]
FB_ITEMS = [
    "Saran yang diberikan relevan dengan posisi yang saya pilih.",
    "Saya tahu apa yang perlu saya ubah pada CV setelah membaca saran.",
]
SUS_BENCHMARK = 68
OUT = "results/uat"


def _norm(s: str) -> str:
    return " ".join(str(s).lower().replace("[", " ").replace("]", " ").split()).rstrip(".")


def find_column(df: pd.DataFrame, code: str, text: str) -> str:
    for c in df.columns:
        if _norm(c) == code.lower() or _norm(c).startswith(code.lower() + " ") or _norm(c).startswith(code.lower() + "."):
            return c
    key = _norm(text)[:40]
    for c in df.columns:
        if key in _norm(c):
            return c
    raise SystemExit(f"Kolom untuk {code} ('{text}') tidak ditemukan di CSV.")


def sus_score(row: list[int]) -> float:
    """Persamaan 2.23 for one respondent (answers r_1 ... r_10 on a 1-5 scale)."""
    odd = sum(row[i] - 1 for i in range(0, 10, 2))
    even = sum(5 - row[i] for i in range(1, 10, 2))
    return 2.5 * (odd + even)


def likert_chart(df_fb: pd.DataFrame, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = {1: "Sangat tidak setuju", 2: "Tidak setuju", 3: "Netral", 4: "Setuju", 5: "Sangat setuju"}
    col = {1: "#B5B5B5", 2: "#D6D6D6", 3: "#ECECEC", 4: "#A9DC6A", 5: "#7ED214"}
    fig, ax = plt.subplots(figsize=(9, 3.0))
    names = [f"FB{i + 1}" for i in range(len(FB_ITEMS))]
    for k, name in enumerate(names):
        share = df_fb[name].value_counts(normalize=True).reindex(range(1, 6), fill_value=0) * 100
        left = 0
        for v in range(1, 6):
            ax.barh(k, share[v], left=left, color=col[v], edgecolor="white", height=0.55,
                    label=labels[v] if k == 0 else None)
            if share[v] >= 8:
                ax.text(left + share[v] / 2, k, f"{share[v]:.0f}%", ha="center", va="center", fontsize=9,
                        color="white" if v == 5 else "#333")
            left += share[v]
    pos = [(df_fb[n] >= 4).mean() * 100 for n in names]
    ax.set_yticks(range(len(names)), [f"{n}: {t[:45]}..." for n, t in zip(names, FB_ITEMS)], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    fig.suptitle(f"{min(pos):.0f}-{max(pos):.0f}% responden setuju saran CVCheck bermanfaat", x=0.01, ha="left",
                 fontsize=12, fontweight="bold", color="#333")
    ax.tick_params(axis="y", length=0)
    fig.text(0.01, 0.86, f"Persentase jawaban skala Likert 1-5, n = {len(df_fb)}", fontsize=9, color="#777")
    ax.legend(ncol=5, fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.05))
    fig.text(0.01, 0.01, "Sumber: kuesioner UAT CVCheck", fontsize=7.5, color="#777")
    fig.tight_layout(rect=(0, 0.04, 1, 0.84))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(path: str):
    df = pd.read_csv(path)
    sus_cols = [find_column(df, f"SUS{i + 1}", t) for i, t in enumerate(SUS_ITEMS)]
    fb_cols = [find_column(df, f"FB{i + 1}", t) for i, t in enumerate(FB_ITEMS)]
    ans = df[sus_cols + fb_cols].apply(pd.to_numeric, errors="coerce")
    ans = ans.dropna()
    if ans.lt(1).any().any() or ans.gt(5).any().any():
        raise SystemExit("Ada jawaban di luar skala 1-5.")
    sus = ans[sus_cols].astype(int).apply(lambda r: sus_score(r.tolist()), axis=1)
    fb = ans[fb_cols].astype(int)
    fb.columns = [f"FB{i + 1}" for i in range(len(FB_ITEMS))]

    summary = {
        "n_responden": int(len(ans)), "n_dibuang_tidak_lengkap": int(len(df) - len(ans)),
        "sus_rata_rata": round(sus.mean(), 2), "sus_simpangan_baku": round(sus.std(ddof=1), 2),
        "sus_median": float(sus.median()), "acuan": SUS_BENCHMARK,
        "persen_di_atas_acuan": round((sus > SUS_BENCHMARK).mean() * 100, 1),
        "umpan_balik": {c: {"pernyataan": FB_ITEMS[i], "rata_rata": round(fb[c].mean(), 2),
                            "persen_skor_4_5": round((fb[c] >= 4).mean() * 100, 1)} for i, c in enumerate(fb.columns)},
    }
    os.makedirs(OUT, exist_ok=True)
    json.dump(summary, open(f"{OUT}/uat_summary.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    pd.DataFrame({"sus": sus}).to_csv(f"{OUT}/sus_per_respondent.csv", index=False)
    likert_chart(fb, f"{OUT}/feedback_likert.png")

    print(f"Responden: {summary['n_responden']} (dibuang karena tidak lengkap: {summary['n_dibuang_tidak_lengkap']})")
    print(f"SUS: rata-rata {summary['sus_rata_rata']}, SD {summary['sus_simpangan_baku']}, median {summary['sus_median']}"
          f" -> {'di atas' if summary['sus_rata_rata'] > SUS_BENCHMARK else 'tidak di atas'} acuan {SUS_BENCHMARK}")
    for c, v in summary["umpan_balik"].items():
        print(f"{c}: rata-rata {v['rata_rata']}, skor 4-5 = {v['persen_skor_4_5']}%  ({v['pernyataan']})")
    print(f"Tersimpan di {OUT}/")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "uat/responses.csv")
