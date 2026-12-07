"""One call from CV text to everything the dashboard shows (F3-F6, F8) plus the feedback (F5).

    from cvmodel.inference import CVAnalyzer
    from cvmodel.pipeline import analyze_cv

    analyzer = CVAnalyzer.load("artifacts")
    result = analyze_cv(analyzer, cv_text, role="data scientist")

The rule checks run on the anonymised text, so the examples quoted in the findings (and sent to the LLM)
contain no names or contact details.
"""
from __future__ import annotations

import re
import time

from .findings import build_findings
from .llm_feedback import FeedbackWriter
from .rules import SECTION_LABELS, run_checks


# Job_Description values in the dataset that are evaluation phrases, not descriptions of the job
_EVAL_PHRASES = re.compile(r"demonstrated strong skills|showed great enthusiasm|communicated ideas clearly|"
                           r"had impressive experience|exhibited excellent problem-solving", re.I)


def describe_role(job_description: str, max_chars: int = 260) -> str:
    """Readable one-line description of a position from the dataset's Job_Description, or "" if it has none."""
    text = (job_description or "").strip()
    if not text or _EVAL_PHRASES.search(text):
        return ""
    m = re.match(r"Expected_experience\s*:\s*([^,]+),\s*Domains\s*:\s*(.+)", text, re.I)
    if m:
        return f"Experience: {m.group(1).strip()}. Domains: {m.group(2).strip()}."
    text = re.sub(r"[*#_`]+", "", text)
    m = re.search(r"Job Summary:\s*(.+?)(?:\n\s*\n|Key Responsibilities|$)", text, re.S | re.I)
    text = " ".join((m.group(1) if m else text).split())
    if len(text) > max_chars:
        cut = text[:max_chars]
        text = cut[: cut.rfind(".") + 1] if "." in cut else cut.rsplit(" ", 1)[0] + "..."
    return text[:1].upper() + text[1:]


def job_context(analyzer, role: str, job_posting: str | None) -> str:
    info = analyzer.roles[role]
    ctx = f"Position: {info['display']}. {describe_role(info.get('job_description', ''), 1200)}".strip()
    if job_posting and job_posting.strip():
        ctx += f"\n\nJob posting pasted by the user:\n{job_posting.strip()[:3000]}"
    return ctx


def analyze_cv(analyzer, text: str, role: str, job_posting: str | None = None, layout: dict | None = None,
               writer: FeedbackWriter | None = None) -> dict:
    t0 = time.time()
    res = analyzer.analyze(text, role, job_posting=job_posting)
    rules = run_checks(res["resume_anon"], layout)
    info = analyzer.roles[role]
    findings = build_findings(res, rules, info["display"])
    fb = (writer or FeedbackWriter()).write(findings, res["resume_anon"], job_context(analyzer, role, job_posting))
    res.update({
        "role": role,
        "role_display": info["display"],
        "job_description": describe_role(info.get("job_description", "")),
        "sections_found": [SECTION_LABELS[s] for s in SECTION_LABELS if rules.segmented.found(s)],
        "findings": [f.to_dict() for f in findings],
        "feedback": fb.items,
        "feedback_meta": {"used_llm": fb.used_llm, "model": fb.model, "error": fb.error,
                          "n_total": fb.n_total, "n_traceable": fb.n_traceable,
                          "faithfulness": fb.faithfulness, "dropped": fb.dropped},
        "seconds": round(time.time() - t0, 2),
    })
    return res
