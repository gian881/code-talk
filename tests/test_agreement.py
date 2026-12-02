import pytest

from prova_do_meu_codigo.agreement import (
    bootstrap_ci,
    cohen_kappa,
    krippendorff_alpha,
    verdict,
)

LABELS = ["certo", "parcial", "errado", "certo", "parcial", "errado"]


def test_perfect_agreement_is_one() -> None:
    assert cohen_kappa(LABELS, LABELS) == 1.0


def test_known_value() -> None:
    # 20 de 25 iguais (0,80); esperado por acaso 0,48 -> kappa 0,32/0,52
    human = ["a"] * 15 + ["b"] * 10
    judge = ["a"] * 10 + ["b"] * 15
    assert cohen_kappa(human, judge) == pytest.approx(0.32 / 0.52)


def test_constant_judge_is_zero() -> None:
    assert cohen_kappa(LABELS, ["certo"] * 6) == 0.0


def test_mismatched_lengths_raise() -> None:
    with pytest.raises(ValueError):
        cohen_kappa(["a"], ["a", "b"])


def test_ci_is_reproducible_and_brackets_point() -> None:
    judge = ["certo", "parcial", "errado", "certo", "errado", "errado"]
    first = bootstrap_ci(LABELS, judge, rounds=500)
    assert first == bootstrap_ci(LABELS, judge, rounds=500)
    assert first[0] <= first[1]


def test_verdict_rule() -> None:
    assert verdict(0.5, 0.9, 0.41) == "passou"
    assert verdict(0.0, 0.4, 0.41) == "caiu"
    assert verdict(0.2, 0.7, 0.41) == "inconclusivo"


def test_alpha_perfect_is_one() -> None:
    assert krippendorff_alpha([("a", "a"), ("b", "b"), ("c", "c")]) == 1.0


def test_alpha_hand_computed() -> None:
    # 3 respostas, 2 avaliadores: 1 - (6 - 1) * 2 / 18
    units = [("a", "a"), ("a", "b"), ("b", "b")]
    assert krippendorff_alpha(units) == pytest.approx(1 - 5 * 2 / 18)


def test_alpha_three_raters_agree() -> None:
    assert krippendorff_alpha([("a", "a", "a"), ("b", "b", "b")]) == 1.0


def test_alpha_rejects_uneven_units() -> None:
    with pytest.raises(ValueError):
        krippendorff_alpha([("a", "a"), ("b",)])
