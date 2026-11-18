# Testa os alertas dos sinais, sem servidor.

from prova_do_meu_codigo.signals import PAUSE_ALERT_SECONDS, build_signals


def test_long_pause_raises_alert() -> None:
    signals = build_signals(0, 0, 3000, 0, "gravado", PAUSE_ALERT_SECONDS + 1)
    assert signals.alerts == ["pausa de 9 s no meio da fala"]


def test_no_alerts_when_calm() -> None:
    signals = build_signals(1, 2, 5000, 0, "arquivo", 2.0)
    assert signals.alerts == []
    assert signals.source == "arquivo"


def test_unknown_source_is_marked() -> None:
    assert build_signals(0, 0, 0, 0, "hack", 0.0).source == "desconhecido"


def test_leaving_the_page_is_a_signal_not_an_alert() -> None:
    # decisão de 18/11: sair da página aparece nos sinais, mas não vira alerta
    signals = build_signals(0, 0, 3000, 3, "gravado", 0.0)
    assert signals.left_page == 3
    assert signals.alerts == []
