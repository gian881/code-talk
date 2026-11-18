# Compara o seguimento de LLMs locais em 3 respostas (uso: python compare_4b_8b.py saida.json modelo...).

import json
import re
import sys
import time

import ollama

from prova_do_meu_codigo.followup import build_prompt
from prova_do_meu_codigo.question import FACTORIAL

RUNS = 3
ANSWERS = {
    "completa": (
        "Então, essa linha é o caso base, né. Se ela sumir, a função vai chamando "
        "fatorial de n menos um, aí passa do zero, vai pra menos um, menos dois, e "
        "nunca para. Cada chamada fica empilhada na pilha de chamadas e uma hora "
        "estoura, aí o Python dá aquele recursion error."
    ),
    "parcial": "A função vai chamar várias vezes infinitamente, porque não tem condição de parada, né?",
    "errada": "a função vai chamar uma vez e vai retornar um número certo",
}
THINK = re.compile(r"(?s)<think>.*?</think>")


def ask(model: str, prompt: str) -> tuple[str, float]:
    # o 8B é híbrido: think=False e /no_think pedem para ele não "pensar em voz alta"
    content = prompt + "\n/no_think" if model == "qwen3:8b" else prompt
    messages = [{"role": "user", "content": content}]
    start = time.perf_counter()
    # só os modelos híbridos do Qwen3 aceitam think=False; os outros dão erro com ele
    think = False if model == "qwen3:8b" else None
    reply = ollama.chat(
        model=model, messages=messages, options={"temperature": 0.3}, think=think
    )
    seconds = time.perf_counter() - start
    text = THINK.sub("", reply.message.content or "")
    return text.strip(), seconds


def main() -> None:
    results = []
    output, models = sys.argv[1], sys.argv[2:]
    for model in models:
        ask(model, "oi")  # carrega o modelo antes de medir
        for case, answer in ANSWERS.items():
            prompt = build_prompt(FACTORIAL, answer)
            for run in range(RUNS):
                text, seconds = ask(model, prompt)
                results.append(
                    {
                        "model": model,
                        "case": case,
                        "run": run,
                        "seconds": round(seconds, 1),
                        "follow_up": text,
                    }
                )
                print(f"{model:18} {case:9} #{run} {seconds:5.1f}s  {text}", flush=True)
        memory = [m.size for m in ollama.ps().models if m.model == model and m.size]
        print(
            f"{model}: {memory[0] / 1e9:.1f} GB no Ollama" if memory else model,
            flush=True,
        )
        # descarrega antes do próximo, para os modelos não disputarem memória
        ollama.generate(model=model, prompt="", keep_alive=0)
    with open(output, "w") as file:
        json.dump(results, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
