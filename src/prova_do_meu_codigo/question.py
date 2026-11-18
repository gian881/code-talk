# A pergunta da demo: trecho do código do aluno, pergunta e resposta esperada.
"""No sistema completo, o LLM gera a pergunta a partir da entrega do aluno.

No protótipo, a pergunta é fixa, para testar só a voz e o juiz.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    """Uma pergunta sobre um trecho do código do próprio aluno."""

    concept: str
    snippet: str
    text: str
    expected_answer: str
    # termos do conceito que o Whisper deve reconhecer (vazio: sem dica)
    hotwords: str = ""


FACTORIAL = Question(
    concept="Função Recursiva · caso base",
    snippet=(
        "def fatorial(n):\n"
        "    if n == 0:\n"
        "        return 1\n"
        "    return n * fatorial(n - 1)"
    ),
    text=(
        "Na sua entrega 3, linha 12: `if n == 0: return 1`. "
        "O que acontece se essa linha sumir?"
    ),
    expected_answer=(
        "A função se chama para sempre, porque não tem caso base: n fica negativo "
        "e nunca chega a zero. Cada chamada ocupa espaço na pilha de chamadas até "
        "estourar, e o Python lança RecursionError."
    ),
    # "condição de parada" repetida pesa mais (sem isso: "acontecendo parada");
    # sem "não tem" na dica, para não puxar uma negação que o aluno não disse
    hotwords=(
        "condição de parada, condição de parada, chama ela mesma, "
        "RecursionError, caso base, pilha de chamadas, stack overflow"
    ),
)
