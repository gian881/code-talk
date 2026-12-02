# Roda os juízes (Laya e Qwen) nas respostas do piloto e mede o kappa contra o rótulo humano.
"""Lê experiments/pilot_questions.json e as respostas rotuladas, pede um rótulo a cada
juiz e imprime a tabela (kappa de Cohen, IC 95%, veredito pelo limiar do exp.md).
uso: uv run python experiments/run_pilot_judges.py [respostas.json] [--intended]
--intended usa o rótulo pretendido no lugar do rótulo humano: só para testar o script,
o resultado NÃO vale como medida.
"""

import json
import sys
from pathlib import Path

import ollama

from prova_do_meu_codigo.agreement import bootstrap_ci, cohen_kappa, verdict
from prova_do_meu_codigo.followup import DEFAULT_MODEL
from prova_do_meu_codigo.judge import JUDGE_QUESTION, LABELS, Judge
from prova_do_meu_codigo.question import Question

THRESHOLD = 0.41  # fixado no exp.md antes do piloto
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
ANSWERS = Path(ARGS[0] if ARGS else "experiments/pilot_answers_claude.json")
QUESTIONS = Path("experiments/pilot_questions.json")
RESULTS = Path("experiments/pilot_results.json")
USE_INTENDED = "--intended" in sys.argv


def load_questions() -> dict[str, Question]:
    """Uma Question por prefixo de id (cond, vet), na ordem do arquivo."""
    items = json.loads(QUESTIONS.read_text())
    return {
        prefix: Question(
            concept=item["concept"],
            snippet=item["snippet"],
            text=item["question"],
            expected_answer=item["expected_answer"],
        )
        for prefix, item in zip(("cond", "vet"), items, strict=True)
    }


def qwen_label(question: Question, answer: str) -> str:
    """Qwen como juiz: mesmos critérios da Laya, resposta em JSON, temperatura 0."""
    criteria = JUDGE_QUESTION["evaluation"]["criteria"]
    assert isinstance(criteria, dict)
    rules = "\n".join(f"- {name}: {text}" for name, text in criteria.items())
    prompt = (
        f"Pergunta: {question.text}\n"
        f"Resposta esperada: {question.expected_answer}\n"
        f"Resposta do aluno: {answer}\n\n"
        f"Classifique a resposta do aluno:\n{rules}\n\n"
        'Responda só com um JSON: {"label": "certo" | "parcial" | "errado"}.'
    )
    reply = ollama.chat(
        model=DEFAULT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
        format="json",
        think=False,
    )
    label = json.loads(reply.message.content or "{}").get("label")
    return label if label in LABELS else "errado"  # saída inválida conta como erro


def main() -> None:
    questions = load_questions()
    rows = json.loads(ANSWERS.read_text())["answers"]
    key = "intended_label" if USE_INTENDED else "label"
    rows = [r for r in rows if r.get(key)]
    if not rows:
        sys.exit("nenhuma resposta com rótulo: preencha o campo 'label'")
    laya = Judge()
    human, predictions = [], {"Laya": [], "Qwen3-8B": []}
    for row in rows:
        question = questions[row["id"].split("-")[0]]
        human.append(row[key])
        predictions["Laya"].append(laya.judge(question, row["answer"]).label)
        predictions["Qwen3-8B"].append(qwen_label(question, row["answer"]))
    print(
        f"n = {len(rows)} respostas ({'rótulo PRETENDIDO, só teste' if USE_INTENDED else 'rótulo humano'})\n"
    )
    print("| juiz | acerto | kappa | IC 95% | veredito (limiar 0,41) |")
    print("| :-- | --: | --: | :-- | :-- |")
    summary = {}
    for name, labels in predictions.items():
        hits = sum(h == p for h, p in zip(human, labels, strict=True))
        kappa = cohen_kappa(human, labels)
        low, high = bootstrap_ci(human, labels)
        result = verdict(low, high, THRESHOLD)
        print(
            f"| {name} | {hits}/{len(rows)} | {kappa:.2f} | {low:.2f} a {high:.2f} | {result} |"
        )
        summary[name] = {
            "hits": hits,
            "kappa": kappa,
            "ci": [low, high],
            "verdict": result,
        }
    detail = [
        {"id": r["id"], "human": h, **{n: p[i] for n, p in predictions.items()}}
        for i, (r, h) in enumerate(zip(rows, human, strict=True))
    ]
    RESULTS.write_text(
        json.dumps({"summary": summary, "detail": detail}, ensure_ascii=False, indent=2)
        + "\n"
    )


if __name__ == "__main__":
    main()
