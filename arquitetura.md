# arquitetura · prova do meu código

> fluxograma do gesto do aluno até o retorno. a tabela com o porquê de cada
> passo está em `papers/ai4good/va2/flx.md` § 1.
> formas: cápsula = pessoa · retângulo = regra · hexágono = IA.

```mermaid
flowchart TD
    p1([1 · aluno entrega o código da lista])
    p2[2 · código quebrado em trechos · ast]
    p3[3 · trecho ligado a conceitos do grafo · regras]
    p4[4 · grafo escolhe trecho e conceito · 2x por semana, dia de aula]
    p5{{5 · LLM gera pergunta e resposta esperada}}
    p6[6 · servidor envia a pergunta para o app]
    p7([7 · aluno responde com áudio])
    p8{{8 · Whisper: áudio → texto}}
    p9{{9 · Laya julga certo, parcial ou errado}}
    p10([10 · professor ouve o áudio e lê o texto, e julga depois])
    p11{{11 · LLM lê a resposta e pergunta o que ficou vago}}
    p12[12 · seguimento enviado para o app]
    p13([13 · aluno envia outro áudio])
    p14{{14 · Whisper + Laya julgam de novo}}
    p15[15 · feedback: o que estudar · notificação se veio do professor]
    p16[16 · grafo atualizado e pontos: certo 1, parcial 0,5, errado 0]
    p17{{17 · simulado: perguntas guardadas; LLM gera se faltar}}

    p1 --> p2 --> p3 --> p4 --> p5 --> p6 --> p7 --> p8 --> p9
    p9 -- confiança baixa --> p10
    p9 --> p11 --> p12 --> p13 --> p14
    p14 -- confiança baixa --> p10
    p14 --> p15 --> p16
    p10 -. veredito final .-> p15
    p16 -- próxima semana --> p4
    p16 -- semana da prova --> p17
```
