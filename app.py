"""cekCV: Streamlit dashboard for the CV analysis system (Increment 3, Tabel 3.7 F1-F8).

    py -m streamlit run app.py

The LLM key is read from the OPENAI_API_KEY environment variable or .streamlit/secrets.toml.
Without it the dashboard still works and shows the findings' own sentences (black-box scenario 8).
"""
from __future__ import annotations

import html
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from cvmodel.document import DocumentError, read_upload
from cvmodel.inference import CVAnalyzer
from cvmodel.pipeline import analyze_cv, describe_role
from cvmodel.report import build_report

ROOT = Path(__file__).parent
GREEN, GREY, INK = "#7ED214", "#C9C8C2", "#333333"

st.set_page_config(page_title="cekCV - Analisis CV", page_icon="📄", layout="wide")
st.markdown(f"<style>{(ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Menyiapkan model...")
def get_analyzer() -> CVAnalyzer:
    a = CVAnalyzer.load(str(ROOT / "artifacts"))
    _ = a.embedder  # load SBERT once, not on the first analysis
    return a


def esc(s) -> str:
    return html.escape(str(s))


ICON = {
    "peluang": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#5FA80C" stroke-width="2"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>',
    "kemiripan": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#5FA80C" stroke-width="2"><circle cx="9" cy="12" r="6"/><circle cx="15" cy="12" r="6"/></svg>',
    "saran": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#5FA80C" stroke-width="2"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13 7l4 4"/></svg>',
    "lowongan": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#5FA80C" stroke-width="2"><rect x="3" y="7" width="18" height="13" rx="1"/><path d="M8 7V4h8v3"/></svg>',
}


def header():
    st.markdown(
        '<div class="topbar"><a class="logo" href="#">cek<span>CV</span></a>'
        '<div class="nav"><a href="#cara-pakai">Cara pakai</a><a href="#hasil">Hasil</a>'
        '<a href="#privasi">Privasi</a><a href="#tentang">Tentang</a></div></div>'
        '<div class="hero"><h1>Cek Peluang Lolos CV Kamu</h1>'
        '<p>Unggah CV, pilih posisi, lalu lihat peluang lolos, alasannya, dan saran perbaikannya.</p></div>',
        unsafe_allow_html=True)


def tiles():
    items = [("peluang", "Peluang lolos"), ("kemiripan", "Kemiripan posisi"),
             ("saran", "Saran perbaikan"), ("lowongan", "Cocokkan lowongan")]
    st.markdown('<div class="tiles">' + "".join(f'<div class="tile">{ICON[k]}{t}</div>' for k, t in items)
                + "</div>", unsafe_allow_html=True)


def input_form(analyzer: CVAnalyzer):
    up = st.file_uploader("Unggah CV (PDF atau DOCX, maksimal 5 MB)", type=None, key="cv_file")
    roles = analyzer.role_options()
    role = st.selectbox("Posisi yang dilamar", roles, index=None, placeholder="Pilih posisi",
                        format_func=lambda r: analyzer.roles[r]["display"] + ("  (data terbatas)" if analyzer.roles[r]["limited_data"] else ""))
    if role:
        info = analyzer.roles[role]
        desc = describe_role(info.get("job_description", ""))
        st.caption((f"{desc} " if desc else "") + f"Jumlah CV latih untuk posisi ini: {info['n_train']}.")
    with st.expander("Cocokkan dengan lowongan (opsional)"):
        posting = st.text_area("Tempelkan deskripsi lowongan berbahasa Inggris", height=150, key="posting",
                               placeholder="Paste the job description here...")
    clicked = st.button("Analisis", type="primary", disabled=not (up and role), width="stretch")
    st.markdown('<div class="terms">CV hanya diproses selama sesi ini dan tidak disimpan. '
                'Data pribadi disamarkan sebelum dikirim ke layanan AI.</div>', unsafe_allow_html=True)
    return up, role, posting, clicked


def run_analysis(analyzer, up, role, posting):
    try:
        doc = read_upload(up.name, up.getvalue())
    except DocumentError as e:
        st.session_state.pop("result", None)
        st.error(e.message)
        return
    with st.spinner("Menganalisis CV..."):
        res = analyze_cv(analyzer, doc.text, role, job_posting=posting or None, layout=doc.layout)
    res["file_name"] = up.name
    st.session_state["result"] = res


# ------------------------------------------------------------------ results
def shap_chart(res: dict):
    rows = [{"kata": d["term"], "shap": d["shap"], "arah": "menaikkan"} for d in res["shap_up"][:8]]
    rows += [{"kata": d["term"], "shap": d["shap"], "arah": "menurunkan"} for d in res["shap_down"][:8]]
    if not rows:
        st.caption("Tidak ada kata yang cukup berpengaruh untuk ditampilkan.")
        return
    df = pd.DataFrame(rows).sort_values("shap", ascending=False)
    top = df.iloc[0]
    title = (f'"{top.kata}" paling menaikkan peluang lolos CV kamu' if top.shap > 0
             else "Tidak ada kata yang menaikkan peluang lolos CV kamu")
    chart = (alt.Chart(df).mark_bar(size=16, cornerRadiusEnd=3)
             .encode(y=alt.Y("kata:N", sort=list(df.kata), title=None, axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelOverlap=False, labelLimit=180)),
                     x=alt.X("shap:Q", title="Nilai SHAP", axis=alt.Axis(grid=False, labelColor="#777", titleColor="#777")),
                     color=alt.Color("arah:N", scale=alt.Scale(domain=["menaikkan", "menurunkan"], range=[GREEN, GREY]), legend=None),
                     tooltip=[alt.Tooltip("kata:N", title="Kata"), alt.Tooltip("shap:Q", title="Nilai SHAP", format=".3f")])
             .properties(height=max(160, 30 * len(df)),
                         title=alt.TitleParams(title, subtitle=["Hijau menaikkan probabilitas, abu-abu menurunkan. "
                                                                "Sumber: nilai SHAP model pada CV kamu."],
                                               anchor="start", fontSize=16, color=INK, subtitleColor="#777"))
             .configure_view(strokeWidth=0))
    st.altair_chart(chart, width="stretch")


def results(res: dict):
    st.markdown('<div id="hasil"></div><div class="section-title">Hasil analisis</div>'
                f'<div class="section-sub">{esc(res["file_name"])} untuk posisi {esc(res["role_display"])}</div>',
                unsafe_allow_html=True)
    p = res["probability_select"]
    label = "select" if res["label"] == "select" else "reject"
    limited = '<span class="pill limited">data terbatas</span>' if res["limited_data"] else ""
    c1, c2 = st.columns(2)
    with c1:  # F3
        st.markdown(
            f'<div class="card"><h4>Peluang lolos</h4><div class="big">{p * 100:.0f}%'
            f'<span class="pill {label}">{label}</span>{limited}</div>'
            f'<div class="bar"><div style="width:{p * 100:.0f}%"></div></div>'
            '<div class="note">Perkiraan berdasarkan dataset penelitian, bukan keputusan rekrutmen.'
            + (" Data latih untuk posisi ini sedikit sehingga perkiraan kurang stabil." if res["limited_data"] else "")
            + "</div></div>", unsafe_allow_html=True)
    with c2:  # F4
        sim = res["sbert_similarity"]
        st.markdown(
            f'<div class="card"><h4>Kemiripan CV dengan posisi</h4><div class="big">{sim:.2f}</div>'
            f'<div class="bar"><div style="width:{max(0, sim) * 100:.0f}%"></div></div>'
            '<div class="note">Skor kemiripan makna (SBERT) antara CV dan deskripsi posisi, rentang -1 sampai 1. '
            "Skor ini informasi tambahan dan tidak dipakai untuk menghitung peluang lolos.</div></div>",
            unsafe_allow_html=True)

    # F5
    st.markdown('<div class="section-title">Saran perbaikan</div>', unsafe_allow_html=True)
    meta = res["feedback_meta"]
    if not meta["used_llm"] or meta.get("error"):
        st.info("Kalimat saran otomatis sedang tidak tersedia, jadi temuan sistem ditampilkan langsung.")
    if res["feedback"]:
        for it in res["feedback"]:
            st.markdown(f'<div class="fb">{esc(it["teks"])}<div class="ids">dasar: {", ".join(map(esc, it["id_temuan"]))}</div></div>',
                        unsafe_allow_html=True)
    else:
        st.success("Tidak ada temuan yang perlu diperbaiki.")
    with st.expander("Lihat temuan sistem"):
        st.dataframe(pd.DataFrame([{"ID": f["id"], "Jenis": f["jenis"], "Bukti": str(f["bukti"])} for f in res["findings"]]),
                     hide_index=True, width="stretch")

    # F6
    st.markdown('<div class="section-title">Kata yang memengaruhi peluang</div>', unsafe_allow_html=True)
    with st.container(border=True):
        shap_chart(res)
    if res["missing_keywords"]:
        st.markdown("Kata standar posisi yang belum ada pada CV: "
                    + "".join(f'<span class="chip">{esc(k)}</span>' for k in res["missing_keywords"][:10]),
                    unsafe_allow_html=True)

    # F8 (only when a posting was pasted)
    jm = res.get("job_match")
    if jm:
        st.markdown('<div class="section-title">Kecocokan dengan lowongan</div>', unsafe_allow_html=True)
        terms = "".join(f'<span class="chip">{esc(t)}</span>' for t in jm["missing_terms"]) or "semua istilah penting sudah ada"
        st.markdown(f'<div class="card"><h4>Kemiripan CV dengan lowongan</h4><div class="big">{jm["similarity"]:.2f}</div>'
                    f'<div class="note" style="margin-bottom:6px">Istilah penting lowongan yang belum ada pada CV:</div>{terms}</div>',
                    unsafe_allow_html=True)
    # F7
    st.markdown('<div class="section-title">Unduh laporan</div>', unsafe_allow_html=True)
    stem = Path(res["file_name"]).stem
    st.download_button("Unduh laporan PDF", data=build_report(res), file_name=f"laporan_cekCV_{stem}.pdf",
                       mime="application/pdf", width="stretch")
    st.caption(f"Waktu analisis {res['seconds']:.1f} detik.")


def guide():
    st.markdown(
        '<div id="cara-pakai" class="section-title" style="text-align:center">Cara memakai cekCV</div>'
        '<div class="steps">'
        '<div class="step"><div class="num">1</div><b>Unggah CV</b><span>Pilih berkas PDF atau DOCX berbahasa Inggris, maksimal 5 MB.</span></div>'
        '<div class="step"><div class="num">2</div><b>Pilih posisi</b><span>Pilih posisi yang dilamar. Tempelkan lowongan bila ingin dicocokkan.</span></div>'
        '<div class="step"><div class="num">3</div><b>Lihat hasil</b><span>Baca peluang lolos, kata yang berpengaruh, dan saran perbaikannya.</span></div>'
        "</div>"
        '<div class="faq" id="privasi"><h4>Apakah CV saya disimpan?</h4><p>Tidak. CV hanya diproses selama sesi berlangsung. '
        "Nama dan kontak disamarkan sebelum teks dikirim ke layanan AI untuk menyusun kalimat saran.</p>"
        '<h4>Seberapa akurat peluang lolosnya?</h4><p>Peluang lolos adalah perkiraan model yang dilatih pada dataset CV '
        "sintetis berbahasa Inggris, dengan macro F1-score 0,66 pada data uji. Pakai sebagai alat bantu awal, bukan penentu.</p>"
        '<h4 id="tentang">Siapa yang membuat cekCV?</h4><p>Kelompok 9 LA09, mata kuliah Software Engineering, BINUS University.</p></div>'
        '<div class="footer">cekCV 2026 · Kelompok 9 LA09 BINUS University · Dataset: Resume-Screening-Dataset (MIT)</div>',
        unsafe_allow_html=True)


def main():
    header()
    analyzer = get_analyzer()
    up, role, posting, clicked = input_form(analyzer)
    tiles()
    if clicked:
        run_analysis(analyzer, up, role, posting)
    if "result" in st.session_state:
        results(st.session_state["result"])
    guide()


main()
