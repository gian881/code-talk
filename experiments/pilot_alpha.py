# α de Krippendorff do piloto (análise POSTERIOR ao piloto, para comparar com a NYU).
"""Lê experiments/pilot_results.json (saída de run_pilot_judges.py) e calcula o α
nominal, com IC 95% por bootstrap, para: cada juiz contra o rótulo humano e Laya
contra Qwen (o par LLM contra LLM, que é o da NYU).
uso: uv run python experiments/pilot_alpha.py
"""

import json
from pathlib import Path

from prova_do_meu_codigo.agreement import alpha_ci, krippendorff_alpha

DETAIL = json.loads(Path("experiments/pilot_results.json").read_text())["detail"]
PAIRS = {
    "humano × Laya": ("human", "Laya"),
    "humano × Qwen3-8B": ("human", "Qwen3-8B"),
    "Laya × Qwen3-8B (par da NYU)": ("Laya", "Qwen3-8B"),
}

print(f"n = {len(DETAIL)} respostas\n")
print("| par | α | IC 95% |")
print("| :-- | --: | :-- |")
for name, (first, second) in PAIRS.items():
    units = [(row[first], row[second]) for row in DETAIL]
    low, high = alpha_ci(units)
    print(f"| {name} | {krippendorff_alpha(units):.2f} | {low:.2f} a {high:.2f} |")
