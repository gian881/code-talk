# Segundo teste: Laya e Qwen julgam respostas de alunos reais da base Mohler (2011).
"""Corte B (fixado no exp.md §7 antes de rodar): nota média até 2,0 = errado,
2,5 a 4,5 = parcial, 5,0 = certo. Sorteia o mesmo número de cada classe com semente
fixa, tira os marcadores <STOP>, roda os dois juízes SEM mudar o prompt do piloto e
imprime a tabela (acerto, κ, α de Krippendorff nominal com IC 95%, veredito).
uso: uv run python experiments/run_mohler_judges.py <mohler_cleaned_oe.json> [por_classe]
"""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from run_pilot_judges import qwen_label  # o mesmo prompt do piloto, sem cópia

from prova_do_meu_codigo.agreement import (
    alpha_ci,
    bootstrap_ci,
    cohen_kappa,
    krippendorff_alpha,
    verdict,
)
from prova_do_meu_codigo.judge import LABELS, Judge
from prova_do_meu_codigo.question import Question

THRESHOLD = 0.800  # α, o mesmo limiar do exp.md §5
SEED = 0
DATA = Path(sys.argv[1])
PER_CLASS = int(sys.argv[2]) if len(sys.argv) > 2 else 171
RESULTS = Path("experiments/mohler_results.json")


def human_label(score: float) -> str:
    """Corte B."""
    if score <= 2.0:
        return "errado"
    return "certo" if score == 5.0 else "parcial"


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("<STOP>", " ")).strip()


def sample(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """PER_CLASS respostas de cada classe, sorteadas com semente fixa."""
    rows = sorted(rows, key=lambda r: str(r["id"]))
    rng = random.Random(SEED)
    picked: list[dict[str, object]] = []
    for label in LABELS:
        pool = [r for r in rows if human_label(float(str(r["score_avg"]))) == label]
        picked += rng.sample(pool, min(PER_CLASS, len(pool)))
    return picked


def main() -> None:
    rows = sample(json.loads(DATA.read_text()))
    judge = Judge()
    detail = []
    for index, row in enumerate(rows, 1):
        question = Question(
            concept="Mohler",
            snippet="",
            text=clean(str(row["question"])),
            expected_answer=clean(str(row["instructor_answer"])),
        )
        answer = clean(str(row["student_answer"]))
        detail.append(
            {
                "id": row["id"],
                "score_avg": row["score_avg"],
                "human": human_label(float(str(row["score_avg"]))),
                "Laya": judge.judge(question, answer).label,
                "Qwen3-8B": qwen_label(question, answer),
            }
        )
        if index % 50 == 0:
            print(f"[{index}/{len(rows)}]", file=sys.stderr, flush=True)
    RESULTS.write_text(json.dumps(detail, ensure_ascii=False, indent=2) + "\n")
    report(detail)


def report(detail: list[dict[str, object]]) -> None:
    classes = Counter(str(d["human"]) for d in detail)
    print(f"n = {len(detail)} respostas; por classe: {dict(classes)}; semente {SEED}\n")
    print("| par | acerto | kappa | α | IC 95% do α | veredito (α ≥ 0,800) |")
    print("| :-- | --: | --: | --: | :-- | :-- |")
    pairs = {
        "humano × Laya": ("human", "Laya"),
        "humano × Qwen3-8B": ("human", "Qwen3-8B"),
        "Laya × Qwen3-8B": ("Laya", "Qwen3-8B"),
    }
    for name, (first, second) in pairs.items():
        a = [str(d[first]) for d in detail]
        b = [str(d[second]) for d in detail]
        hits = sum(x == y for x, y in zip(a, b, strict=True))
        low, high = alpha_ci(list(zip(a, b, strict=True)))
        kappa_low, kappa_high = bootstrap_ci(a, b)
        alpha = krippendorff_alpha(list(zip(a, b, strict=True)))
        print(
            f"| {name} | {hits}/{len(a)} | {cohen_kappa(a, b):.2f} "
            f"({kappa_low:.2f} a {kappa_high:.2f}) | {alpha:.2f} "
            f"| {low:.2f} a {high:.2f} | {verdict(low, high, THRESHOLD)} |"
        )
    for judge_name in ("Laya", "Qwen3-8B"):
        print(f"\nmatriz {judge_name} (linhas: humano; colunas: juiz)")
        print("| | " + " | ".join(LABELS) + " |\n| :-- | --: | --: | --: |")
        counts = Counter((str(d["human"]), str(d[judge_name])) for d in detail)
        for h in LABELS:
            print(f"| {h} | " + " | ".join(str(counts[(h, j)]) for j in LABELS) + " |")


if __name__ == "__main__":
    main()
