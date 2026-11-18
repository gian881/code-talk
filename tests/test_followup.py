# Testa o prompt do seguimento e a conta de pontos, sem carregar modelos.

from prova_do_meu_codigo import Verdict, points
from prova_do_meu_codigo.followup import build_prompt
from prova_do_meu_codigo.question import FACTORIAL


def test_prompt_has_snippet_expected_and_student_answer() -> None:
    prompt = build_prompt(FACTORIAL, "ela ia chamar para sempre")
    assert FACTORIAL.snippet in prompt
    assert FACTORIAL.expected_answer in prompt
    assert '"ela ia chamar para sempre"' in prompt
    assert prompt.endswith("Responda só com a pergunta.")


def _verdict(label: str) -> Verdict:
    return Verdict(label=label, probabilities={label: 1.0}, confidence=0.9)


def test_points_are_the_average_of_both_answers() -> None:
    both = [_verdict("certo"), _verdict("parcial")]
    assert points(both) == 0.75
    assert points([_verdict("errado")]) == 0.0
