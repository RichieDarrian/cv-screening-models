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

import json
from dataclasses import asdict, dataclass

from .rules import SECTION_LABELS, RuleResult

ATS_MESSAGES = {
    "judul_tidak_dikenali": "Judul bagian CV tidak dikenali. Pakai judul standar seperti Summary, Experience, "
                            "Education, dan Skills agar ATS dapat memisahkan isi CV.",
    "tabel": "CV memuat tabel. Sebagian ATS membaca isi tabel tidak berurutan, jadi tulis isinya sebagai teks biasa.",
    "gambar": "CV memuat gambar atau ikon. Teks di dalam gambar tidak terbaca oleh ATS.",
    "dua_kolom": "CV memakai tata letak dua kolom. ATS dapat menggabungkan baris dari kedua kolom, "
                 "jadi tata letak satu kolom lebih aman.",
    "kotak_teks": "CV memuat kotak teks. Isi kotak teks sering terlewat saat CV dibaca ATS.",
    "teks_sebagian": "Sebagian teks CV tidak dapat dibaca mesin. Simpan ulang CV dari aplikasi pengolah kata, "
                     "bukan hasil pindaian.",
}

MAX_KEYWORDS = 5
MAX_EXAMPLES = 3


@dataclass
class Finding:
    id: str
    jenis: str
    bukti: dict
    sumber: str          # "shap", "aturan" or "lowongan"
    pesan: str           # short fallback sentence shown when no LLM sentence is available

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
    pos = role_display or "posisi ini"

    # K: industry-standard words missing from the CV, in order of their mean SHAP value
    std = {s["term"]: s for s in analysis.get("industry_standard", [])}
    for i, term in enumerate(analysis.get("missing_keywords", [])[:MAX_KEYWORDS], 1):
        out.append(Finding(
            f"K{i}", "kata_kunci_kurang",
            {"kata": term, "posisi": pos, "rata_rata_shap": round(float(std.get(term, {}).get("mean_shap", 0)), 4)},
            "shap",
            f"Kata kunci \"{term}\" sering muncul pada CV {pos} yang lolos, tetapi belum ada pada CV kamu. "
            f"Tambahkan bila memang sesuai dengan pengalamanmu."))

    # B: missing or empty sections
    for i, sec in enumerate(rules.empty_sections, 1):
        found = rules.segmented.found(sec)
        out.append(Finding(
            f"B{i}", "bagian_kosong",
            {"bagian": SECTION_LABELS[sec], "status": "kosong" if found else "tidak ditemukan"},
            "aturan",
            f"Bagian {SECTION_LABELS[sec]} {'kosong' if found else 'tidak ditemukan'} pada CV."))

    # C: bullets without a measurable result
    if rules.unquantified:
        n, tot = len(rules.unquantified), len(rules.bullets)
        out.append(Finding(
            "C1", "capaian_tidak_terukur",
            {"jumlah": n, "dari": tot, "contoh": [_short(b) for b in rules.unquantified[:MAX_EXAMPLES]]},
            "aturan",
            f"{n} dari {tot} poin pengalaman atau proyek belum memuat angka, persentase, atau nilai uang. "
            f"Tambahkan hasil yang terukur, misalnya jumlah pengguna atau persentase peningkatan."))

    # V: experience bullets that do not start with an action verb
    if rules.no_action_verb:
        n, tot = len(rules.no_action_verb), len(rules.experience_bullets)
        out.append(Finding(
            "V1", "tanpa_kata_kerja_aksi",
            {"jumlah": n, "dari": tot, "contoh": [_short(b) for b in rules.no_action_verb[:MAX_EXAMPLES]]},
            "aturan",
            f"{n} dari {tot} poin pengalaman tidak diawali kata kerja aksi. Awali dengan kata seperti "
            f"\"Developed\", \"Led\", atau \"Improved\"."))

    # A: ATS readability
    for i, issue in enumerate(rules.ats_issues, 1):
        out.append(Finding(f"A{i}", "keterbacaan_ats", {"masalah": issue["kode"], "keterangan": issue["bukti"]},
                           "aturan", ATS_MESSAGES[issue["kode"]]))

    # L: job posting terms missing from the CV (only when a posting was pasted, F8)
    jm = analysis.get("job_match")
    if jm and jm.get("missing_terms"):
        terms = jm["missing_terms"]
        out.append(Finding(
            "L1", "istilah_lowongan_kurang", {"istilah": terms, "kemiripan_lowongan": round(jm["similarity"], 3)},
            "lowongan",
            "Istilah penting dari lowongan yang belum ada pada CV: " + ", ".join(terms) + "."))
    return out


def findings_json(findings: list[Finding]) -> str:
    return json.dumps([f.for_llm() for f in findings], ensure_ascii=False, indent=1)
