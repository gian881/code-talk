# Transforma a fala do aluno em texto com o Whisper, rodando local na CPU.

from dataclasses import dataclass

import numpy as np
from faster_whisper import WhisperModel
from numpy.typing import NDArray

from .audio import WHISPER_RATE


class NoSpeechError(Exception):
    """O áudio não tem fala (só ruído ou silêncio): o aluno precisa regravar."""


@dataclass(frozen=True)
class Transcript:
    """O texto ouvido e, para cada trecho falado, quando começa e termina (s)."""

    text: str
    segments: list[tuple[float, float]]
    duration: float = 0.0  # duração do áudio inteiro, com silêncios (s)

    @property
    def longest_pause(self) -> float:
        """O maior silêncio entre dois trechos falados, em segundos."""
        starts = [start for start, _ in self.segments[1:]]
        ends = [end for _, end in self.segments[:-1]]
        gaps = [start - end for start, end in zip(starts, ends, strict=True)]
        return max(gaps, default=0.0)


class Transcriber:
    """Carrega o Whisper uma vez e transcreve quantas respostas precisar."""

    def __init__(self, size: str = "small") -> None:
        # int8: versão comprimida do modelo, mais leve e rápida na CPU
        self._model = WhisperModel(size, device="cpu", compute_type="int8")

    def transcribe(
        self, audio: NDArray[np.float32], hotwords: str | None = None
    ) -> Transcript:
        # language="pt" evita que o modelo gaste tempo adivinhando o idioma.
        # vad_filter: corta o que não é fala antes de transcrever; sem isso, só
        # ruído vira frase inventada ("Legendas pela comunidade de Amara.org")
        # hotwords: termos que o Whisper deve preferir quando o som for parecido
        # ("chamá-la mesmo" → "chamar ela mesma"); só corrige esses termos, ao
        # contrário do initial_prompt, que chegou a reescrever a fala do aluno
        segments, _ = self._model.transcribe(
            audio, language="pt", vad_filter=True, hotwords=hotwords
        )
        spoken = [s for s in segments if s.text.strip()]
        parts = [s.text.strip() for s in spoken]
        times = [(s.start, s.end) for s in spoken]
        text = " ".join(parts)
        if not text:
            raise NoSpeechError("nenhuma fala no áudio")
        duration = len(audio) / WHISPER_RATE
        return Transcript(text=text, segments=times, duration=duration)
