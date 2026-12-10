"""Gambar 4.1-4.5 in the same style as the survey charts in Bab 3 (Gambar 3.2-3.6) and the DMV guidelines:
action title stating the finding, grey subtitle with context and n, one blue accent with grey for the rest,
value labels instead of an x-axis where possible (data-ink), bars that start at 0 (graphical integrity),
the same 0-1 scale for every macro F1 chart, a legend row and a source line."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
from sklearn.model_selection import train_test_split

from cvmodel import SEED
from cvmodel import preprocessing as prep

R, FIG = "results", "results/fig"
A = "artifacts"   # written by 01_training_models.ipynb
META = json.load(open(f"{A}/metadata.json"))
_all = pd.read_csv(f"{A}/results_all_models.csv")
M = {f"{r.model}_{r.rep}": r._asdict() for r in _all.itertuples()}
RES = {"best": META["best_model"], "final_rep": META["representation"],
       "fairness": pd.read_csv(f"{A}/fairness_per_role.csv").to_dict("records")}
MODELS = ["LR", "LinearSVM", "RF", "XGBoost"]
LABEL = {"LR": "LR", "LinearSVM": "Linear SVM", "RF": "RF", "XGBoost": "XGBoost"}   # same as Tabel 4.7

df = pd.read_parquet("cache/preprocessed.parquet")
df, _ = prep.drop_templated_reasons(df)
sims = pd.read_parquet("cache/sbert_sim.parquet")
df["sbert_sim"] = df["resume_anon"].map(dict(zip(sims.resume_anon, sims.sbert_sim)))
tr, te = train_test_split(df, test_size=0.2, stratify=df["y"], random_state=SEED)

# palette and type taken from the survey charts (Gambar 3.2-3.6)
RED = "#C0392B"
BLUE, GREY, INK, INK2, AXIS = "#1C5CAB", "#C9C8C2", "#1A1A1A", "#5A5955", "#C9C8C2"
SRC_DATA = "Sumber: Resume-Screening-Dataset (AzharAli05), olahan Kelompok 9."
W = 7.6
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman"], "font.size": 12,
                     "mathtext.fontset": "custom", "mathtext.it": "Liberation Serif:italic", "mathtext.rm": "Liberation Serif",
                     "savefig.dpi": 300})
COMMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
num = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")


def frame(h, title, subtitle, legend, left, source=SRC_DATA, bottom=0.95, top=1.15):
    """Figure with title/subtitle on top, legend row and source at the bottom; returns (fig, ax)."""
    fig = plt.figure(figsize=(W, h))
    fig.text(0.1 / W, 1 - 0.22 / h, title, fontsize=15, fontweight="bold", color=INK, va="top")
    fig.text(0.1 / W, 1 - 0.68 / h, subtitle, fontsize=12, color=INK2, va="top")
    ax = fig.add_axes([left / W, bottom / h, 1 - (left + 0.75) / W, 1 - (bottom + top) / h])
    x = 0.1 / W
    y = 0.48 / h
    for label, color in legend:
        fig.patches.append(Rectangle((x, y - 0.05 / h), 0.13 / W, 0.13 / h, transform=fig.transFigure,
                                     facecolor=color, edgecolor="none"))
        t = fig.text(x + 0.2 / W, y, label, fontsize=12, color=INK2, va="center")
        fig.canvas.draw()
        x = fig.transFigure.inverted().transform((t.get_window_extent().x1, 0))[0] + 0.3 / W
    fig.text(0.1 / W, 0.16 / h, source, fontsize=11.5, color=INK2, va="center")
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(AXIS)
    ax.tick_params(axis="y", length=0, labelsize=12, labelcolor=INK)
    return fig, ax


def hbars(ax, labels, values, hi, fmt, xmax, hi_color=None):
    hc = hi_color or BLUE
    y = np.arange(len(labels))[::-1]
    for yi, lab, v, h_ in zip(y, labels, values, hi):
        ax.barh(yi, v, height=0.62, color=hc if h_ else GREY)
        ax.text(v + xmax * 0.012, yi, fmt(v), va="center", fontsize=12,
                color=hc if h_ else INK2, fontweight="bold" if h_ else "normal",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=5)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.xaxis.set_visible(False)


disp = prep.display_role

# Gambar 4.1 ------------------------------------------------------------------------------
rc = tr.role.value_counts()
n_ok = int((rc >= prep.LIMITED_DATA_THRESHOLD).sum())
fig, ax = frame(7.4, f"Hanya {n_ok} dari {len(rc)} posisi memiliki minimal 30 data latih",
                f"Jumlah CV per posisi pada data latih setelah penyaringan (n = {len(tr):,})".replace(",", "."),
                [("minimal 30 data latih", BLUE), ("data terbatas (kurang dari 30)", GREY)], left=2.45)
hbars(ax, [disp(r) for r in rc.index], rc.values, rc.values >= prep.LIMITED_DATA_THRESHOLD, lambda v: f"{v}", rc.max() * 1.1)
fig.savefig(f"{FIG}/roles.png"); plt.close(fig)

# Gambar 4.2 ------------------------------------------------------------------------------
best = RES["best"]
mf = [M[f"{n}_R1"]["macro_f1"] for n in MODELS]
fig, ax = frame(3.4, "Keempat algoritma memberi macro F1 yang hampir sama",
                "Macro F1 pada data uji dengan representasi R1, skala 0-1 (n = 534)",
                [("model terbaik RQ1", BLUE), ("model lain", GREY)], left=1.35)
hbars(ax, [LABEL[n] for n in MODELS], mf, [n == best for n in MODELS], num, 1.0)
fig.savefig(f"{FIG}/models.png"); plt.close(fig)

# Gambar 4.3 ------------------------------------------------------------------------------
data = [tr[tr.y == 0].sbert_sim, tr[tr.y == 1].sbert_sim]
med = [float(np.median(d)) for d in data]
fig, ax = frame(3.6, "Skor kemiripan SBERT hampir sama pada CV select dan reject",
                "Cosine similarity CV terhadap nama posisi dan deskripsi pekerjaan, data latih (n = " + f"{len(tr):,}".replace(",", ".") + ")",
                [], left=1.0, bottom=0.95)
bp = ax.boxplot(data, orientation="horizontal", widths=0.5, patch_artist=True, showfliers=False,
                medianprops=dict(color=INK, lw=1.8), whiskerprops=dict(color=INK2), capprops=dict(color=INK2),
                boxprops=dict(linewidth=0))
for p_, c in zip(bp["boxes"], [GREY, GREY]):  # same colour: the point is that the two classes overlap
    p_.set_facecolor(c)
ax.set_yticks([1, 2], ["$\\it{reject}$", "$\\it{select}$"])
for i, m in enumerate(med, start=1):
    ax.text(m, i + 0.33, f"median {num(m)}", ha="center", fontsize=11.5, color=INK)
ax.set_ylim(0.5, 2.65)
ax.spines["bottom"].set_visible(True); ax.spines["bottom"].set_color(AXIS)
ax.tick_params(axis="x", colors=INK2, labelsize=11.5, length=3)
ax.xaxis.set_major_formatter(COMMA)
ax.set_xlabel("Skor kemiripan SBERT (0-1)", color=INK2, fontsize=12)
fig.savefig(f"{FIG}/sbert.png"); plt.close(fig)

# Gambar 4.4 ------------------------------------------------------------------------------
meta = json.load(open(f"{A}/metadata.json", encoding="utf-8"))
overall = meta["test_macro_f1"]   # at the tuned decision threshold, like the per-position values
f = pd.DataFrame(RES["fairness"]); f = f[f.n_test >= 10].sort_values("macro_f1", ascending=False)
low = f[overall - f.macro_f1 > 0.10]
title = (f"Hanya {disp(low.role.iloc[0])} tertinggal lebih dari 0,10 dari kinerja keseluruhan" if len(low) == 1
         else f"{len(low)} posisi tertinggal lebih dari 0,10 dari kinerja keseluruhan")
thr = f"{meta['threshold']:.2f}".replace(".", ",")
fig, ax = frame(4.3, title, f"Macro F1 per posisi pada data uji dengan ambang {thr}, skala 0-1, minimal 10 CV uji",
                [], left=2.2, bottom=0.6)
hbars(ax, [f"{disp(r)} (n = {n})" for r, n in zip(f.role, f.n_test)], f.macro_f1.values,
      (overall - f.macro_f1 > 0.10).values, num, 1.0, hi_color=RED)
ax.axvline(overall, color=INK, lw=1, ls="--", zorder=1)
ax.text(overall, len(f) - 0.3, f" keseluruhan {num(overall)}", fontsize=11.5, color=INK, va="bottom")
fig.savefig(f"{FIG}/fairness.png"); plt.close(fig)

# Gambar 4.5 ------------------------------------------------------------------------------
long = pd.read_csv(f"{A}/industry_standards.csv")
s5 = long[long.role == "data scientist"].sort_values("mean_shap", ascending=False)
top3 = s5.term.iloc[:3].tolist()
fig, ax = frame(5.6, f"“{top3[0]}”, “{top3[1]}”, dan “{top3[2]}” paling menaikkan peluang lolos",
                f"Rata-rata nilai SHAP pada {int(s5.n_select.iloc[0])} CV select Data Scientist di data latih (Persamaan 3.2)",
                [("tiga kata teratas", BLUE), ("kata standar industri lainnya", GREY)], left=1.45)
hbars(ax, s5.term.tolist(), s5.mean_shap.values, [t in top3 for t in s5.term], lambda v: num(v, 3), s5.mean_shap.max() * 1.15)
fig.savefig(f"{FIG}/standards_ds.png"); plt.close(fig)
print("figures ok")
