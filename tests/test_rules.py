from cvmodel.findings import build_findings
from cvmodel.rules import heading_of, is_quantified, run_checks, segment, starts_with_action_verb

CV = """Professional Summary:
Data analyst with SQL and Python experience.

Work Experience:
Data Analyst, PT Contoh (2021-2023)
* Built dashboards used by 40 managers
* Responsible for weekly reports
* Worked on data cleaning tasks for marketing

Education:
BSc Computer Science (2017-2021)

Technical Skills:
SQL, Python, Tableau
"""


def test_headings():
    assert heading_of("Work Experience:") == "pengalaman"
    assert heading_of("## TECHNICAL SKILLS") == "keterampilan"
    assert heading_of("Certifications and Training") == "sertifikasi"
    assert heading_of("Data Analyst, PT Contoh (2021-2023)") is None   # job title line
    assert heading_of("* Built dashboards for the sales team") is None


def test_segment_and_empty_sections():
    seg = segment(CV)
    assert {"profil", "pengalaman", "pendidikan", "keterampilan"} <= set(seg.sections)
    r = run_checks(CV)
    assert r.empty_sections == ["proyek", "sertifikasi"]


def test_quantified_ignores_years():
    assert is_quantified("Cut report time by 30%")
    assert is_quantified("Managed a budget of Rp 50 juta")
    assert not is_quantified("Worked at the company from 2019 to 2021")
    assert not is_quantified("Built dashboards (2020-2022)")


def test_action_verbs():
    assert starts_with_action_verb("Built weekly dashboards")
    assert starts_with_action_verb("Optimized SQL queries")
    assert not starts_with_action_verb("Responsible for weekly reports")
    assert not starts_with_action_verb("Worked on data cleaning")


def test_rules_and_findings():
    r = run_checks(CV, layout={"tables": 1, "two_column": True})
    assert len(r.experience_bullets) == 3
    assert len(r.unquantified) == 2
    assert len(r.no_action_verb) == 2
    assert {i["kode"] for i in r.ats_issues} == {"tabel", "dua_kolom"}
    analysis = {"missing_keywords": ["tableau", "excel"], "industry_standard": [{"term": "excel", "mean_shap": 0.1}],
                "job_match": {"similarity": 0.6, "missing_terms": ["power bi"]}}
    ids = [f.id for f in build_findings(analysis, r, "Data Analyst")]
    assert ids == ["K1", "K2", "B1", "B2", "C1", "V1", "A1", "A2", "L1"]


def test_industry_standard_terms_do_not_repeat_each_other():
    from cvmodel.explain import overlaps
    assert overlaps("ai models", ["ai"]) and overlaps("ai", ["ai models"])
    assert overlaps("model", ["models"])
    assert not overlaps("data quality", ["data pipeline"])


def test_specific_bigram_replaces_its_word_when_close():
    from cvmodel.explain import select_terms
    cand = [("a", "incident", 1.0), ("b", "incident response", 0.9), ("c", "security", 0.5), ("d", "deploying incident", 0.85)]
    assert select_terms(cand, 3) == ["b", "c"]
    cand = [("a", "ai", 1.0), ("b", "ai models", 0.5), ("c", "networks", 0.4)]
    assert select_terms(cand, 2) == ["a", "c"]
