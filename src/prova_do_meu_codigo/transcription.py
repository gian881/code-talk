# Transforma a fala do aluno em texto com o Whisper, rodando local na CPU.

import numpy as np
from faster_whisper import WhisperModel
from numpy.typing import NDArray


class Transcriber:
    """Carrega o Whisper uma vez e transcreve quantas respostas precisar."""

    def __init__(self, size: str = "small") -> None:
        # int8: versão comprimida do modelo, mais leve e rápida na CPU
        self._model = WhisperModel(size, device="cpu", compute_type="int8")

    def transcribe(
        self, audio: NDArray[np.float32], hotwords: str | None = None
    ) -> str:
        # language="pt" evita que o modelo gaste tempo adivinhando o idioma.
        # vad_filter: corta o que não é fala antes de transcrever; sem isso, só
        # ruído vira frase inventada ("Legendas pela comunidade de Amara.org")
        # hotwords: termos que o Whisper deve preferir quando o som for parecido
        # ("chamá-la mesmo" → "chamar ela mesma"); só corrige esses termos, ao
        # contrário do initial_prompt, que chegou a reescrever a fala do aluno
        segments, _ = self._model.transcribe(
            audio, language="pt", vad_filter=True, hotwords=hotwords
        )
        parts = [segment.text.strip() for segment in segments]
        return " ".join(parts)
