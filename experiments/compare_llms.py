# Compara LLMs locais (Ollama) gerando a pergunta e o seguimento da demo do fatorial.

import json
import re
import sys
import time
import urllib.request

CODE = (
    "def fatorial(n):\n    if n == 0:\n        return 1\n    return n * fatorial(n - 1)"
)
ANSWER = (
    "A função ia continuar chamando a si mesma com valor a menos, para sempre, "
    "pois não tem condição de parada."
)
EXPECTED = (
    "A função se chama para sempre, porque não tem caso base: n fica negativo e "
    "nunca para. Cada chamada ocupa a pilha de chamadas até estourar, e o Python "
    "lança RecursionError."
)
# versão 2 dos prompts (17/11): objetivo explícito, exemplos e formato fixo
QUESTION_PROMPT = (
    "Você é monitor de Introdução à Programação em Python. O objetivo é verificar se o "
    "aluno ENTENDE o código que ele mesmo entregou, e não se decorou definições.\n\n"
    f"Trecho que o aluno entregou há 3 semanas:\n\n{CODE}\n\n"
    "Linha em foco: `if n == 0: return 1` (conceito: caso base da recursão).\n\n"
    "Faça UMA pergunta curta, em português, que só quem entende o papel dessa linha "
    "no código consegue responder. Prefira perguntas sobre mudar o código, como "
    '"o que acontece se essa linha for removida?" ou "o que acontece se trocar 0 por 1?". '
    'Evite perguntas que se respondem com uma definição matemática (como "quanto é 0!?"). '
    "O aluno vai responder falando, em até 30 segundos.\n\n"
    "Responda exatamente neste formato:\n"
    "Pergunta: <a pergunta>\n"
    "Resposta esperada: <a resposta, em 1 ou 2 frases>"
)
FOLLOW_UP_PROMPT = (
    "Você é monitor de Introdução à Programação em Python.\n\n"
    f"Trecho do aluno:\n{CODE}\n\n"
    "Pergunta feita: O que acontece se a linha `if n == 0: return 1` for removida?\n"
    f"Resposta esperada: {EXPECTED}\n"
    f'Resposta falada do aluno: "{ANSWER}"\n\n'
    "Compare a resposta do aluno com a resposta esperada. Identifique UMA ideia da "
    "resposta esperada que o aluno não mencionou ou deixou vaga. Faça UMA pergunta "
    "curta, em português, que leve o aluno a explicar essa ideia, sem entregar a "
    "resposta. Não faça perguntas sobre situações que não aconteceriam nesse código.\n\n"
    "Responda só com a pergunta."
)
THINK = re.compile(r"(?s)<think>.*?</think>")


def ask(model: str, prompt: str) -> tuple[str, float]:
    """Chama o Ollama local; desliga o modo 'pensando' de quem tem."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.3},
    }
    data = json.dumps(body).encode()
    request = urllib.request.Request(
        "http://localhost:11434/api/chat", data, {"Content-Type": "application/json"}
    )
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=900) as response:
        reply = json.load(response)
    elapsed = time.perf_counter() - start
    text = THINK.sub("", reply["message"]["content"])
    return text.strip(), elapsed


def main() -> None:
    results = {}
    for model in sys.argv[2:]:
        question, t_question = ask(model, QUESTION_PROMPT)
        follow_up, t_follow = ask(model, FOLLOW_UP_PROMPT)
        results[model] = {
            "question": question,
            "follow_up": follow_up,
            "seconds_question": round(t_question, 1),
            "seconds_follow_up": round(t_follow, 1),
        }
        print(
            f"===== {model}  (pergunta {t_question:.1f}s · seguimento {t_follow:.1f}s)"
        )
        print(f"--- PERGUNTA:\n{question}\n--- SEGUIMENTO:\n{follow_up}\n", flush=True)
    with open(sys.argv[1], "w") as file:
        json.dump(results, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
