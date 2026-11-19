# Servidor web da demo: o celular grava a resposta e recebe veredito e seguimento.
"""Roda local (uvicorn em 127.0.0.1:8000); o Tailscale expõe em HTTPS só para os
aparelhos do aluno (`tailscale serve`). O terminal mostra tudo, como no --demo.
"""

import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .highlight import highlighted_block, inline_code_html
from .judge import Verdict
from .question import FACTORIAL, Question
from .signals import append_record, build_signals, print_signals, signals_dict
from .teacher import make_router
from .transcription import NoSpeechError, Transcript
from .web_models import AnswerOut, FollowUpOut, QuestionOut

PAGE = Path(__file__).parent / "static" / "index.html"
# áudios e registro ficam para o professor revisar (fora do git: .gitignore)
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


def create_app(engine: Engine, question: Question = FACTORIAL) -> FastAPI:
    app = FastAPI(title="Code Talk")
    sessions: dict[str, list[Verdict]] = {}
    heard: dict[str, str] = {}  # o último texto ouvido em cada sessão
    asked: dict[str, str] = {}  # o seguimento feito em cada sessão (pergunta 2)
    # um modelo por vez: a CPU não dá conta de duas respostas juntas
    lock = threading.Lock()

    def judge(path: Path) -> tuple[Verdict, Transcript]:
        with lock:
            try:
                return engine.answer(question, path)
            except NoSpeechError:
                # 422: o celular mostra "não consegui entender seu áudio"
                raise HTTPException(status_code=422, detail="sem fala") from None

    # a pasta é lida na hora de cada pedido (os testes trocam RECORDINGS)
    app.include_router(make_router(lambda: RECORDINGS))
    # arquivos que as duas páginas dividem (tema claro/escuro)
    app.mount("/static", StaticFiles(directory=PAGE.parent), name="static")

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @app.get("/api/question")
    def get_question() -> QuestionOut:
        block, css = highlighted_block(question.snippet)
        text_html = inline_code_html(question.text)
        return QuestionOut(
            concept=question.concept,
            snippet=question.snippet,
            snippet_html=block,
            snippet_css=css,
            text=question.text,
            text_html=text_html,
        )

    @app.post("/api/answer")
    def post_answer(
        audio: UploadFile,
        step: int = Form(),
        session: str = Form(),
        rerecords: int = Form(0),
        no_speech: int = Form(0),
        reaction_ms: int = Form(0),
        left_page: int = Form(0),
        source: str = Form("gravado"),
    ) -> AnswerOut:
        """Transcreve e julga; devolve o veredito na hora (o seguimento vem depois)."""
        start = time.perf_counter()
        path = _save(audio, session, step)
        verdict, transcript = judge(path)
        pause = transcript.longest_pause
        signals = build_signals(
            rerecords, no_speech, reaction_ms, left_page, source, pause
        )
        print_signals(signals)
        heard[session] = transcript.text
        verdicts = sessions.setdefault(session, [])
        verdicts.append(verdict)
        values = [POINTS[v.label] for v in verdicts]
        points = sum(values) / len(values) if step == 2 else None
        # o professor precisa ver o que foi perguntado, não só o que foi ouvido
        text = question.text if step == 1 else asked.get(session, "")
        record: dict[str, object] = {"session": session, "step": step}
        record |= {"question": text, "audio": path.name, "heard": transcript.text}
        # quanto do "tempo até enviar" foi o próprio áudio (o resto: pensar, regravar)
        record |= {"audio_seconds": round(transcript.duration, 1)}
        record |= {"verdict": asdict(verdict), "signals": signals_dict(signals)}
        append_record(RECORDINGS / "registro.jsonl", record)
        seconds = round(time.perf_counter() - start, 1)
        return AnswerOut.of(transcript.text, verdict, signals, points, seconds)

    @app.post("/api/follow-up")
    def post_follow_up(session: str = Form()) -> FollowUpOut:
        """Gera o seguimento a partir da última resposta ouvida nessa sessão."""
        if session not in heard:
            raise HTTPException(status_code=404, detail="nenhuma resposta ainda")
        start = time.perf_counter()
        with lock:
            text = engine.follow_up.generate(question, heard[session])
        asked[session] = text
        print(f"\n💬 seguimento: {text}", flush=True)
        seconds = round(time.perf_counter() - start, 1)
        text_html = inline_code_html(text)
        return FollowUpOut(follow_up=text, follow_up_html=text_html, seconds=seconds)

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
