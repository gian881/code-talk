# Servidor web da demo: o celular grava a resposta e recebe veredito e seguimento.
"""Roda local (uvicorn em 127.0.0.1:8000); o Tailscale expõe em HTTPS só para os
aparelhos do aluno (`tailscale serve`). O terminal mostra tudo, como no --demo.
"""

import html
import re
import threading
import time
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pygments import highlight
from pygments.formatters.html import HtmlFormatter
from pygments.lexers.python import PythonLexer

from .judge import Verdict
from .question import FACTORIAL, Question
from .transcription import NoSpeechError, Transcript

PAGE = Path(__file__).parent / "static" / "index.html"
# áudios ficam guardados para o professor revisar (fora do git: .gitignore)
RECORDINGS = Path("recordings")
POINTS = {"certo": 1.0, "parcial": 0.5, "errado": 0.0}


class FollowUp(Protocol):
    def generate(self, question: Question, student_answer: str) -> str: ...


class Engine(Protocol):
    """O que o servidor precisa do Pipeline (assim os testes usam um falso)."""

    # property: só leitura, para aceitar classes cujo follow_up é mais específico
    @property
    def follow_up(self) -> FollowUp: ...

    def answer(self, question: Question, path: Path) -> tuple[Verdict, Transcript]: ...


class QuestionOut(BaseModel):
    concept: str
    snippet: str
    snippet_html: str
    snippet_css: str
    text: str
    text_html: str


INLINE_CODE = re.compile(r"`([^`]+)`")


def inline_code_html(text: str) -> str:
    """Texto com `código` entre crases: o resto é escapado, o código é colorido."""
    formatter = HtmlFormatter(nowrap=True)
    pieces = INLINE_CODE.split(text)
    out = []
    # split com um grupo alterna: texto, código, texto, código...
    for index, piece in enumerate(pieces):
        if index % 2 == 0:
            out.append(html.escape(piece))
            continue
        colored = highlight(piece, PythonLexer(), formatter).rstrip("\n")
        out.append(f'<code class="code inline">{colored}</code>')
    return "".join(out)


def _highlighted(code: str) -> tuple[str, str]:
    """O código colorido em HTML (Pygments) e o CSS das cores, tema escuro."""
    formatter = HtmlFormatter(style="monokai", cssclass="code")
    html = highlight(code, PythonLexer(), formatter)
    css = formatter.get_style_defs(".code")
    return html, css


class FollowUpOut(BaseModel):
    follow_up: str
    follow_up_html: str
    seconds: float


class AnswerOut(BaseModel):
    heard: str
    label: str
    probabilities: dict[str, float]
    confidence: float
    needs_teacher_review: bool
    points: float | None
    seconds: float


def create_app(engine: Engine, question: Question = FACTORIAL) -> FastAPI:
    app = FastAPI(title="Prova do meu código")
    sessions: dict[str, list[Verdict]] = {}
    heard: dict[str, str] = {}  # o último texto ouvido em cada sessão
    # um modelo por vez: a CPU não dá conta de duas respostas juntas
    lock = threading.Lock()

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @app.get("/api/question")
    def get_question() -> QuestionOut:
        html, css = _highlighted(question.snippet)
        return QuestionOut(
            concept=question.concept,
            snippet=question.snippet,
            snippet_html=html,
            snippet_css=css,
            text=question.text,
            text_html=inline_code_html(question.text),
        )

    @app.post("/api/answer")
    def post_answer(
        audio: UploadFile, step: int = Form(), session: str = Form()
    ) -> AnswerOut:
        """Transcreve e julga; devolve o veredito na hora (o seguimento vem depois)."""
        start = time.perf_counter()
        path = _save(audio, session, step)
        with lock:
            try:
                verdict, transcript = engine.answer(question, path)
            except NoSpeechError:
                # 422: o celular mostra "não consegui entender seu áudio"
                raise HTTPException(
                    status_code=422, detail="sem fala no áudio"
                ) from None
        heard[session] = transcript.text
        verdicts = sessions.setdefault(session, [])
        verdicts.append(verdict)
        values = [POINTS[v.label] for v in verdicts]
        points = sum(values) / len(values) if step == 2 else None
        return AnswerOut(
            heard=transcript.text,
            label=verdict.label,
            probabilities=verdict.probabilities,
            confidence=verdict.confidence,
            needs_teacher_review=verdict.needs_teacher_review,
            points=points,
            seconds=round(time.perf_counter() - start, 1),
        )

    @app.post("/api/follow-up")
    def post_follow_up(session: str = Form()) -> FollowUpOut:
        """Gera o seguimento a partir da última resposta ouvida nessa sessão."""
        if session not in heard:
            raise HTTPException(status_code=404, detail="nenhuma resposta ainda")
        start = time.perf_counter()
        with lock:
            text = engine.follow_up.generate(question, heard[session])
        print(f"\n💬 seguimento: {text}", flush=True)
        return FollowUpOut(
            follow_up=text,
            follow_up_html=inline_code_html(text),
            seconds=round(time.perf_counter() - start, 1),
        )

    return app


def _save(audio: UploadFile, session: str, step: int) -> Path:
    """Grava o upload em recordings/ e devolve o caminho."""
    RECORDINGS.mkdir(exist_ok=True)
    suffix = Path(audio.filename or "resposta.webm").suffix or ".webm"
    safe = "".join(c for c in session if c.isalnum())[:12] or uuid4().hex[:12]
    path = RECORDINGS / f"{safe}_resposta_{step}{suffix}"
    data = audio.file.read()
    path.write_bytes(data)
    return path


def run() -> None:
    """Carrega os modelos e sobe o servidor em 127.0.0.1:8000."""
    import uvicorn

    from . import Pipeline

    print("[carregando os modelos...]", flush=True)
    pipeline = Pipeline("small")
    app = create_app(pipeline)
    print("[pronto: http://127.0.0.1:8000 · pelo celular, o endereço do Tailscale]")
    uvicorn.run(app, host="127.0.0.1", port=8000)
