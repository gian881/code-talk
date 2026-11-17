from ollama import chat

messages = [
  {
    'role': 'user',
    'content': (
      'Você é monitor de Introdução à Programação em Python.\n\n'
      'Trecho do aluno:\n'
      'def fatorial(n):\n'
      '    if n == 0:\n'
      '        return 1\n'
      '    return n * fatorial(n - 1)\n\n'
      'Pergunta feita: O que acontece se a linha `if n == 0: return 1` for removida?\n'
      'Resposta esperada: A função se chama para sempre, porque não tem caso base: '
      'n fica negativo e nunca para. Cada chamada ocupa a pilha de chamadas até '
      'estourar, e o Python lança RecursionError.\n'
      'Resposta falada do aluno: "A função ia continuar chamando a si mesma com '
      'valor a menos, para sempre, pois não tem condição de parada."\n\n'
      'Compare a resposta do aluno com a resposta esperada. Identifique UMA ideia da '
      'resposta esperada que o aluno não mencionou ou deixou vaga. Faça UMA pergunta '
      'curta, em português, que leve o aluno a explicar essa ideia, sem entregar a '
      'resposta. Não faça perguntas sobre situações que não aconteceriam nesse código.\n\n'
      'Responda só com a pergunta.'
    ),
  },
]

response = chat('qwen3:4b-instruct', messages=messages)
print(response['message']['content'])
