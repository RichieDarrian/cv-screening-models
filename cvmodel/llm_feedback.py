"""LLM feedback writer with a traceability check (subbab 3.3.7, langkah 4-5; Persamaan 2.22).

The findings, the anonymised CV text and the job description are sent to an LLM (GPT-4o-mini by default)
with temperature 0. The prompt requires every feedback item to cite the IDs of the findings it is based on.
Items without an ID, or citing an ID that does not exist, are dropped before they are shown.

The faithfulness rate is computed on the items the LLM returned, before dropping:

    FR = n_lacak / n_total * 100%                                   (Persamaan 2.22)

Configuration (environment variables or Streamlit secrets):
    OPENAI_API_KEY    API key; without it the writer falls back to the findings' own sentences
    OPENAI_BASE_URL   optional, any OpenAI-compatible endpoint
    CV_LLM_MODEL      model name, default "gpt-4o-mini"

If the LLM cannot be reached or returns something unusable, the writer returns the fallback sentences of the
findings (black-box scenario 8): probability, similarity and findings are still shown, only without LLM text.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

from .findings import Finding, findings_json

DEFAULT_MODEL = "gpt-4o-mini"
MAX_CV_CHARS = 6000
TIMEOUT_S = 25

SYSTEM_PROMPT = """Kamu adalah asisten yang menulis umpan balik CV untuk pelamar kerja di Indonesia.
Kamu HANYA boleh memakai temuan yang diberikan. Jangan menambah saran yang tidak didukung temuan, jangan
menilai peluang lolos, dan jangan menyebut nama, kontak, atau data pribadi.

Aturan:
1. Tulis dalam bahasa Indonesia yang singkat dan jelas. Istilah dan kata kunci dari CV tetap ditulis seperti aslinya.
2. Setiap butir WAJIB mencantumkan ID temuan yang menjadi dasarnya pada field "id_temuan", misalnya ["K1"].
   Satu butir boleh menggabungkan beberapa temuan sejenis, misalnya ["K1", "K2", "K3"].
3. Jadikan setiap butir saran yang dapat ditindaklanjuti. Bila memungkinkan, beri contoh kalimat perbaikan
   yang memakai isi CV, tanpa mengarang angka atau pengalaman baru (pakai penanda seperti [angka]).
4. Maksimal 8 butir, urutkan dari yang paling berpengaruh.

Jawab hanya dengan JSON: {"butir": [{"id_temuan": ["..."], "teks": "..."}]}"""


def build_messages(findings: list[Finding], resume_anon: str, job_description: str) -> list[dict]:
    user = (f"Deskripsi pekerjaan:\n{job_description.strip()}\n\n"
            f"Teks CV (sudah dianonimkan):\n{resume_anon.strip()[:MAX_CV_CHARS]}\n\n"
            f"Temuan terstruktur (JSON):\n{findings_json(findings)}")
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def faithfulness_rate(n_traceable: int, n_total: int) -> float:
    """Persamaan 2.22. Returns a percentage; 100 when there are no items."""
    return 100.0 * n_traceable / n_total if n_total else 100.0


def _ids(item) -> list[str]:
    raw = item.get("id_temuan", []) if isinstance(item, dict) else []
    if isinstance(raw, str):
        raw = re.findall(r"[A-Z]\d+", raw)
    return [str(x).strip() for x in raw if str(x).strip()]


def traceability_filter(items: list, valid_ids: set[str]) -> tuple[list[dict], list[dict]]:
    """Split LLM items into (kept, dropped). An item is traceable if it cites >= 1 ID and every ID exists."""
    kept, dropped = [], []
    for it in items:
        ids = _ids(it)
        text = (it.get("teks") or "").strip() if isinstance(it, dict) else ""
        entry = {"id_temuan": ids, "teks": text}
        (kept if ids and text and all(i in valid_ids for i in ids) else dropped).append(entry)
    return kept, dropped


@dataclass
class FeedbackResult:
    items: list[dict]                     # shown items: {"id_temuan", "teks", "sumber"}
    used_llm: bool
    n_total: int = 0                      # items returned by the LLM before the check
    n_traceable: int = 0
    dropped: list[dict] = field(default_factory=list)
    error: str | None = None
    model: str | None = None

    @property
    def faithfulness(self) -> float | None:
        return faithfulness_rate(self.n_traceable, self.n_total) if self.used_llm else None


def template_feedback(findings: list[Finding]) -> list[dict]:
    """Fallback: one item per finding, using the finding's own sentence (always traceable)."""
    return [{"id_temuan": [f.id], "teks": f.pesan, "sumber": "temuan"} for f in findings]


def _setting(name: str, default: str | None = None) -> str | None:
    val = os.environ.get(name)
    if val:
        return val
    try:  # Streamlit secrets, when running inside the dashboard
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


class FeedbackWriter:
    """Writes feedback with an LLM. `client` can be any object with the OpenAI chat-completions interface."""

    def __init__(self, client=None, model: str | None = None, timeout: float = TIMEOUT_S):
        self.model = model or _setting("CV_LLM_MODEL", DEFAULT_MODEL)
        self.timeout = timeout
        self._client = client

    @property
    def client(self):
        if self._client is None:
            key = _setting("OPENAI_API_KEY")
            if not key:
                return None
            from openai import OpenAI
            base = _setting("OPENAI_BASE_URL")
            self._client = OpenAI(api_key=key, base_url=base or None, timeout=self.timeout, max_retries=1)
        return self._client

    @property
    def available(self) -> bool:
        return self.client is not None

    def call(self, messages: list[dict]) -> list:
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages, temperature=0,
            response_format={"type": "json_object"})
        content = resp.choices[0].message.content or ""
        data = json.loads(content)
        items = data.get("butir") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("LLM response has no 'butir' list")
        return items

    def write(self, findings: list[Finding], resume_anon: str, job_description: str) -> FeedbackResult:
        if not findings:
            return FeedbackResult(items=[], used_llm=False)
        if not self.available:
            return FeedbackResult(items=template_feedback(findings), used_llm=False,
                                  error="OPENAI_API_KEY belum diatur")
        try:
            raw = self.call(build_messages(findings, resume_anon, job_description))
        except Exception as e:  # timeout, network, quota, invalid JSON ...
            return FeedbackResult(items=template_feedback(findings), used_llm=False,
                                  error=f"{type(e).__name__}: {e}"[:300], model=self.model)
        kept, dropped = traceability_filter(raw, {f.id for f in findings})
        if not kept:  # nothing traceable: show the findings themselves
            return FeedbackResult(items=template_feedback(findings), used_llm=True, n_total=len(raw),
                                  n_traceable=0, dropped=dropped, error="tidak ada butir yang dapat ditelusuri",
                                  model=self.model)
        for k in kept:
            k["sumber"] = "llm"
        return FeedbackResult(items=kept, used_llm=True, n_total=len(raw), n_traceable=len(kept),
                              dropped=dropped, model=self.model)
