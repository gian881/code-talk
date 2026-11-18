# Testa a transcrição sem carregar o Whisper: a medida de pausa e as palavras-chave.

from types import SimpleNamespace

import numpy as np
import pytest

from prova_do_meu_codigo import transcription
from prova_do_meu_codigo.question import FACTORIAL
from prova_do_meu_codigo.transcription import Transcriber, Transcript

SILENCE = np.zeros(16000, dtype=np.float32)


def test_longest_pause_is_the_biggest_gap() -> None:
    transcript = Transcript(
        text="a b c", segments=[(0.0, 3.1), (15.2, 19.8), (20.0, 21.0)]
    )
    assert round(transcript.longest_pause, 1) == 12.1


def test_one_segment_has_no_pause() -> None:
    assert Transcript(text="a", segments=[(0.0, 2.0)]).longest_pause == 0.0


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
            spoken = SimpleNamespace(text=" chamar ela mesma", start=0.0, end=1.0)
            return [spoken], None

    monkeypatch.setattr(transcription, "WhisperModel", FakeWhisper)
    return received


def test_hotwords_reach_whisper(calls: list[dict[str, object]]) -> None:
    Transcriber().transcribe(SILENCE, hotwords="chama ela mesma")
    assert calls[-1]["hotwords"] == "chama ela mesma"


def test_without_hotwords_whisper_gets_none(calls: list[dict[str, object]]) -> None:
    Transcriber().transcribe(SILENCE)
    assert calls[-1]["hotwords"] is None


def test_demo_question_has_hotwords() -> None:
    assert "chama ela mesma" in FACTORIAL.hotwords


def test_transcript_knows_the_audio_duration(calls: list[dict[str, object]]) -> None:
    two_seconds = np.zeros(32000, dtype=np.float32)  # 16 kHz
    assert Transcriber().transcribe(two_seconds).duration == 2.0
