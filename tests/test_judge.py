# Testa a leitura da saída da Laya sem carregar o modelo.

import pytest

from prova_do_meu_codigo.judge import CONFIDENCE_THRESHOLD, parse_verdict


def test_parses_laya_output() -> None:
    raw: dict[str, object] = {
        "choice": "parcial",
        "probabilities": {"certo": 0.05, "parcial": 0.74, "errado": 0.21},
        "confidence": 0.36,
    }
    verdict = parse_verdict(raw)
    assert verdict.label == "parcial"
    assert verdict.probabilities["parcial"] == pytest.approx(0.74)
    assert verdict.needs_teacher_review == (0.36 < CONFIDENCE_THRESHOLD)


def test_high_confidence_skips_teacher() -> None:
    raw: dict[str, object] = {
        "choice": "certo",
        "probabilities": {"certo": 0.9},
        "confidence": 0.95,
    }
    verdict = parse_verdict(raw)
    assert not verdict.needs_teacher_review


def test_rejects_unknown_label() -> None:
    raw: dict[str, object] = {
        "choice": "talvez",
        "probabilities": {},
        "confidence": 0.5,
    }
    with pytest.raises(ValueError):
        parse_verdict(raw)
