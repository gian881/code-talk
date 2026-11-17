# Testa a leitura de áudio sem precisar de microfone nem de modelo.

import wave
from pathlib import Path

import numpy as np

from prova_do_meu_codigo import load_audio


def _write_tone(path: Path, rate: int, seconds: float) -> None:
    """Grava um tom de 440 Hz (nota lá) num wav mono de 16 bits."""
    t = np.arange(int(rate * seconds)) / rate
    wave_values = 0.3 * np.sin(2 * np.pi * 440 * t) * 32767
    samples = wave_values.astype(np.int16)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(samples.tobytes())


def test_converts_to_16khz_mono(tmp_path: Path) -> None:
    path = tmp_path / "tom.wav"
    _write_tone(path, rate=22_050, seconds=1.0)
    audio = load_audio(path)
    peak = float(np.abs(audio).max())
    assert audio.dtype == np.float32
    assert audio.ndim == 1
    assert abs(len(audio) - 16_000) < 200
    assert 0.2 < peak < 0.4
