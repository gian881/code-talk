# Página do professor: todas as runs do registro, com áudio, veredito, sinais e revisão.
"""Lê recordings/registro.jsonl (uma linha por resposta) e recordings/revisoes.jsonl
(a palavra final do professor). A revisão vira dado rotulado para o fine-tuning.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import FileResponse

from .judge import CONFIDENCE_THRESHOLD
from .signals import append_record

PAGE = Path(__file__).parent / "static" / "professor.html"
LABELS = ("certo", "parcial", "errado")
POINTS = {"certo": 1.0, "parcial": 0.5, "errado": 0.0}
# só nomes que o próprio servidor cria: impede pedir arquivos fora de recordings/
AUDIO_NAME = re.compile(r"^[A-Za-z0-9]{1,12}_resposta_[12]\.(webm|m4a|ogg|mp3|wav)$")


def read_lines(path: Path) -> list[dict[str, object]]:
    """Lê um arquivo JSONL; linhas quebradas são ignoradas."""
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def load_runs(folder: Path) -> list[dict[str, object]]:
    """Agrupa as respostas por sessão, aplica as revisões e calcula os pontos."""
    # a última linha de cada resposta vale; rótulo vazio = revisão removida
    reviews = {
        (str(r.get("session")), r.get("step")): str(r.get("label") or "") or None
        for r in read_lines(folder / "revisoes.jsonl")
    }
    runs: dict[str, dict[str, object]] = {}
    for row in read_lines(folder / "registro.jsonl"):
        session = str(row.get("session"))
        run = runs.setdefault(
            session, {"session": session, "at": row.get("at"), "answers": []}
        )
        review = reviews.get((session, row.get("step")))
        answers = run["answers"]
        if isinstance(answers, list):
            verdict = _with_review_flag(row.get("verdict"))
            answers.append({**row, "verdict": verdict, "review": review})
    return sorted((_score(run) for run in runs.values()), key=_newest, reverse=True)


def _with_review_flag(verdict: object) -> dict[str, object]:
    """Marca se a Laya pede o professor (confiança < limiar).

    O registro só guarda a confiança; calcular aqui vale também para runs antigas.
    """
    if not isinstance(verdict, dict):
        return {}
    confidence = verdict.get("confidence")
    low = isinstance(confidence, int | float) and confidence < CONFIDENCE_THRESHOLD
    return {**verdict, "needs_teacher_review": low}


def _final_label(answer: dict[str, object]) -> str:
    """A palavra do professor, se houver; senão, a da Laya."""
    verdict = answer.get("verdict")
    laya = verdict.get("label") if isinstance(verdict, dict) else None
    return str(answer.get("review") or laya or "errado")


def _score(run: dict[str, object]) -> dict[str, object]:
    answers = run["answers"] if isinstance(run["answers"], list) else []
    labels = [_final_label(a) for a in answers]
    values = [POINTS.get(label, 0.0) for label in labels]
    run["points"] = sum(values) / len(values) if values else None
    return run


def _newest(run: dict[str, object]) -> str:
    return str(run.get("at") or "")


def make_router(folder_of: Callable[[], Path]) -> APIRouter:
    """As rotas do professor; folder_of() devolve a pasta recordings/ atual."""
    router = APIRouter()

    @router.get("/professor")
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @router.get("/api/runs")
    def runs() -> list[dict[str, object]]:
        return load_runs(folder_of())

    @router.get("/api/audio/{name}")
    def audio(name: str) -> FileResponse:
        path = folder_of() / name
        if not AUDIO_NAME.match(name) or not path.exists():
            raise HTTPException(status_code=404, detail="áudio não encontrado")
        return FileResponse(path)

    @router.post("/api/review")
    def review(
        session: str = Form(), step: int = Form(), label: str = Form("")
    ) -> dict[str, str]:
        # "" desfaz a revisão: nada é apagado, só entra uma linha nova
        if label and label not in LABELS:
            raise HTTPException(status_code=422, detail="rótulo inválido")
        record: dict[str, object] = {"session": session, "step": step, "label": label}
        append_record(folder_of() / "revisoes.jsonl", record)
        print(
            f"   👩‍🏫 professor: sessão {session}, resposta {step} → {label or 'sem revisão'}",
            flush=True,
        )
        return {"ok": "revisado" if label else "revisão removida"}

    return router
