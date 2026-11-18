# Protótipo do sem2: voz → Whisper → juiz Laya → seguimento do LLM, tudo local.
"""Uso:
uv run prova-do-meu-codigo --demo [NN]      # espera NN_resposta_1/2.m4a no Drive
uv run prova-do-meu-codigo resposta.m4a [--seguimento] [--whisper base]

Com --seguimento, depois do seguimento o programa espera o caminho do segundo
áudio (a resposta ao seguimento), com os modelos já carregados.
"""

import argparse
import resource
import time
from pathlib import Path

from .audio import load_audio
from .demo import DEMO_DIR, answer_path, next_demo_number, wait_for_file
from .followup import FollowUpGenerator
from .judge import Judge, Verdict
from .question import FACTORIAL, Question
from .transcription import NoSpeechError, Transcriber, Transcript

__all__ = [
    "FollowUpGenerator",
    "Judge",
    "NoSpeechError",
    "Question",
    "Transcriber",
    "Transcript",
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
    parser.add_argument("audio", type=Path, nargs="?", help="resposta gravada")
    parser.add_argument(
        "--demo", type=int, nargs="?", const=0, help="modo demo; NN opcional"
    )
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

    def answer(self, question: Question, path: Path) -> tuple[Verdict, Transcript]:
        """Transcreve e julga uma resposta; devolve o veredito e a transcrição.

        Sem fala no áudio, levanta NoSpeechError antes de julgar.
        """
        t0 = time.perf_counter()
        audio = load_audio(path)
        try:
            transcript = self.transcriber.transcribe(audio, question.hotwords or None)
        except NoSpeechError:
            print(f"\n🎙  {path.name}\n   não ouvi fala nenhuma: precisa regravar")
            raise
        t1 = time.perf_counter()
        verdict = self.judge.judge(question, transcript.text)
        t2 = time.perf_counter()
        _print_verdict(path, transcript.text, verdict)
        print(f"   tempo:    voz→texto {t1 - t0:.1f} s · juiz {t2 - t1:.2f} s")
        return verdict, transcript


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


def _follow_up(pipeline: Pipeline, question: Question, text: str) -> None:
    t0 = time.perf_counter()
    follow_up = pipeline.follow_up.generate(question, text)
    print(f"\n💬 seguimento: {follow_up}")
    print(f"   tempo:    LLM {time.perf_counter() - t0:.1f} s")


def _second_path(options: argparse.Namespace, demo: int | None) -> Path | None:
    """O 2º áudio: no modo demo, espera o arquivo; senão, pergunta o caminho."""
    if demo is not None:
        path = answer_path(DEMO_DIR, demo, 2)
        wait_for_file(path)
        return path
    return _ask_second_audio() if options.seguimento else None


def main() -> None:
    options = _parse_args()
    if options.audio is None and options.demo is None:
        raise SystemExit("passe um áudio ou --demo (veja --help)")
    demo = None
    if options.demo is not None:
        demo = options.demo or next_demo_number(DEMO_DIR)
    question = FACTORIAL
    title = f"demo {demo:02d} · " if demo is not None else ""
    print(f"\n{title}conceito: {question.concept}\n\n{question.snippet}\n")

    start = time.perf_counter()
    pipeline = Pipeline(options.whisper)
    print(f"[modelos carregados em {time.perf_counter() - start:.1f} s]")
    print(f"\npergunta: {question.text}")

    first = options.audio
    if demo is not None:
        first = answer_path(DEMO_DIR, demo, 1)
        wait_for_file(first)
    verdict, transcript = pipeline.answer(question, first)
    verdicts = [verdict]
    _follow_up(pipeline, question, transcript.text)

    second = _second_path(options, demo)
    if second is not None:
        # o seguimento é julgado contra a mesma resposta esperada da pergunta
        second_verdict, _ = pipeline.answer(question, second)
        verdicts.append(second_verdict)

    print(f"\npontos da pergunta (provisórios): {points(verdicts):.2g} de 1")
    total = time.perf_counter() - start
    print(
        f"[total {total:.1f} s · pico de memória do Python {_peak_memory_mb()} MB; o LLM roda à parte, no Ollama]"
    )
