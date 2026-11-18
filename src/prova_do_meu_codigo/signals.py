# Sinais para o professor: o que aconteceu enquanto o aluno respondia, e os alertas.
"""Nenhum sinal prova cola: servem para o professor olhar com atenção. O aluno vê
os mesmos sinais na tela (transparência). Os limites são configuráveis e devem
ser calibrados no piloto.
"""

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

PAUSE_ALERT_SECONDS = 8.0  # decisão de 18/11: pausa acima disso vira alerta
LEFT_PAGE_ALERT = 1  # sair da página esta quantidade de vezes ou mais vira alerta


@dataclass(frozen=True)
class Signals:
    rerecords: int  # o aluno descartou (🗑) ou cancelou (✖)
    no_speech: int  # o servidor não entendeu (só ruído): não é culpa do aluno
    reaction_seconds: float
    left_page: int
    source: str  # "gravado" (botão) ou "arquivo" (📎)
    longest_pause: float
    alerts: list[str] = field(default_factory=list)


def build_signals(
    rerecords: int,
    no_speech: int,
    reaction_ms: int,
    left_page: int,
    source: str,
    longest_pause: float,
) -> Signals:
    """Junta o que a página mediu com a pausa medida pelo Whisper e gera os alertas."""
    alerts = []
    if longest_pause > PAUSE_ALERT_SECONDS:
        alerts.append(f"pausa de {longest_pause:.0f} s no meio da fala")
    if left_page >= LEFT_PAGE_ALERT:
        alerts.append(f"saiu da página {left_page}× durante a resposta")
    return Signals(
        rerecords=max(rerecords, 0),
        no_speech=max(no_speech, 0),
        reaction_seconds=round(max(reaction_ms, 0) / 1000, 1),
        left_page=max(left_page, 0),
        source=source if source in ("gravado", "arquivo") else "desconhecido",
        longest_pause=round(longest_pause, 1),
        alerts=alerts,
    )


def append_record(log: Path, record: dict[str, object]) -> None:
    """Acrescenta uma linha JSON ao registro do professor (uma por resposta)."""
    stamped = {"at": datetime.now().isoformat(timespec="seconds"), **record}
    line = json.dumps(stamped, ensure_ascii=False)
    with log.open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def signals_dict(signals: Signals) -> dict[str, object]:
    return asdict(signals)


def print_signals(signals: Signals) -> None:
    """Mostra os sinais no terminal, para a turma ver na demo."""
    alerts = " · ".join(f"⚠ {a}" for a in signals.alerts) or "sem alertas"
    print(
        f"   📋 sinais: regravou {signals.rerecords}× · não entendido"
        f" {signals.no_speech}× · {signals.reaction_seconds} s"
        f" até enviar · saiu da página {signals.left_page}× · {signals.source} ·"
        f" maior pausa {signals.longest_pause} s · {alerts}",
        flush=True,
    )
