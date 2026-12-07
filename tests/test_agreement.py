import pytest

from cvmodel.agreement import cohen_kappa, final_ratings, landis_koch, parse_rating, proportion_correct, review_decision


def test_kappa_known_value():
    # 2x2 table: both 1 = 20, both 0 = 15, rater1 1 / rater2 0 = 5, rater1 0 / rater2 1 = 10
    a = [1] * 20 + [0] * 15 + [1] * 5 + [0] * 10
    b = [1] * 20 + [0] * 15 + [0] * 5 + [1] * 10
    k = cohen_kappa(a, b)
    assert k["p_o"] == pytest.approx(0.70)
    assert k["p_e"] == pytest.approx(0.5 * 0.6 + 0.5 * 0.4)
    assert k["kappa"] == pytest.approx(0.4)
    assert landis_koch(k["kappa"]) == "cukup"


def test_perfect_agreement():
    assert cohen_kappa([1, 1, 0], [1, 1, 0])["kappa"] == 1.0


def test_parse_rating():
    assert parse_rating("ya") == 1 and parse_rating("0") == 0 and parse_rating("1.0") == 1
    assert parse_rating("") is None
    with pytest.raises(ValueError):
        parse_rating("mungkin")


def test_final_ratings_and_decision():
    final = final_ratings([1, 1, 0, 1], [1, 0, 0, 1], resolved={1: 1})
    assert final == [1, 1, 0, 1] and proportion_correct(final) == 75.0
    assert proportion_correct(final_ratings([1, 0], [0, 0])) is None
    d = review_decision(95.0, 0.7, 85.0)
    assert d["keputusan"] == "Lanjut ke Inkremen 3"
    assert review_decision(95.0, 0.5, 85.0)["keputusan"] == "Ulangi Inkremen 2"
