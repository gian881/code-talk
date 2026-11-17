# prova do meu código · protótipo

Protótipo do sem2 (AI4Good, UFRPE). O aluno responde **falando** a uma pergunta
sobre o próprio código; tudo roda **local**, na CPU:

```
áudio da resposta → Whisper (voz → texto) → Laya (certo, parcial ou errado)
                                              └─ confiança baixa → professor revisa
```

Ainda não tem: LLM gerando a pergunta (ela é fixa, em `question.py`), pergunta
de seguimento e grafo de conceitos.

## rodar

```sh
uv run prova-do-meu-codigo resposta.wav [outra.m4a ...] [--whisper base]
```

Na primeira vez, baixa o Whisper small (~460 MB) e a Laya multilíngue (~650 MB).

## arquivos

| arquivo                                    | o que faz                                                   |
| ------------------------------------------ | ----------------------------------------------------------- |
| `src/prova_do_meu_codigo/__init__.py`      | o programa: lê os áudios, chama os modelos, mede o custo    |
| `src/prova_do_meu_codigo/question.py`      | a pergunta fixa da demo (fatorial) e a resposta esperada    |
| `src/prova_do_meu_codigo/audio.py`         | lê qualquer áudio e converte para o formato do Whisper      |
| `src/prova_do_meu_codigo/transcription.py` | o Whisper: fala → texto                                     |
| `src/prova_do_meu_codigo/judge.py`         | a Laya: texto → certo, parcial ou errado, com confiança     |
| `tests/`                                   | testes que rodam sem modelo nem microfone (`uv run pytest`) |
