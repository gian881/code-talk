# Gera respostas sintéticas de "alunos" para o piloto, com um modelo fraco (Qwen2.5 3B).
"""Ideia do professor (27/11): modelos fracos escrevendo como alunos que não vão bem.
Cada resposta nasce com um rótulo PRETENDIDO; o rótulo final é o do aluno/professor,
que revisam tudo. Dado sintético não conta como participante.
uso: uv run python experiments/generate_pilot_answers.py [saída.json]
"""

import json
import sys
from pathlib import Path

import ollama

MODEL = "qwen2.5:3b"
PER_LABEL = {"certo": 4, "parcial": 4, "errado": 4}
INTENT = {
    "certo": "explica a mesma ideia da resposta esperada, com suas palavras",
    "parcial": "acerta só uma parte da ideia e deixa de fora algo importante",
    "errado": "erra a ideia ou diz algo que não tem a ver com o código",
}
QUESTIONS = Path("experiments/pilot_questions.json")
OUTPUT = Path(sys.argv[1] if len(sys.argv) > 1 else "experiments/pilot_answers.json")


def build_prompt(item: dict[str, str], label: str) -> str:
    return "\n\n".join(
        [
            (
                "Você é um aluno de Introdução à Programação respondendo por voz, "
                "de forma natural e informal, em 1 a 3 frases."
            ),
            f"Trecho do seu código:\n{item['snippet']}",
            f"Pergunta do professor: {item['question']}",
            f"Resposta esperada (o aluno não sabe): {item['expected_answer']}",
            f"Escreva a fala de um aluno cuja resposta {INTENT[label]}.",
            "Responda só com a fala, sem aspas nem explicações.",
        ]
    )


def main() -> None:
    questions = json.loads(QUESTIONS.read_text())
    answers = []
    for item, prefix in zip(questions, ("cond", "vet"), strict=True):
        number = 0
        for label, count in PER_LABEL.items():
            for _ in range(count):
                number += 1
                reply = ollama.chat(
                    model=MODEL,
                    messages=[{"role": "user", "content": build_prompt(item, label)}],
                    options={"temperature": 0.9},
                )
                answers.append(
                    {
                        "id": f"{prefix}-{number:02d}",
                        "concept": item["concept"],
                        "intended_label": label,
                        "label": None,
                        "answer": (reply.message.content or "").strip(),
                    }
                )
    data = {"note": "sintético, rótulos a revisar", "answers": answers}
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
