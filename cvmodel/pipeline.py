"""One call from CV text to everything the dashboard shows (F3-F6, F8) plus the feedback (F5).

    from cvmodel.inference import CVAnalyzer
    from cvmodel.pipeline import analyze_cv

    analyzer = CVAnalyzer.load("artifacts")
    result = analyze_cv(analyzer, cv_text, role="data scientist")

The rule checks run on the anonymised text, so the examples quoted in the findings (and sent to the LLM)
contain no names or contact details.
"""
from __future__ import annotations

import time

from .findings import build_findings
from .llm_feedback import FeedbackWriter
from .rules import SECTION_LABELS, run_checks


def job_context(analyzer, role: str, job_posting: str | None) -> str:
    info = analyzer.roles[role]
    ctx = f"Posisi: {info['display']}. {info.get('job_description', '')}".strip()
    if job_posting and job_posting.strip():
        ctx += f"\n\nLowongan yang ditempelkan pengguna:\n{job_posting.strip()[:3000]}"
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
        "job_description": info.get("job_description", ""),
        "sections_found": [SECTION_LABELS[s] for s in SECTION_LABELS if rules.segmented.found(s)],
        "findings": [f.to_dict() for f in findings],
        "feedback": fb.items,
        "feedback_meta": {"used_llm": fb.used_llm, "model": fb.model, "error": fb.error,
                          "n_total": fb.n_total, "n_traceable": fb.n_traceable,
                          "faithfulness": fb.faithfulness, "dropped": fb.dropped},
        "seconds": round(time.time() - t0, 2),
    })
    return res
