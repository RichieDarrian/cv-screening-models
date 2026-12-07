"""End-to-end checks on the trained model (black-box scenarios 7, 9, 11, 12). Skipped without artifacts/."""
import os

import pytest

from conftest import ROOT, read

pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "artifacts", "model_bundle.joblib")),
                                reason="artifacts/ not available")


@pytest.fixture(scope="module")
def analyzer():
    from cvmodel.inference import CVAnalyzer
    a = CVAnalyzer.load(os.path.join(ROOT, "artifacts"))
    a.analyze("Data analyst with SQL and Python experience. " * 10, "data analyst")  # load spaCy and SBERT once,
    return a                                                                        # as the dashboard does


@pytest.fixture(scope="module")
def cv_text(fixtures):
    from cvmodel.document import read_upload
    return read_upload("cv_valid.pdf", read(fixtures, "cv_valid.pdf")).text


def _run(analyzer, text, role, posting=None):
    from cvmodel.llm_feedback import FeedbackWriter
    from cvmodel.pipeline import analyze_cv
    return analyze_cv(analyzer, text, role, job_posting=posting, writer=FeedbackWriter(client=None, model="none"))


def test_without_posting(analyzer, cv_text):          # scenario 12
    r = _run(analyzer, cv_text, "data analyst")
    assert 0 <= r["probability_select"] <= 1 and "job_match" not in r
    assert r["feedback"] and r["shap_up"] is not None
    assert r["seconds"] < 30


def test_with_posting(analyzer, cv_text, fixtures):   # scenario 11
    posting = read(fixtures, "job_posting.txt").decode("utf-8")
    r = _run(analyzer, cv_text, "data analyst", posting)
    assert r["job_match"]["missing_terms"]
    assert any(f["id"] == "L1" for f in r["findings"])


def test_limited_role(analyzer, cv_text):             # scenario 7
    role = next(k for k, v in analyzer.roles.items() if v["limited_data"])
    assert _run(analyzer, cv_text, role)["limited_data"] is True


def test_report_pdf(analyzer, cv_text):                # scenario 9
    from cvmodel.report import build_report
    r = _run(analyzer, cv_text, "data analyst")
    r["file_name"] = "cv_valid.pdf"
    pdf = build_report(r)
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000
