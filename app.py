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
from cvmodel.findings import TYPE_LABELS, evidence_items
from cvmodel.inference import CVAnalyzer
from cvmodel.pipeline import analyze_cv, describe_role
from cvmodel.report import build_report

ROOT = Path(__file__).parent
GREEN, GREY, INK = "#7ED214", "#C9C8C2", "#333333"
GREEN_TEXT, GREY_TEXT = "#4E8A0A", "#8C8A82"  # darker steps of the bar colours, readable as text
REPO_URL = "https://github.com/RichieDarrian/cv-screening-models"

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
        '</div>'
        '<div class="hero"><h1>Check Your CV\'s Chance of Selection</h1>'
        '<p>Upload your CV, pick a position, and see your chance of selection, the reasons, and how to improve.</p></div>',
        unsafe_allow_html=True)


def tiles():
    items = [("peluang", "Chance of selection"), ("kemiripan", "Position similarity"),
             ("saran", "Suggestions")]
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
        if desc:
            st.caption(desc)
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
def evidence_html(f: dict) -> str:
    items = []
    for label, v in evidence_items(f):
        if isinstance(v, list):
            items.append(f"<li>{esc(label)}:<ul>" + "".join(f"<li>{esc(x)}</li>" for x in v) + "</ul></li>")
        else:
            items.append(f"<li>{esc(label)}: {esc(v)}</li>")
    return "<ul>" + "".join(items) + "</ul>"


def shap_chart(res: dict):
    rows = [{"kata": d["term"], "shap": d["shap"], "arah": "raises"} for d in res["shap_up"][:8]]
    rows += [{"kata": d["term"], "shap": d["shap"], "arah": "lowers"} for d in res["shap_down"][:8]]
    if not rows:
        st.caption("No word has enough influence to show.")
        return
    df = pd.DataFrame(rows).sort_values("shap", ascending=False)
    top = df.iloc[0]
    up = f'<span style="color:{GREEN_TEXT}">raises</span>'
    down = f'<span style="color:{GREY_TEXT}">lower</span>'
    if top.shap > 0:
        title = f'"{esc(top.kata)}" {up} your chance of selection the most, the words in grey {down} it'
    else:
        title = f'No word in your CV raises your chance of selection, the words in grey {down} it'
    st.markdown(f'<div class="chart-title">{title}</div>', unsafe_allow_html=True)
    chart = (alt.Chart(df).mark_bar(size=16, cornerRadiusEnd=3)
             .encode(y=alt.Y("kata:N", sort=list(df.kata), title=None, axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelOverlap=False, labelLimit=180)),
                     x=alt.X("shap:Q", title="Effect on your chance of selection", axis=alt.Axis(grid=False, labelColor="#777", titleColor="#777")),
                     color=alt.Color("arah:N", scale=alt.Scale(domain=["raises", "lowers"], range=[GREEN, GREY]), legend=None),
                     tooltip=[alt.Tooltip("kata:N", title="Word"), alt.Tooltip("shap:Q", title="Effect", format="+.3f")])
             .properties(height=max(160, 30 * len(df)))
             .configure_view(strokeWidth=0))
    st.altair_chart(chart, width="stretch")
    st.caption("For technical readers: the effect of each word is its SHAP value for your CV, "
               "computed from the model that estimates the chance of selection.")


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
            '<div class="note">How closely the meaning of your CV matches a typical description of this position. '
            "Higher is closer. It is calculated with SBERT, a language model that compares meaning rather than exact words, "
            "and it does not change your chance of selection.</div></div>",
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
        st.markdown('<table class="findings"><tr><th>ID</th><th>Type</th><th>Evidence</th></tr>'
                    + "".join(f'<tr><td>{esc(f["id"])}</td><td>{esc(TYPE_LABELS.get(f["jenis"], f["jenis"]))}</td>'
                              f'<td>{evidence_html(f)}</td></tr>' for f in res["findings"])
                    + "</table>", unsafe_allow_html=True)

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
        '<div class="step"><div class="num">3</div><b>Read the results</b><span>See your chance of selection, the words that matter, and how to improve.</span></div>'
        "</div>"
        '<div class="faq" id="privacy"><h4>Is my CV stored?</h4><p>No. Your CV is only processed during the session. '
        "Names and contact details are masked before the text is sent to the AI service that writes the suggestions.</p>"
        '<h4>How accurate is the chance of selection?</h4><p>It is an estimate from a model trained on a synthetic '
        "English CV dataset. On CVs it had never seen, it was right about 65 times out of 100. Use it as a first check, not as the final word.</p>"
        f'<h4 id="about">Who made CVCheck?</h4><p>See our team and the source code on <a href="{REPO_URL}" target="_blank">GitHub</a>.</p></div>'
        '<div class="footer">CVCheck © 2026</div>',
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
