"""PDF report of one analysis (F7, black-box scenario 9): every result the dashboard shows."""
from __future__ import annotations

import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .findings import TYPE_LABELS, bold_html, evidence_items

GREEN = colors.HexColor("#7ED214")
PALE = colors.HexColor("#EEF8E3")
INK = colors.HexColor("#333333")
MUTED = colors.HexColor("#6B6B6B")

_ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_ss["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=INK,
                    alignment=TA_LEFT, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=_ss["Heading2"], fontName="Helvetica-Bold", fontSize=13, textColor=INK,
                    spaceBefore=12, spaceAfter=6)
BODY = ParagraphStyle("body", parent=_ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11, textColor=MUTED)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9, leading=12)


def _p(text, style=BODY):
    return Paragraph(escape(str(text)), style)



def _evidence(f: dict) -> str:
    """Evidence as bullet lines inside a table cell."""
    out = []
    for label, v in evidence_items(f):
        if isinstance(v, list):
            out.append(f"&bull; {escape(label)}:" + "".join(f"<br/>&nbsp;&nbsp;&nbsp;- {escape(x)}" for x in v))
        else:
            out.append(f"&bull; {escape(label)}: {escape(v)}")
    return "<br/>".join(out)

def _table(rows, widths, header=True):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9D9D9")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), PALE), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def build_report(res: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title="CV Analysis Report", author="CVCheck")
    W = A4[0] - 4 * cm
    s = []
    s.append(Paragraph('CV<font color="#7ED214">Check</font>', ParagraphStyle("logo", parent=H1, fontSize=14)))
    s.append(_p("CV Analysis Report", H1))
    s.append(_p(f"File: {res.get('file_name', '-')}   |   Position: {res['role_display']}   |   "
                f"Created: {datetime.now():%Y-%m-%d %H:%M}", SMALL))
    s.append(Spacer(1, 8))

    # F3, F4
    label = res["label"]
    rows = [["Result", "Value", "Note"],
            [_p("Chance of selection", CELL), _p(f"{res['probability_select'] * 100:.0f}% ({label})", CELL),
             _p("An estimate based on a research dataset, not a hiring decision."
                + (" This position has limited training data." if res["limited_data"] else ""), CELL)],
            [_p("CV-position similarity", CELL), _p(f"{res['sbert_similarity']:.2f}", CELL),
             _p("How closely the meaning of the CV matches a typical description of the position, calculated with SBERT. "
                "Higher is closer. It does not change the chance of selection.", CELL)]]
    jm = res.get("job_match")
    if jm:
        rows.append([_p("CV-job posting similarity", CELL), _p(f"{jm['similarity']:.2f}", CELL),
                     _p("Job posting pasted by the user.", CELL)])
    s.append(_table(rows, [0.3 * W, 0.18 * W, 0.52 * W]))

    # F5
    s.append(_p("Suggestions", H2))
    meta = res.get("feedback_meta", {})
    if not meta.get("used_llm"):
        s.append(_p("AI-written suggestions were not available during this analysis, so the system findings are listed directly.", SMALL))
    if res["feedback"]:
        rows = [["No", "Suggestion", "Based on"]]
        for i, it in enumerate(res["feedback"], 1):
            rows.append([_p(i, CELL), Paragraph(bold_html(it["teks"]), CELL), _p(", ".join(it["id_temuan"]), CELL)])
        s.append(_table(rows, [0.07 * W, 0.75 * W, 0.18 * W]))
    else:
        s.append(_p("No issues found."))

    s.append(_p("System findings", H2))
    rows = [["ID", "Type", "Evidence"]]
    for f in res["findings"]:
        rows.append([_p(f["id"], CELL), _p(TYPE_LABELS.get(f["jenis"], f["jenis"]), CELL), Paragraph(_evidence(f), CELL)])
    s.append(_table(rows, [0.08 * W, 0.24 * W, 0.68 * W]))

    # F6
    s.append(_p("Words that affect the chance", H2))
    up, down = res["shap_up"][:10], res["shap_down"][:10]
    n = max(len(up), len(down))
    rows = [["Raises the chance", "Effect", "Lowers the chance", "Effect"]]
    for i in range(n):
        u = up[i] if i < len(up) else None
        d = down[i] if i < len(down) else None
        rows.append([u["term"] if u else "", f"{u['shap']:+.3f}" if u else "",
                     d["term"] if d else "", f"{d['shap']:+.3f}" if d else ""])
    if n:
        s.append(_table(rows, [0.32 * W, 0.18 * W, 0.32 * W, 0.18 * W]))
    if n:
        s.append(_p("For technical readers: the effect of each word is its SHAP value for this CV.", SMALL))
    if res["missing_keywords"]:
        s.append(Spacer(1, 6))
        s.append(_p("Industry-standard words not yet in your CV: " + ", ".join(res["missing_keywords"][:15]) + "."))

    # F8
    if jm:
        s.append(_p("Job posting match", H2))
        s.append(_p("Important job posting terms not yet in your CV: "
                    + (", ".join(jm["missing_terms"]) or "none") + "."))

    s.append(Spacer(1, 14))
    s.append(_p("CVCheck © 2026. Your CV is not stored. The chance of selection is an estimate "
                "from a model trained on a synthetic English CV dataset.", SMALL))
    doc.build(s)
    return buf.getvalue()
