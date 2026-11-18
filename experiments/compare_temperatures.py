# Mede como a temperatura muda o seguimento do Qwen3-4B instruct (N rodadas por valor).

import json
import sys
import time

import ollama

from prova_do_meu_codigo.followup import DEFAULT_MODEL, build_prompt
from prova_do_meu_codigo.question import FACTORIAL

ANSWER = "A função vai chamar várias vezes infinitamente, porque não tem condição de parada, né?"
# o que faltou na resposta parcial: a pilha de chamadas e o RecursionError
TARGET_WORDS = ("pilha", "recursion", "limite", "estour", "memória")
# uso: python compare_temperatures.py [rodadas] [arquivo de saída]
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
OUTPUT = sys.argv[2] if len(sys.argv) > 2 else "compare_temperatures.json"


def on_target(question: str) -> bool:
    lowered = question.lower()
    return any(word in lowered for word in TARGET_WORDS)


def main() -> None:
    prompt = build_prompt(FACTORIAL, ANSWER)
    messages = [{"role": "user", "content": prompt}]
    results = []
    for step in range(11):
        temperature = step / 10
        for run in range(RUNS):
            start = time.perf_counter()
            reply = ollama.chat(
                model=DEFAULT_MODEL,
                messages=messages,
                options={"temperature": temperature},
            )
            seconds = time.perf_counter() - start
            text = (reply.message.content or "").strip()
            results.append(
                {
                    "temperature": temperature,
                    "run": run,
                    "seconds": round(seconds, 1),
                    "on_target": on_target(text),
                    "follow_up": text,
                }
            )
            print(
                f"{temperature:.1f} #{run}  {'✔' if on_target(text) else '✘'}  {text}",
                flush=True,
            )
    with open(OUTPUT, "w") as file:
        json.dump(results, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
