# Protótipo do sem2: voz → Whisper → juiz Laya → seguimento do LLM, tudo local.
"""Uso:
uv run prova-do-meu-codigo resposta.m4a [--seguimento] [--whisper base]

Com --seguimento, depois do seguimento o programa espera o caminho do segundo
áudio (a resposta ao seguimento), com os modelos já carregados.
"""

import argparse
import resource
import time
from pathlib import Path

from .audio import load_audio
from .followup import FollowUpGenerator
from .judge import Judge, Verdict
from .question import FACTORIAL, Question
from .transcription import Transcriber

__all__ = [
    "FollowUpGenerator",
    "Judge",
    "Question",
    "Transcriber",
    "Verdict",
    "load_audio",
    "main",
    "points",
]

# decisão do flx § 1: certo vale 1, parcial 0,5, errado 0; a pergunta vale a média
# das respostas (a 1ª e o seguimento), de 0 a 1
POINTS = {"certo": 1.0, "parcial": 0.5, "errado": 0.0}


def points(verdicts: list[Verdict]) -> float:
    values = [POINTS[v.label] for v in verdicts]
    total = sum(values)
    return total / len(values)


def _peak_memory_mb() -> int:
    # no Linux, ru_maxrss vem em KB
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return usage.ru_maxrss // 1024


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="voz → Whisper → Laya → seguimento")
    parser.add_argument("audio", type=Path, help="resposta gravada")
    parser.add_argument("--seguimento", action="store_true", help="espera o 2º áudio")
    parser.add_argument("--whisper", default="small", help="tiny, base ou small")
    return parser.parse_args()


class Pipeline:
    """Os três modelos carregados uma vez: Whisper, Laya e o LLM."""

    def __init__(self, whisper_size: str) -> None:
        self.transcriber = Transcriber(whisper_size)
        self.judge = Judge()
        self.follow_up = FollowUpGenerator()
        self.follow_up.warm_up()

    def answer(self, question: Question, path: Path) -> tuple[Verdict, str]:
        """Transcreve e julga uma resposta; devolve o veredito e o texto ouvido."""
        t0 = time.perf_counter()
        audio = load_audio(path)
        text = self.transcriber.transcribe(audio)
        t1 = time.perf_counter()
        verdict = self.judge.judge(question, text)
        t2 = time.perf_counter()
        _print_verdict(path, text, verdict)
        print(f"   tempo:    voz→texto {t1 - t0:.1f} s · juiz {t2 - t1:.2f} s")
        return verdict, text


def _print_verdict(path: Path, text: str, verdict: Verdict) -> None:
    probs = "  ".join(f"{k} {v:.0%}" for k, v in verdict.probabilities.items())
    label = verdict.label.upper()
    print(f"\n🎙  {path.name}")
    print(f"   ouvido:   {text}")
    print(f"   veredito: {label}  ({probs})")
    if verdict.needs_teacher_review:
        print(f"   confiança {verdict.confidence:.0%}: vai para o professor revisar")


def _ask_second_audio() -> Path | None:
    typed = input("\ncaminho do áudio do seguimento (Enter para sair): ")
    cleaned = typed.strip().strip("'\"")
    return Path(cleaned) if cleaned else None


def main() -> None:
    options = _parse_args()
    question = FACTORIAL
    print(f"\nconceito: {question.concept}\n\n{question.snippet}\n")
    print(f"pergunta: {question.text}")

    start = time.perf_counter()
    pipeline = Pipeline(options.whisper)
    print(f"\n[modelos carregados em {time.perf_counter() - start:.1f} s]")

    verdict, text = pipeline.answer(question, options.audio)
    verdicts = [verdict]
    t0 = time.perf_counter()
    follow_up = pipeline.follow_up.generate(question, text)
    print(f"\n💬 seguimento: {follow_up}")
    print(f"   tempo:    LLM {time.perf_counter() - t0:.1f} s")

    second = _ask_second_audio() if options.seguimento else None
    if second is not None:
        # o seguimento é julgado contra a mesma resposta esperada da pergunta
        second_verdict, _ = pipeline.answer(question, second)
        verdicts.append(second_verdict)

    print(f"\npontos da pergunta (provisórios): {points(verdicts):.2g} de 1")
    total = time.perf_counter() - start
    print(
        f"[total {total:.1f} s · pico de memória do Python {_peak_memory_mb()} MB; o LLM roda à parte, no Ollama]"
    )
