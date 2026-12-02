# Gera, com o Qwen3-8B local, candidatas de pergunta para o piloto do juiz (passo 5 do flx).
"""Para cada conceito, o LLM escreve um trecho curto de aluno de IP1, uma pergunta
"o que acontece se..." sobre ele e a resposta esperada, no mesmo formato da
pergunta do fatorial (question.py). O aluno escolhe e revisa uma por conceito;
as correções dele ficam registradas à parte.
uso: uv run python experiments/generate_pilot_questions.py [candidatas] [saída.json]
"""

import json
import sys
from pathlib import Path

import ollama

from prova_do_meu_codigo.followup import DEFAULT_MODEL
from prova_do_meu_codigo.question import FACTORIAL

CONCEPTS = ("Estrutura Condicional", "Vetores (em Python: lista)")
COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 3
OUTPUT = Path(
    sys.argv[2] if len(sys.argv) > 2 else "experiments/pilot_questions_candidates.json"
)


def build_prompt(concept: str) -> str:
    """Mostra o fatorial como exemplo do formato e pede um item para o conceito."""
    example = {
        "snippet": FACTORIAL.snippet,
        "question": FACTORIAL.text,
        "expected_answer": FACTORIAL.expected_answer,
    }
    return "\n\n".join(
        [
            "Você é professor de Introdução à Programação em Python (1º período).",
            f"Conceito: {concept}.",
            (
                "Escreva um trecho curto (3 a 8 linhas) que um aluno entregaria numa "
                "lista de exercícios sobre esse conceito, uma pergunta do tipo "
                "'o que acontece se...' ou 'por que...' sobre uma linha específica do "
                "trecho, e a resposta esperada (2 ou 3 frases, explicando a ideia)."
            ),
            "Formato do exemplo, de outro conceito:\n"
            + json.dumps(example, ensure_ascii=False, indent=2),
            (
                "Responda só com um JSON com as chaves snippet, question e "
                "expected_answer."
            ),
        ]
    )


def generate(concept: str) -> dict[str, object]:
    reply = ollama.chat(
        model=DEFAULT_MODEL,
        messages=[{"role": "user", "content": build_prompt(concept)}],
        options={"temperature": 0.7},  # mais variação entre as candidatas
        format="json",
        think=False,
        keep_alive="10m",
    )
    return json.loads(reply.message.content or "{}")


def main() -> None:
    results = []
    for concept in CONCEPTS:
        for index in range(COUNT):
            item = {"concept": concept, "candidate": index + 1} | generate(concept)
            results.append(item)
            print(f"\n### {concept} · opção {index + 1}")
            print(item.get("snippet"))
            print(f"P: {item.get('question')}\nR: {item.get('expected_answer')}")
    OUTPUT.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
