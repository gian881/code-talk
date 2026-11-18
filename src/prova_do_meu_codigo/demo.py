# Modo demo: espera os áudios do celular aparecerem na pasta do Drive e roda o fluxo.
"""O aluno grava no celular e salva no Drive como NN_resposta_1.m4a e
NN_resposta_2.m4a; o programa espera cada arquivo terminar de sincronizar.
NN é o número da demo: o próximo livre na pasta, ou o que for passado.
"""

import re
import time
from pathlib import Path

# pasta do Google Drive no Windows (C:\Drive\prova-do-meu-codigo), vista do WSL
DEMO_DIR = Path("/mnt/c/Drive/prova-do-meu-codigo")
NAME = re.compile(r"^(\d+)_resposta_\d+\.m4a$")


def answer_path(folder: Path, demo: int, answer: int) -> Path:
    return folder / f"{demo:02d}_resposta_{answer}.m4a"


def next_demo_number(folder: Path) -> int:
    """O próximo número livre: um a mais que o maior NN_ já usado na pasta."""
    used = [NAME.match(p.name) for p in folder.glob("*_resposta_*.m4a")]
    numbers = [int(m.group(1)) for m in used if m]
    return max(numbers, default=0) + 1


def wait_for_file(path: Path, interval: float = 1.0, stable_checks: int = 2) -> None:
    """Espera o arquivo existir e o tamanho parar de mudar.

    O Drive escreve o arquivo aos poucos; ler antes do fim daria um áudio cortado.
    """
    print(f"\n⏳ esperando {path.name} em {path.parent} ...", flush=True)
    last_size = -1
    unchanged = 0
    while unchanged < stable_checks:
        time.sleep(interval)
        size = path.stat().st_size if path.exists() else -1
        same = size > 0 and size == last_size
        unchanged = unchanged + 1 if same else 0
        last_size = size
