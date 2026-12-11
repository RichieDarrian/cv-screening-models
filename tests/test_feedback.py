"""LLM feedback: traceability filter (Persamaan 2.23) and fallback when the LLM fails (scenario 8)."""
import json

from cvmodel.findings import Finding
from cvmodel.llm_feedback import FeedbackWriter, faithfulness_rate, traceability_filter

F = [Finding("K1", "kata_kunci_kurang", {"kata": "sql"}, "shap", "Tambahkan sql."),
     Finding("C1", "capaian_tidak_terukur", {"jumlah": 2, "dari": 3, "contoh": []}, "aturan", "Tambahkan angka.")]


class FakeClient:
    """Mimics client.chat.completions.create of the OpenAI SDK."""
    def __init__(self, content=None, error=None):
        self.content, self.error = content, error
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        assert kwargs["temperature"] == 0
        if self.error:
            raise self.error
        msg = type("M", (), {"content": self.content})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


def test_faithfulness_rate():
    assert faithfulness_rate(9, 10) == 90.0
    assert faithfulness_rate(0, 0) == 100.0


def test_traceability_filter():
    items = [{"id_temuan": ["K1"], "teks": "a"}, {"id_temuan": ["K1", "X9"], "teks": "b"},
             {"id_temuan": [], "teks": "c"}, {"id_temuan": "C1", "teks": "d"}]
    kept, dropped = traceability_filter(items, {"K1", "C1"})
    assert [k["teks"] for k in kept] == ["a", "d"]
    assert len(dropped) == 2


def test_llm_items_are_checked():
    content = json.dumps({"butir": [{"id_temuan": ["K1"], "teks": "Tambahkan SQL."},
                                    {"id_temuan": ["Z1"], "teks": "Karangan."}]})
    r = FeedbackWriter(client=FakeClient(content)).write(F, "cv", "job")
    assert r.used_llm and r.n_total == 2 and r.n_traceable == 1 and r.faithfulness == 50.0
    assert [i["teks"] for i in r.items] == ["Tambahkan SQL."]


def test_fallback_when_llm_fails():                 # scenario 8
    r = FeedbackWriter(client=FakeClient(error=TimeoutError("timeout"))).write(F, "cv", "job")
    assert not r.used_llm and r.error.startswith("TimeoutError")
    assert [i["id_temuan"] for i in r.items] == [["K1"], ["C1"]]


def test_fallback_on_invalid_json():
    r = FeedbackWriter(client=FakeClient("bukan json")).write(F, "cv", "job")
    assert not r.used_llm and len(r.items) == 2


def test_bold_markers_and_english_ats_labels():
    from cvmodel.findings import bold_html, evidence_items, plain_text
    assert bold_html("Use **plain text** & <b>") == "Use <b>plain text</b> &amp; &lt;b&gt;"
    assert bold_html("a stray ** marker") == "a stray  marker"
    assert plain_text("**Add** numbers") == "Add numbers"
    f = {"bukti": {"issue": "tabel", "detail": "2 table(s) in the document"}}
    assert dict(evidence_items(f))["Issue"] == "Table"
