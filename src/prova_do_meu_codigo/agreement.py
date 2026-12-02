# Concordância entre um juiz e o professor: kappa de Cohen com intervalo de confiança.
"""O kappa desconta a concordância que aconteceria por sorte. O IC de 95% vem de
reamostrar as respostas (bootstrap) com semente fixa, para o resultado se repetir.
"""

import random
from collections import Counter
from collections.abc import Sequence


def cohen_kappa(human: list[str], judge: list[str]) -> float:
    """Kappa de Cohen entre dois rotuladores nas mesmas respostas."""
    if len(human) != len(judge) or not human:
        raise ValueError("listas vazias ou de tamanhos diferentes")
    total = len(human)
    observed = sum(h == j for h, j in zip(human, judge, strict=True)) / total
    human_freq, judge_freq = Counter(human), Counter(judge)
    expected = sum(human_freq[c] * judge_freq[c] for c in human_freq) / total**2
    if expected == 1:  # os dois sempre dizem o mesmo rótulo: kappa não se define
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def bootstrap_ci(
    human: list[str],
    judge: list[str],
    rounds: int = 2000,
    seed: int = 0,
) -> tuple[float, float]:
    """IC de 95% do kappa, pelos percentis 2,5 e 97,5 de `rounds` reamostragens."""
    rng = random.Random(seed)
    indices = range(len(human))
    values = []
    for _ in range(rounds):
        pick = [rng.choice(indices) for _ in indices]
        values.append(cohen_kappa([human[i] for i in pick], [judge[i] for i in pick]))
    values.sort()
    return values[int(0.025 * rounds)], values[int(0.975 * rounds) - 1]


def verdict(low: float, high: float, threshold: float) -> str:
    """Passou, caiu ou inconclusivo, pela regra do exp.md."""
    if low >= threshold:
        return "passou"
    if high < threshold:
        return "caiu"
    return "inconclusivo"


def krippendorff_alpha(units: Sequence[Sequence[str]]) -> float:
    """α de Krippendorff (nominal, sem dados faltantes): cada unidade é uma resposta
    com o rótulo de cada avaliador. Funciona com 2 ou mais avaliadores."""
    raters = len(units[0])
    if raters < 2 or any(len(unit) != raters for unit in units):
        raise ValueError("cada unidade precisa do mesmo número (>= 2) de rótulos")
    marginals = Counter(label for unit in units for label in unit)
    total = raters * len(units)
    # desacordo observado: pares de rótulos diferentes dentro de cada unidade
    observed = 0.0
    for unit in units:
        counts = Counter(unit)
        observed += sum(
            counts[a] * counts[b] for a in counts for b in counts if a != b
        ) / (raters - 1)
    expected = sum(
        marginals[a] * marginals[b] for a in marginals for b in marginals if a != b
    )
    if expected == 0:  # todos os rótulos iguais: não há o que discordar
        return 1.0
    return 1 - (total - 1) * observed / expected


def alpha_ci(
    units: Sequence[Sequence[str]], rounds: int = 2000, seed: int = 0
) -> tuple[float, float]:
    """IC de 95% do α pelo mesmo bootstrap (semente fixa) usado no kappa."""
    rng = random.Random(seed)
    values = sorted(
        krippendorff_alpha([rng.choice(units) for _ in units]) for _ in range(rounds)
    )
    return values[int(0.025 * rounds)], values[int(0.975 * rounds) - 1]
