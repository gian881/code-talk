# Protótipo do sem2: voz do aluno → Whisper → juiz Laya, tudo local.
"""Uso:
uv run prova-do-meu-codigo resposta.wav [outra.m4a ...] [--whisper base]
"""

import argparse
import resource
import time
from pathlib import Path

from .audio import load_audio
from .judge import Judge, Verdict
from .question import FACTORIAL, Question
from .transcription import Transcriber

__all__ = ["Judge", "Question", "Transcriber", "Verdict", "load_audio", "main"]


def _peak_memory_mb() -> int:
    # no Linux, ru_maxrss vem em KB
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return usage.ru_maxrss // 1024


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="voz → Whisper → juiz Laya")
    parser.add_argument("audios", nargs="+", type=Path, help="respostas gravadas")
    parser.add_argument("--whisper", default="small", help="tiny, base ou small")
    return parser.parse_args()


def _print_verdict(path: Path, text: str, verdict: Verdict) -> None:
    probs = "  ".join(f"{k} {v:.0%}" for k, v in verdict.probabilities.items())
    label = verdict.label.upper()
    print(f"🎙  {path.name}")
    print(f"   ouvido:   {text}")
    print(f"   veredito: {label}  ({probs})")
    if verdict.needs_teacher_review:
        print(f"   confiança {verdict.confidence:.0%}: vai para o professor revisar")


def main() -> None:
    options = _parse_args()
    question = FACTORIAL
    print(f"\nconceito: {question.concept}\n\n{question.snippet}\n")
    print(f"pergunta: {question.text}\n")

    # carregar é a parte lenta: acontece uma vez e serve para todos os áudios
    start = time.perf_counter()
    transcriber = Transcriber(options.whisper)
    judge = Judge()
    load_time = time.perf_counter() - start
    print(f"[modelos carregados em {load_time:.1f} s]\n")

    for path in options.audios:
        t0 = time.perf_counter()
        audio = load_audio(path)
        text = transcriber.transcribe(audio)
        t1 = time.perf_counter()
        verdict = judge.judge(question, text)
        t2 = time.perf_counter()
        _print_verdict(path, text, verdict)
        print(f"   tempo:    voz→texto {t1 - t0:.1f} s · juiz {t2 - t1:.2f} s\n")

    total = time.perf_counter() - start
    print(f"[total {total:.1f} s · pico de memória {_peak_memory_mb()} MB]")
