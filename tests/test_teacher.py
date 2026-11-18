# Testa a página do professor: runs agrupadas, revisão, pontos e áudio protegido.

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prova_do_meu_codigo import web
from prova_do_meu_codigo.teacher import load_runs

from .test_web import FakeEngine


def _write_log(folder: Path) -> None:
    rows = [
        {
            "at": "2026-11-18T12:00:00",
            "session": "abc",
            "step": 1,
            "audio": "abc_resposta_1.webm",
            "heard": "chama para sempre",
            "verdict": {"label": "errado", "confidence": 0.3},
            "signals": {},
        },
        {
            "at": "2026-11-18T12:01:00",
            "session": "abc",
            "step": 2,
            "audio": "abc_resposta_2.webm",
            "heard": "estoura a pilha",
            "verdict": {"label": "certo", "confidence": 0.9},
            "signals": {},
        },
    ]
    lines = "\n".join(json.dumps(r) for r in rows)
    (folder / "registro.jsonl").write_text(lines + "\n")


def test_runs_are_grouped_and_scored(tmp_path: Path) -> None:
    _write_log(tmp_path)
    runs = load_runs(tmp_path)
    assert len(runs) == 1
    assert runs[0]["points"] == 0.5


def test_low_confidence_asks_for_teacher_review(tmp_path: Path) -> None:
    # o registro não guarda o pedido de revisão: ele é calculado da confiança
    _write_log(tmp_path)
    first, second = load_runs(tmp_path)[0]["answers"]  # ty: ignore[not-iterable]
    assert first["verdict"]["needs_teacher_review"] is True
    assert second["verdict"]["needs_teacher_review"] is False


def test_teacher_review_overrides_laya(tmp_path: Path) -> None:
    _write_log(tmp_path)
    review = {"session": "abc", "step": 1, "label": "parcial"}
    (tmp_path / "revisoes.jsonl").write_text(json.dumps(review) + "\n")
    assert load_runs(tmp_path)[0]["points"] == 0.75


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(web, "RECORDINGS", tmp_path)
    _write_log(tmp_path)
    (tmp_path / "abc_resposta_1.webm").write_bytes(b"audio")
    return TestClient(web.create_app(FakeEngine()))


def test_review_endpoint_saves_and_rejects_bad_label(client: TestClient) -> None:
    ok = client.post(
        "/api/review", data={"session": "abc", "step": "1", "label": "certo"}
    )
    assert ok.status_code == 200
    bad = client.post(
        "/api/review", data={"session": "abc", "step": "1", "label": "talvez"}
    )
    assert bad.status_code == 422
    assert client.get("/api/runs").json()[0]["points"] == 1.0


def test_empty_label_removes_the_review(client: TestClient) -> None:
    review = {"session": "abc", "step": "1"}
    client.post("/api/review", data={**review, "label": "certo"})
    removed = client.post("/api/review", data={**review, "label": ""})
    assert removed.status_code == 200
    first = client.get("/api/runs").json()[0]["answers"][0]
    assert first["review"] is None  # volta a valer o veredito da Laya
    assert client.get("/api/runs").json()[0]["points"] == 0.5


def test_audio_only_serves_names_the_server_creates(client: TestClient) -> None:
    assert client.get("/api/audio/abc_resposta_1.webm").status_code == 200
    assert client.get("/api/audio/registro.jsonl").status_code == 404
    assert client.get("/api/audio/..%2Fpyproject.toml").status_code == 404


def test_teacher_page_is_served(client: TestClient) -> None:
    assert "professor" in client.get("/professor").text
