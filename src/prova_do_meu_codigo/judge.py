# Juiz "sistema 1": a Laya classifica a resposta em certo, parcial ou errado.
"""A Laya não gera texto: lê pergunta, resposta esperada e resposta do aluno numa
única passada e devolve a probabilidade de cada rótulo. Sem fine-tuning ela erra
muito, então abaixo de CONFIDENCE_THRESHOLD a resposta vai para o professor.
"""

from dataclasses import dataclass

import laya

from .question import Question

# os rótulos ficam em português: são o que o aluno e o professor leem
LABELS = ("certo", "parcial", "errado")
CONFIDENCE_THRESHOLD = 0.6

# o que a Laya decide; ela compara a resposta com a descrição de cada rótulo
JUDGE_QUESTION = {
    "evaluation": {
        "type": "choice",
        "instructions": "Avalie a resposta do aluno comparando com a resposta esperada.",
        "criteria": {
            "certo": "a resposta do aluno explica a mesma ideia da resposta esperada",
            "parcial": "a resposta do aluno acerta parte da ideia, mas falta algo importante",
            "errado": "a resposta do aluno está errada ou não responde à pergunta",
        },
    }
}


@dataclass(frozen=True)
class Verdict:
    label: str
    probabilities: dict[str, float]
    confidence: float

    @property
    def needs_teacher_review(self) -> bool:
        return self.confidence < CONFIDENCE_THRESHOLD


class Judge:
    """Carrega a Laya multilíngue uma vez e julga quantas respostas precisar."""

    def __init__(self) -> None:
        self._laya = laya.load(
            "convaiinnovations/laya", subfolder="multilingual", device="cpu"
        )

    def judge(self, question: Question, student_answer: str) -> Verdict:
        state = {
            "question": question.text,
            "expected_answer": question.expected_answer,
            "student_answer": student_answer,
        }
        output = self._laya.system_one(state, JUDGE_QUESTION)
        answers = output["answers"]
        return parse_verdict(answers["evaluation"])


def parse_verdict(raw: dict[str, object]) -> Verdict:
    """Converte o dicionário da Laya num Verdict, conferindo cada campo."""
    label = raw["choice"]
    probabilities = raw["probabilities"]
    confidence = raw["confidence"]
    if not isinstance(label, str) or label not in LABELS:
        raise ValueError(f"rótulo inesperado: {label!r}")
    if not isinstance(probabilities, dict) or not isinstance(confidence, float):
        raise TypeError("probabilidades ou confiança em formato inesperado")
    clean = {str(k): float(v) for k, v in probabilities.items()}
    return Verdict(label=label, probabilities=clean, confidence=confidence)
