"""Correctness rating of the feedback by two team members and the internal review of Increment 2.

    kappa = (p_o - p_e) / (1 - p_e)                                  (Persamaan 2.26)

p_o is the share of items both raters judged the same, p_e the agreement expected by chance
(sum over categories of the product of both raters' category shares).

Increment 2 continues to Increment 3 only if all three criteria hold (subbab 3.3.10):
    faithfulness rate >= 90%, kappa >= 0.61 (substantial, Landis & Koch 1977), correct items >= 80%.
"""
from __future__ import annotations

from collections import Counter

REVIEW_CRITERIA = {"faithfulness_min": 90.0, "kappa_min": 0.61, "correct_min": 80.0}

_TRUE = {"1", "ya", "y", "yes", "benar", "true", "b"}
_FALSE = {"0", "tidak", "t", "no", "n", "salah", "false", "tidak benar", "s"}


def parse_rating(v) -> int | None:
    """1 = benar, 0 = tidak benar, None = not rated yet."""
    if v is None:
        return None
    s = str(v).strip().lower()
    if s in ("", "nan", "none"):
        return None
    if s.endswith(".0"):
        s = s[:-2]
    if s in _TRUE:
        return 1
    if s in _FALSE:
        return 0
    raise ValueError(f"Nilai penilaian tidak dikenali: {v!r} (pakai 1/0 atau ya/tidak)")


def cohen_kappa(a: list, b: list) -> dict:
    if len(a) != len(b) or not a:
        raise ValueError("Kedua penilai harus menilai butir yang sama dan tidak kosong")
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    p_e = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    kappa = 1.0 if p_e == 1 else (p_o - p_e) / (1 - p_e)
    return {"kappa": kappa, "p_o": p_o, "p_e": p_e, "n": n}


def landis_koch(kappa: float) -> str:
    for lo, label in [(0.81, "hampir sempurna"), (0.61, "substansial"), (0.41, "sedang"),
                      (0.21, "cukup"), (0.0, "sedikit")]:
        if kappa >= lo:
            return label
    return "buruk"


def final_ratings(a: list[int], b: list[int], resolved: dict[int, int] | None = None) -> list[int | None]:
    """Agreed items keep the agreed value; disagreements take the value decided together (None if not yet)."""
    resolved = resolved or {}
    return [x if x == y else resolved.get(i) for i, (x, y) in enumerate(zip(a, b))]


def proportion_correct(final: list[int | None]) -> float | None:
    if any(v is None for v in final) or not final:
        return None
    return 100.0 * sum(final) / len(final)


def review_decision(faithfulness: float, kappa: float, correct: float | None,
                    criteria: dict = REVIEW_CRITERIA) -> dict:
    checks = {
        "faithfulness": {"nilai": faithfulness, "batas": criteria["faithfulness_min"],
                         "lolos": faithfulness >= criteria["faithfulness_min"]},
        "kappa": {"nilai": kappa, "batas": criteria["kappa_min"], "lolos": kappa >= criteria["kappa_min"]},
        "benar": {"nilai": correct, "batas": criteria["correct_min"],
                  "lolos": correct is not None and correct >= criteria["correct_min"]},
    }
    ok = all(c["lolos"] for c in checks.values())
    return {"kriteria": checks, "keputusan": "Lanjut ke Inkremen 3" if ok else "Ulangi Inkremen 2"}
