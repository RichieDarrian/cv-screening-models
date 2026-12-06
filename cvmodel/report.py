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
                            bottomMargin=1.8 * cm, title="Laporan Analisis CV", author="cekCV")
    W = A4[0] - 4 * cm
    s = []
    s.append(Paragraph('cek<font color="#7ED214">CV</font>', ParagraphStyle("logo", parent=H1, fontSize=14)))
    s.append(_p("Laporan Analisis CV", H1))
    s.append(_p(f"Berkas: {res.get('file_name', '-')}   |   Posisi: {res['role_display']}   |   "
                f"Dibuat: {datetime.now():%d-%m-%Y %H:%M}", SMALL))
    s.append(Spacer(1, 8))

    # F3, F4
    label = res["label"]
    rows = [["Hasil", "Nilai", "Keterangan"],
            [_p("Peluang lolos", CELL), _p(f"{res['probability_select'] * 100:.0f}% ({label})", CELL),
             _p("Perkiraan berdasarkan dataset penelitian, bukan keputusan rekrutmen."
                + (" Posisi ini memiliki data latih terbatas." if res["limited_data"] else ""), CELL)],
            [_p("Kemiripan CV dengan posisi", CELL), _p(f"{res['sbert_similarity']:.2f}", CELL),
             _p("Skor SBERT, rentang -1 sampai 1. Tidak dipakai untuk menghitung peluang lolos.", CELL)]]
    jm = res.get("job_match")
    if jm:
        rows.append([_p("Kemiripan CV dengan lowongan", CELL), _p(f"{jm['similarity']:.2f}", CELL),
                     _p("Lowongan yang ditempelkan pengguna.", CELL)])
    s.append(_table(rows, [0.3 * W, 0.18 * W, 0.52 * W]))

    # F5
    s.append(_p("Saran perbaikan", H2))
    meta = res.get("feedback_meta", {})
    if not meta.get("used_llm"):
        s.append(_p("Kalimat saran otomatis tidak tersedia saat analisis, jadi temuan sistem ditulis langsung.", SMALL))
    if res["feedback"]:
        rows = [["No", "Saran", "Dasar temuan"]]
        for i, it in enumerate(res["feedback"], 1):
            rows.append([_p(i, CELL), _p(it["teks"], CELL), _p(", ".join(it["id_temuan"]), CELL)])
        s.append(_table(rows, [0.07 * W, 0.75 * W, 0.18 * W]))
    else:
        s.append(_p("Tidak ada temuan yang perlu diperbaiki."))

    s.append(_p("Temuan sistem", H2))
    rows = [["ID", "Jenis", "Bukti"]]
    for f in res["findings"]:
        bukti = "; ".join(f"{k}: {', '.join(map(str, v)) if isinstance(v, list) else v}" for k, v in f["bukti"].items())
        rows.append([_p(f["id"], CELL), _p(f["jenis"].replace("_", " "), CELL), _p(bukti, CELL)])
    s.append(_table(rows, [0.08 * W, 0.24 * W, 0.68 * W]))

    # F6
    s.append(_p("Kata yang memengaruhi peluang (nilai SHAP)", H2))
    up, down = res["shap_up"][:10], res["shap_down"][:10]
    n = max(len(up), len(down))
    rows = [["Menaikkan", "SHAP", "Menurunkan", "SHAP"]]
    for i in range(n):
        u = up[i] if i < len(up) else None
        d = down[i] if i < len(down) else None
        rows.append([u["term"] if u else "", f"{u['shap']:+.3f}" if u else "",
                     d["term"] if d else "", f"{d['shap']:+.3f}" if d else ""])
    if n:
        s.append(_table(rows, [0.32 * W, 0.18 * W, 0.32 * W, 0.18 * W]))
    if res["missing_keywords"]:
        s.append(Spacer(1, 6))
        s.append(_p("Kata standar posisi yang belum ada pada CV: " + ", ".join(res["missing_keywords"][:15]) + "."))

    # F8
    if jm:
        s.append(_p("Kecocokan dengan lowongan", H2))
        s.append(_p("Istilah penting lowongan yang belum ada pada CV: "
                    + (", ".join(jm["missing_terms"]) or "tidak ada") + "."))

    s.append(Spacer(1, 14))
    s.append(_p("cekCV, Kelompok 9 LA09 BINUS University. CV tidak disimpan. Peluang lolos adalah perkiraan model "
                "yang dilatih pada dataset CV sintetis berbahasa Inggris.", SMALL))
    doc.build(s)
    return buf.getvalue()
