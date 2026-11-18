# Testa a escolha do número da demo e a espera pelo arquivo, sem modelos.

from pathlib import Path

from prova_do_meu_codigo.demo import answer_path, next_demo_number, wait_for_file


def test_first_demo_is_01(tmp_path: Path) -> None:
    assert next_demo_number(tmp_path) == 1
    assert answer_path(tmp_path, 1, 2).name == "01_resposta_2.m4a"


def test_next_demo_skips_used_numbers(tmp_path: Path) -> None:
    for name in ("01_resposta_1.m4a", "03_resposta_2.m4a", "outro.m4a"):
        (tmp_path / name).write_bytes(b"x")
    assert next_demo_number(tmp_path) == 4


def test_wait_returns_when_file_is_stable(tmp_path: Path) -> None:
    path = tmp_path / "01_resposta_1.m4a"
    path.write_bytes(b"audio")
    wait_for_file(path, interval=0.01)
    assert path.exists()
