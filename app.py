"""CVCheck: Streamlit dashboard for the CV analysis system (Increment 3, Tabel 3.7 F1-F8).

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
from cvmodel.findings import TYPE_LABELS, evidence_text
from cvmodel.inference import CVAnalyzer
from cvmodel.pipeline import analyze_cv, describe_role
from cvmodel.report import build_report

ROOT = Path(__file__).parent
GREEN, GREY, INK = "#7ED214", "#C9C8C2", "#333333"

st.set_page_config(page_title="CVCheck - CV Analysis", page_icon="📄", layout="wide")
st.markdown(f"<style>{(ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading the model...")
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
        '<div class="topbar"><a class="logo" href="#"><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="2" width="22" height="28" rx="3" fill="#7ED214"/><path d="M8 10h12M8 15h12M8 20h6" stroke="#fff" stroke-width="2" stroke-linecap="round"/><circle cx="23" cy="23" r="7" fill="#222"/><path d="M19.8 23l2.2 2.2 4-4.4" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg><span class="logo-text">CV<span>Check</span></span></a>'
        '<div class="nav"><a href="#how-to">How to use</a><a href="#results">Results</a>'
        '<a href="#privacy">Privacy</a><a href="#about">About</a></div></div>'
        '<div class="hero"><h1>Check Your CV\'s Chance of Selection</h1>'
        '<p>Upload your CV, pick a position, and see your chance of selection, the reasons and how to improve.</p></div>',
        unsafe_allow_html=True)


def tiles():
    items = [("peluang", "Chance of selection"), ("kemiripan", "Position similarity"),
             ("saran", "Suggestions"), ("lowongan", "Job posting match")]
    st.markdown('<div class="tiles">' + "".join(f'<div class="tile">{ICON[k]}{t}</div>' for k, t in items)
                + "</div>", unsafe_allow_html=True)


def input_form(analyzer: CVAnalyzer):
    up = st.file_uploader("Upload your CV (PDF or DOCX, max 5 MB)", type=None, key="cv_file")
    roles = analyzer.role_options()
    role = st.selectbox("Position you are applying for", roles, index=None, placeholder="Choose a position",
                        format_func=lambda r: analyzer.roles[r]["display"] + ("  (limited data)" if analyzer.roles[r]["limited_data"] else ""))
    if role:
        info = analyzer.roles[role]
        desc = describe_role(info.get("job_description", ""))
        st.caption((f"{desc} " if desc else "") + f"Training CVs for this position: {info['n_train']}.")
    with st.expander("Match with a job posting (optional)"):
        posting = st.text_area("Paste an English job posting", height=150, key="posting",
                               placeholder="Paste the job description here...")
    clicked = st.button("Analyze", type="primary", disabled=not (up and role), width="stretch")
    st.markdown('<div class="terms">Your CV is only processed during this session and is never stored. '
                'Personal data is masked before anything is sent to the AI service.</div>', unsafe_allow_html=True)
    return up, role, posting, clicked


def run_analysis(analyzer, up, role, posting):
    try:
        doc = read_upload(up.name, up.getvalue())
    except DocumentError as e:
        st.session_state.pop("result", None)
        st.error(e.message)
        return
    with st.spinner("Analyzing your CV..."):
        res = analyze_cv(analyzer, doc.text, role, job_posting=posting or None, layout=doc.layout)
    res["file_name"] = up.name
    st.session_state["result"] = res


# ------------------------------------------------------------------ results
def shap_chart(res: dict):
    rows = [{"kata": d["term"], "shap": d["shap"], "arah": "raises"} for d in res["shap_up"][:8]]
    rows += [{"kata": d["term"], "shap": d["shap"], "arah": "lowers"} for d in res["shap_down"][:8]]
    if not rows:
        st.caption("No word has enough influence to show.")
        return
    df = pd.DataFrame(rows).sort_values("shap", ascending=False)
    top = df.iloc[0]
    title = (f'"{top.kata}" raises your chance of selection the most' if top.shap > 0
             else "No word in your CV raises your chance of selection")
    chart = (alt.Chart(df).mark_bar(size=16, cornerRadiusEnd=3)
             .encode(y=alt.Y("kata:N", sort=list(df.kata), title=None, axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelOverlap=False, labelLimit=180)),
                     x=alt.X("shap:Q", title="SHAP value", axis=alt.Axis(grid=False, labelColor="#777", titleColor="#777")),
                     color=alt.Color("arah:N", scale=alt.Scale(domain=["raises", "lowers"], range=[GREEN, GREY]), legend=None),
                     tooltip=[alt.Tooltip("kata:N", title="Word"), alt.Tooltip("shap:Q", title="SHAP value", format=".3f")])
             .properties(height=max(160, 30 * len(df)),
                         title=alt.TitleParams(title, subtitle=["Green raises the probability, grey lowers it. "
                                                                "Source: the model's SHAP values for your CV."],
                                               anchor="start", fontSize=16, color=INK, subtitleColor="#777"))
             .configure_view(strokeWidth=0))
    st.altair_chart(chart, width="stretch")


def results(res: dict):
    st.markdown('<div id="results"></div><div class="section-title">Analysis results</div>'
                f'<div class="section-sub">{esc(res["file_name"])} for the {esc(res["role_display"])} position</div>',
                unsafe_allow_html=True)
    p = res["probability_select"]
    label = "select" if res["label"] == "select" else "reject"
    limited = '<span class="pill limited">limited data</span>' if res["limited_data"] else ""
    c1, c2 = st.columns(2)
    with c1:  # F3
        st.markdown(
            f'<div class="card"><h4>Chance of selection</h4><div class="big">{p * 100:.0f}%'
            f'<span class="pill {label}">{label}</span>{limited}</div>'
            f'<div class="bar"><div style="width:{p * 100:.0f}%"></div></div>'
            '<div class="note">An estimate based on a research dataset, not a hiring decision.'
            + (" This position has little training data, so the estimate is less stable." if res["limited_data"] else "")
            + "</div></div>", unsafe_allow_html=True)
    with c2:  # F4
        sim = res["sbert_similarity"]
        st.markdown(
            f'<div class="card"><h4>CV-position similarity</h4><div class="big">{sim:.2f}</div>'
            f'<div class="bar"><div style="width:{max(0, sim) * 100:.0f}%"></div></div>'
            '<div class="note">Semantic similarity (SBERT) between your CV and the position description, from -1 to 1. '
            "It is extra information and is not used to compute the chance of selection.</div></div>",
            unsafe_allow_html=True)

    # F5
    st.markdown('<div class="section-title">Suggestions</div>', unsafe_allow_html=True)
    meta = res["feedback_meta"]
    if not meta["used_llm"] or meta.get("error"):
        st.info("AI-written suggestions are not available right now, so the system findings are shown directly.")
    if res["feedback"]:
        for it in res["feedback"]:
            st.markdown(f'<div class="fb">{esc(it["teks"])}<div class="ids">based on: {", ".join(map(esc, it["id_temuan"]))}</div></div>',
                        unsafe_allow_html=True)
    else:
        st.success("No issues found.")
    with st.expander("Show system findings"):
        st.dataframe(pd.DataFrame([{"ID": f["id"], "Type": TYPE_LABELS.get(f["jenis"], f["jenis"]), "Evidence": evidence_text(f)}
                               for f in res["findings"]]),
                     hide_index=True, width="stretch")

    # F6
    st.markdown('<div class="section-title">Words that affect your chance</div>', unsafe_allow_html=True)
    with st.container(border=True):
        shap_chart(res)
    if res["missing_keywords"]:
        st.markdown("Industry-standard words not yet in your CV: "
                    + "".join(f'<span class="chip">{esc(k)}</span>' for k in res["missing_keywords"][:10]),
                    unsafe_allow_html=True)

    # F8 (only when a posting was pasted)
    jm = res.get("job_match")
    if jm:
        st.markdown('<div class="section-title">Job posting match</div>', unsafe_allow_html=True)
        terms = "".join(f'<span class="chip">{esc(t)}</span>' for t in jm["missing_terms"]) or "all important terms are already in your CV"
        st.markdown(f'<div class="card"><h4>CV-job posting similarity</h4><div class="big">{jm["similarity"]:.2f}</div>'
                    f'<div class="note" style="margin-bottom:6px">Important job posting terms not yet in your CV:</div>{terms}</div>',
                    unsafe_allow_html=True)
    # F7
    st.markdown('<div class="section-title">Download report</div>', unsafe_allow_html=True)
    stem = Path(res["file_name"]).stem
    st.download_button("Download PDF report", data=build_report(res), file_name=f"CVCheck_report_{stem}.pdf",
                       mime="application/pdf", width="stretch")
    st.caption(f"Analysis time: {res['seconds']:.1f} seconds.")


def guide():
    st.markdown(
        '<div id="how-to" class="section-title" style="text-align:center">How to use CVCheck</div>'
        '<div class="steps">'
        '<div class="step"><div class="num">1</div><b>Upload your CV</b><span>Choose an English CV as a PDF or DOCX file, up to 5 MB.</span></div>'
        '<div class="step"><div class="num">2</div><b>Pick a position</b><span>Choose the position you are applying for. Paste a job posting to compare.</span></div>'
        '<div class="step"><div class="num">3</div><b>Read the results</b><span>See your chance of selection, the words that matter and how to improve.</span></div>'
        "</div>"
        '<div class="faq" id="privacy"><h4>Is my CV stored?</h4><p>No. Your CV is only processed during the session. '
        "Names and contact details are masked before the text is sent to the AI service that writes the suggestions.</p>"
        '<h4>How accurate is the chance of selection?</h4><p>It is an estimate from a model trained on a synthetic '
        "English CV dataset, with a macro F1-score of 0.66 on the test data. Use it as a first check, not as the final word.</p>"
        '<h4 id="about">Who made CVCheck?</h4><p>Group 9 LA09, Software Engineering course, BINUS University.</p></div>'
        '<div class="footer">CVCheck 2026 · Group 9 LA09, BINUS University · Dataset: Resume-Screening-Dataset (MIT)</div>',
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
