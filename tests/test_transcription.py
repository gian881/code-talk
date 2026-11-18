# Testa a chamada do Whisper com um modelo falso: confere o que chega a ele.

from types import SimpleNamespace

import numpy as np
import pytest

from prova_do_meu_codigo import transcription
from prova_do_meu_codigo.question import FACTORIAL
from prova_do_meu_codigo.transcription import Transcriber

SILENCE = np.zeros(16000, dtype=np.float32)


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    """Troca o Whisper por um falso; devolve os argumentos que ele recebeu."""
    received: list[dict[str, object]] = []

    class FakeWhisper:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def transcribe(
            self, audio: object, **kwargs: object
        ) -> tuple[list[SimpleNamespace], None]:
            received.append(kwargs)
            return [SimpleNamespace(text=" chamar ela mesma")], None

    monkeypatch.setattr(transcription, "WhisperModel", FakeWhisper)
    return received


def test_hotwords_and_vad_reach_whisper(calls: list[dict[str, object]]) -> None:
    text = Transcriber().transcribe(SILENCE, hotwords="chama ela mesma")
    assert text == "chamar ela mesma"
    assert calls[-1]["hotwords"] == "chama ela mesma"
    assert calls[-1]["vad_filter"] is True


def test_without_hotwords_whisper_gets_none(calls: list[dict[str, object]]) -> None:
    Transcriber().transcribe(SILENCE)
    assert calls[-1]["hotwords"] is None


def test_demo_question_has_hotwords() -> None:
    assert "chama ela mesma" in FACTORIAL.hotwords
