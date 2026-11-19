# Testa o servidor web com um motor falso: sem modelos, sem microfone.

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prova_do_meu_codigo import web
from prova_do_meu_codigo.highlight import inline_code_html
from prova_do_meu_codigo.judge import Verdict
from prova_do_meu_codigo.question import Question
from prova_do_meu_codigo.transcription import NoSpeechError, Transcript


class FakeFollowUp:
    def generate(self, question: Question, student_answer: str) -> str:
        return "E a pilha de chamadas?"


class FakeEngine:
    """Responde 'parcial' na 1ª resposta e 'certo' na 2ª."""

    def __init__(self) -> None:
        self.follow_up = FakeFollowUp()
        self.calls = 0

    def answer(self, question: Question, path: Path) -> tuple[Verdict, Transcript]:
        if path.read_bytes() == b"silencio":
            raise NoSpeechError("nada")
        self.calls += 1
        label = "parcial" if self.calls == 1 else "certo"
        verdict = Verdict(label=label, probabilities={label: 0.9}, confidence=0.8)
        return verdict, Transcript(
            text=f"ouvi {path.name}", segments=[(0.0, 1.0)], duration=12.5
        )


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(web, "RECORDINGS", tmp_path)
    app = web.create_app(FakeEngine())
    return TestClient(app)


def test_question_endpoint(client: TestClient) -> None:
    body = client.get("/api/question").json()
    assert "if n == 0" in body["snippet"]


def test_verdict_first_then_follow_up_then_average(client: TestClient) -> None:
    files = {"audio": ("resposta.webm", b"fake audio", "audio/webm")}
    first = client.post(
        "/api/answer", files=files, data={"step": "1", "session": "abc"}
    )
    assert first.json()["label"] == "parcial"
    assert first.json()["points"] is None
    follow = client.post("/api/follow-up", data={"session": "abc"})
    assert follow.json()["follow_up"] == "E a pilha de chamadas?"
    second = client.post(
        "/api/answer", files=files, data={"step": "2", "session": "abc"}
    )
    assert second.json()["points"] == 0.75


def test_log_keeps_the_question_asked_in_each_step(
    client: TestClient, tmp_path: Path
) -> None:
    files = {"audio": ("resposta.webm", b"fake audio", "audio/webm")}
    client.post("/api/answer", files=files, data={"step": "1", "session": "q1"})
    client.post("/api/follow-up", data={"session": "q1"})
    client.post("/api/answer", files=files, data={"step": "2", "session": "q1"})
    log = (tmp_path / "registro.jsonl").read_text().splitlines()
    first, second = (json.loads(line) for line in log)
    assert "O que acontece se essa linha sumir?" in first["question"]
    assert second["question"] == "E a pilha de chamadas?"
    assert first["audio_seconds"] == 12.5


def test_follow_up_without_answer_is_404(client: TestClient) -> None:
    assert client.post("/api/follow-up", data={"session": "zzz"}).status_code == 404


def test_page_is_served(client: TestClient) -> None:
    assert "Gravar resposta" in client.get("/").text


def test_question_has_highlighted_code(client: TestClient) -> None:
    body = client.get("/api/question").json()
    assert "<span" in body["snippet_html"]
    assert ".code" in body["snippet_css"]


def test_no_speech_returns_422(client: TestClient) -> None:
    files = {"audio": ("resposta.webm", b"silencio", "audio/webm")}
    reply = client.post("/api/answer", files=files, data={"step": "1", "session": "x"})
    assert reply.status_code == 422


def test_inline_code_is_highlighted_and_text_is_escaped() -> None:
    out = inline_code_html("Se `n == 0` <b>sumir</b>?")
    assert '<code class="code inline">' in out
    assert "&lt;b&gt;" in out
    assert out.count("<code") == 1


def test_answer_returns_signals_and_writes_the_log(
    client: TestClient, tmp_path: Path
) -> None:
    files = {"audio": ("resposta.webm", b"fake audio", "audio/webm")}
    data = {
        "step": "1",
        "session": "s1",
        "rerecords": "2",
        "left_page": "1",
        "reaction_ms": "14000",
    }
    signals = client.post("/api/answer", files=files, data=data).json()["signals"]
    assert signals["rerecords"] == 2
    assert signals["reaction_seconds"] == 14.0
    assert signals["left_page"] == 1
    assert signals["alerts"] == []
    log = (tmp_path / "registro.jsonl").read_text()
    assert '"session": "s1"' in log


def test_shared_theme_files_are_served(client: TestClient) -> None:
    # as duas páginas usam o mesmo tema (claro/escuro), servido de static/
    css = client.get("/static/theme.css")
    assert css.status_code == 200
    assert "light-dark(" in css.text
    assert client.get("/static/theme.js").status_code == 200
    for page in ("/", "/professor"):
        assert 'href="static/theme.css"' in client.get(page).text
