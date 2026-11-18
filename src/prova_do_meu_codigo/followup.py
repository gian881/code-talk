# Pergunta de seguimento: o LLM local lê a resposta do aluno e pergunta o que faltou.
"""O seguimento depende da resposta, não do veredito (decisão do flx § 1): assim
o professor pode julgar depois sem travar o aluno.
"""

import ollama

from .question import Question

# qwen3:8b fez perguntas melhores que o 4B instruct e o Gemma 4 E4B, com tempo
# parecido, mas usa ~5,9 GB (experiments/compare_4b_8b.json, 18/11)
DEFAULT_MODEL = "qwen3:8b"

# prompt v2, o do tec § 3. limite conhecido: quem acerta tudo recebe uma pergunta
# repetida; v3 e v4 (18/11) tentaram tratar isso e pioraram (ver ROADMAP.md)
INSTRUCTIONS = (
    "Compare a resposta do aluno com a resposta esperada. Identifique UMA ideia da "
    "resposta esperada que o aluno não mencionou ou deixou vaga. Faça UMA pergunta "
    "curta, em português, que leve o aluno a explicar essa ideia, sem entregar a "
    "resposta. Não faça perguntas sobre situações que não aconteceriam nesse código.\n\n"
    "Responda só com a pergunta."
)


def build_prompt(question: Question, student_answer: str) -> str:
    """Monta o texto que o LLM recebe: trecho, pergunta, gabarito e resposta."""
    parts = [
        "Você é monitor de Introdução à Programação em Python.",
        f"Trecho do aluno:\n{question.snippet}",
        f"Pergunta feita: {question.text}",
        f"Resposta esperada: {question.expected_answer}",
        f'Resposta falada do aluno: "{student_answer}"',
        INSTRUCTIONS,
    ]
    return "\n\n".join(parts)


class FollowUpGenerator:
    """Gera o seguimento com um LLM rodando no Ollama local."""

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self._model = model

    def warm_up(self) -> None:
        # carrega o modelo na memória antes da demo e o mantém lá por 30 min
        ollama.generate(model=self._model, prompt="", keep_alive="30m")

    def generate(self, question: Question, student_answer: str) -> str:
        prompt = build_prompt(question, student_answer)
        messages = [{"role": "user", "content": prompt}]
        # temperature 0,3: com 5 rodadas, só 0 e 0,1 repetem sempre a mesma frase; 0,3
        # varia a frase, mas mirou o alvo em 5/5 (experiments/compare_temperatures_5runs.json)
        options = {"temperature": 0.3}
        # o 8B é híbrido: think=False desliga o "pensar em voz alta" (minutos na CPU)
        response = ollama.chat(
            model=self._model,
            messages=messages,
            options=options,
            think=False,
            keep_alive="30m",
        )
        content = response.message.content or ""
        return content.strip()
