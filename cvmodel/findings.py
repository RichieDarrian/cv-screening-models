"""Structured findings (subbab 3.3.7, langkah 3).

Each finding from SHAP and the rule checks is stored as JSON with four attributes: ID, jenis (type),
bukti (evidence) and sumber (source). The LLM may only write feedback that cites these IDs, and the
dashboard falls back to the short `pesan` of each finding when no LLM sentence is available.

ID prefixes
    K  kata kunci kurang     industry-standard word of the position that is not in the CV (SHAP)
    B  bagian kosong         section missing or empty (rules a)
    C  capaian terukur       bullets without a number, percentage or money value (rules b)
    V  kata kerja aksi       experience bullets without an action verb at the start (rules c)
    A  keterbacaan ATS       layout problems for an applicant tracking system (rules d)
    L  istilah lowongan      important words of the pasted job posting that are not in the CV (F8)
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import asdict, dataclass

from .rules import SECTION_LABELS, RuleResult

# Fallback sentences use **double asterisks** around the part the reader should notice first; the dashboard and
# the PDF report show it in bold.
ATS_MESSAGES = {
    "judul_tidak_dikenali": "The section headings of your CV were not recognised. **Use standard headings** such as "
                            "Summary, Experience, Education, and Skills so an ATS can split the content.",
    "tabel": "Your CV contains a table. Some ATS read table cells out of order, so **write that content as plain text**.",
    "gambar": "Your CV contains images or icons. Text inside images cannot be read by an ATS, so **put important "
              "information in plain text**.",
    "dua_kolom": "Your CV uses a two-column layout. An ATS may merge lines from both columns, so **a single-column "
                 "layout is safer**.",
    "kotak_teks": "Your CV contains text boxes. Text inside text boxes is often skipped when an ATS reads a CV, so "
                  "**move that text into the main body**.",
    "teks_sebagian": "Part of your CV text cannot be read by a machine. **Export the CV again from a word processor** "
                     "instead of using a scan.",
}

# English names of the ATS issue codes, shown in the evidence column
ATS_ISSUE_LABELS = {
    "judul_tidak_dikenali": "Unrecognised section headings",
    "tabel": "Table",
    "gambar": "Images or icons",
    "dua_kolom": "Two-column layout",
    "kotak_teks": "Text boxes",
    "teks_sebagian": "Unreadable text",
}

# English labels of the finding types, for the dashboard and the PDF report
TYPE_LABELS = {
    "kata_kunci_kurang": "Missing keyword",
    "bagian_kosong": "Missing section",
    "capaian_tidak_terukur": "No measurable result",
    "tanpa_kata_kerja_aksi": "No action verb",
    "keterbacaan_ats": "ATS readability",
    "istilah_lowongan_kurang": "Missing job posting term",
}

MAX_KEYWORDS = 5
MAX_EXAMPLES = 3


@dataclass
class Finding:
    id: str
    jenis: str
    bukti: dict
    sumber: str          # "shap", "aturan" or "lowongan"
    pesan: str           # short fallback sentence (English) shown when no LLM sentence is available

    def to_dict(self) -> dict:
        return asdict(self)

    def for_llm(self) -> dict:
        """What the LLM sees: no fallback sentence, so it writes its own."""
        return {"id": self.id, "jenis": self.jenis, "bukti": self.bukti, "sumber": self.sumber}


def _short(s: str, n: int = 140) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 3].rstrip() + "..."


def build_findings(analysis: dict, rules: RuleResult, role_display: str = "") -> list[Finding]:
    out: list[Finding] = []
    pos = role_display or "this position"

    # K: industry-standard words missing from the CV, in order of their mean SHAP value
    std = {s["term"]: s for s in analysis.get("industry_standard", [])}
    for i, term in enumerate(analysis.get("missing_keywords", [])[:MAX_KEYWORDS], 1):
        out.append(Finding(
            f"K{i}", "kata_kunci_kurang",
            {"keyword": term, "position": pos, "mean_shap": round(float(std.get(term, {}).get("mean_shap", 0)), 4)},
            "shap",
            f"Selected {pos} CVs often mention **\"{term}\"**, but your CV does not. If you have related experience, "
            f"**describe it in your experience or projects**."))

    # B: missing or empty sections
    for i, sec in enumerate(rules.empty_sections, 1):
        found = rules.segmented.found(sec)
        out.append(Finding(
            f"B{i}", "bagian_kosong",
            {"section": SECTION_LABELS[sec], "status": "empty" if found else "not found"},
            "aturan",
            f"The **{SECTION_LABELS[sec]} section is {'empty' if found else 'missing'}** in your CV."))

    # C: bullets without a measurable result
    if rules.unquantified:
        n, tot = len(rules.unquantified), len(rules.bullets)
        out.append(Finding(
            "C1", "capaian_tidak_terukur",
            {"count": n, "of": tot, "examples": [_short(b) for b in rules.unquantified[:MAX_EXAMPLES]]},
            "aturan",
            f"**{n} of {tot}** experience or project bullet points have no number, percentage, or money value. "
            f"**Add measurable results**, such as the number of users or a percentage improvement."))

    # V: experience bullets that do not start with an action verb
    if rules.no_action_verb:
        n, tot = len(rules.no_action_verb), len(rules.experience_bullets)
        out.append(Finding(
            "V1", "tanpa_kata_kerja_aksi",
            {"count": n, "of": tot, "examples": [_short(b) for b in rules.no_action_verb[:MAX_EXAMPLES]]},
            "aturan",
            f"**{n} of {tot}** experience bullet points do not start with an action verb. **Start them with words "
            f"such as \"Developed\", \"Led\", or \"Improved\"**."))

    # A: ATS readability
    for i, issue in enumerate(rules.ats_issues, 1):
        out.append(Finding(f"A{i}", "keterbacaan_ats", {"issue": issue["kode"], "detail": issue["bukti"]},
                           "aturan", ATS_MESSAGES[issue["kode"]]))

    # L: job posting terms missing from the CV (only when a posting was pasted, F8)
    jm = analysis.get("job_match")
    if jm and jm.get("missing_terms"):
        terms = jm["missing_terms"]
        out.append(Finding(
            "L1", "istilah_lowongan_kurang", {"terms": terms, "posting_similarity": round(jm["similarity"], 3)},
            "lowongan",
            "Important terms from the job posting that are not in your CV: **" + ", ".join(terms) + "**."))
    return out


EVIDENCE_LABELS = {
    "keyword": "Keyword",
    "mean_shap": "Average effect for this position",
    "section": "Section",
    "status": "Status",
    "count": "Lines affected",
    "examples": "Examples",
    "issue": "Issue",
    "detail": "Detail",
    "terms": "Terms",
    "posting_similarity": "Job posting similarity",
}
EVIDENCE_HIDDEN = {"position", "of"}  # the position is already on the page, "of" is shown with "count"


def evidence_items(f: dict) -> list[tuple[str, str | list[str]]]:
    """A finding's evidence as (label, value) pairs; a list value is shown as sub-bullets."""
    b = f["bukti"]
    out = []
    for k, v in b.items():
        if k in EVIDENCE_HIDDEN:
            continue
        label = EVIDENCE_LABELS.get(k, k.replace("_", " ").capitalize())
        if k == "count" and "of" in b:
            v = f"{v} of {b['of']}"
        elif k == "issue":
            v = ATS_ISSUE_LABELS.get(v, v)
        elif k == "mean_shap":
            v = f"{float(v):+.3f}"
        elif isinstance(v, list):
            v = [str(x) for x in v]
        out.append((label, v if isinstance(v, list) else str(v)))
    return out


_BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)


def bold_html(text: str) -> str:
    """Escape a suggestion and turn its **marked** parts into <b>bold</b> (dashboard and PDF report)."""
    s = _BOLD.sub(lambda m: "\x00" + m.group(1) + "\x01", str(text)).replace("**", "")
    s = html.escape(s, quote=False)
    return s.replace("\x00", "<b>").replace("\x01", "</b>")


def plain_text(text: str) -> str:
    """A suggestion without its bold markers (rating sheets, plain-text exports)."""
    return _BOLD.sub(lambda m: m.group(1), str(text)).replace("**", "")


def evidence_text(f: dict) -> str:
    """One-line English description of a finding's evidence."""
    return "; ".join(f"{k}: {', '.join(v) if isinstance(v, list) else v}" for k, v in evidence_items(f))


def findings_json(findings: list[Finding]) -> str:
    return json.dumps([f.for_llm() for f in findings], ensure_ascii=False, indent=1)
