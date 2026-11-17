# Lê um arquivo de áudio (wav, mp3, m4a, ogg...) no formato que o Whisper usa.
"""O Whisper espera áudio mono, a 16 000 amostras por segundo, em float32.

A conversão é feita aqui, com o PyAV (FFmpeg), para aceitar gravações de celular.
"""

from pathlib import Path

import av
import numpy as np
from av.audio.frame import AudioFrame
from numpy.typing import NDArray

WHISPER_RATE = 16_000


def _to_mono_array(frame: AudioFrame) -> NDArray[np.float32]:
    """Achata um quadro já convertido num vetor de float32."""
    samples = frame.to_ndarray()
    flat = samples.reshape(-1)
    return flat.astype(np.float32)


def load_audio(path: Path) -> NDArray[np.float32]:
    """Decodifica o arquivo e converte para mono, 16 kHz, float32."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=WHISPER_RATE)
    chunks: list[NDArray[np.float32]] = []
    with av.open(str(path)) as container:
        for frame in container.decode(audio=0):
            converted = resampler.resample(frame)
            chunks.extend(_to_mono_array(c) for c in converted)
    # resample(None) esvazia o que sobrou dentro do conversor
    leftover = resampler.resample(None)
    chunks.extend(_to_mono_array(c) for c in leftover)
    if not chunks:
        raise ValueError(f"nenhum áudio em {path}")
    return np.concatenate(chunks)
