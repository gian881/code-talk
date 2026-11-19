# roadmap · Code Talk

> o que vem depois do protótipo do sem2. ordem ainda não decidida.

## UI de rotulagem (ideia do aluno, 17/11)

- a IA gera perguntas, respostas de aluno e a classificação proposta;
- o aluno marca a classificação como certa ou corrige;
- talvez uma escala para "parcial" (parcial mais certo vs. mais errado; ex.: #8
  abaixo do #11 no teste de 17/11). a Laya tem o tipo `score`, com níveis em
  ordem, além do `choice`.
- o que sai daí vira dado rotulado para o fine-tuning, com uma parte guardada
  só para teste.

## juiz (Laya)

- fine-tuning com respostas rotuladas; curva de aprendizado (50, 100, 200, 400
  exemplos) para achar quantos bastam.
- teste de 17/11, sem fine-tuning: 3 de 12 certos; chaves em pt e em en deram
  igual; 5 dos 9 erros não foram para o professor (ex.: resposta completa
  julgada "errado" com 93% de confiança).

## trecho → conceito

- teste de 17/11 no backend do quitto (30 funções), sem fine-tuning: a Laya
  marcou quase todos os 12 tópicos em quase todas as funções (inútil assim); as
  regras na árvore acertaram a maior parte, mas deram um falso positivo
  (`normalize` chama `unicodedata.normalize` e foi marcada como recursão).

## cliente web pelo celular (ideia de 17/11)

- página web mobile-first: o aluno grava no celular, envia, e o resultado
  aparece no celular. começo do cliente do flx (web primeiro, Android depois).
- acesso de fora de casa pelo Tailscale (rede privada só entre os aparelhos do
  aluno); não expor a página na internet aberta.
- até lá, a demo usa o Google Drive: grava no celular, salva na pasta
  sincronizada, roda o comando pelo remote desktop.

## seguimento quando a resposta está completa (18/11)

- limite do prompt v2: quem acerta tudo recebe uma pergunta repetida (o modelo
  inventa um buraco e pergunta de novo sobre a pilha).
- v3 (regra "se completa, vá além" com exemplo) e v4 (linha "Faltou: ... ou
  NADA") pioraram com o Qwen3-4B instruct: copia o exemplo, nunca diz NADA e
  erra o alvo nas parciais. voltou o v2.
- conserto previsto: o veredito da Laya escolhe o caminho (certo → pergunta que
  vai além; parcial/errado → o que faltou), depois do fine-tuning; ou um modelo
  maior.

## LLM como juiz, enquanto a Laya não tem fine-tuning (ideia de 18/11)

- testar depois do sem2: um LLM menor (só classifica, não gera pergunta) julgando
  certo, parcial ou errado nas 16 respostas já rotuladas (4 com voz real, 12
  sintéticas), contra a Laya (4 de 16).
- cuidados: tempo (segundos, contra 0,2 s da Laya); a confiança não vem pronta
  (extrair das probabilidades dos tokens e calibrar); o mesmo modelo julgar e
  fazer o seguimento pode enviesar.
- as 16 respostas rotuladas estão em experiments/labeled_answers.json (as 12
  sintéticas foram recriadas da conversa de 17/11, depois que o /tmp foi apagado).

## app web: feedback de UI/UX e sinais para o professor (18/11)

- [ ] syntax highlight no código (Pygments no servidor ou Prism.js local; a decidir)
- [ ] botão de gravar fixo embaixo da tela, como a caixa de mensagem do WhatsApp
- [ ] gravar → ouvir → descartar ou enviar, como no WhatsApp
- [ ] sinais para o professor, mostrados também ao aluno (transparência):
      regravações, tempo até começar a gravar, saiu da página durante a
      resposta, arquivo enviado em vez de gravado ao vivo, pausa longa na fala
      (alerta acima de um limite configurável, a calibrar no piloto)
- decisão: áudios descartados não são guardados; vão só o número de
  regravações e o áudio enviado no final (LGPD: o mínimo necessário).
- nenhum sinal prova cola: servem para o professor olhar com atenção, não para
  dar nota.

## página do professor (ideia de 18/11)

- uma página só para o professor, com todas as runs, lida de
  recordings/registro.jsonl: texto ouvido, áudio, veredito, confiança, sinais e
  alertas; ele confirma ou corrige o veredito (vira dado para o fine-tuning).
- [x] feita em 18/11 (/professor): runs por sessão, áudio, veredito, sinais,
      alertas e revisão (recordings/revisoes.jsonl, sem apagar o da Laya).
- [ ] login de professor: hoje qualquer aparelho no Tailscale abre /professor.
- [ ] junto com o login: botão para baixar o registro (CSV, com as revisões
      aplicadas). Só com login, porque tem dados dos alunos (LGPD).

## palavras-chave do Whisper geradas por LLM (ideia de 18/11)

- hoje a lista é fixa, escrita à mão para a pergunta do fatorial
  (`question.py`): "condição de parada" repetida, "chama ela mesma",
  "RecursionError", "caso base".
- no sistema completo cada pergunta tem um conceito: um LLM sugere os termos a
  partir do trecho de código, da pergunta e da resposta esperada.
- cuidados medidos em 18/11, nos 4 áudios de teste: termo repetido pesa mais
  ("condição de parada" só corrigiu repetido); não pôr negação na dica ("não
  tem …" pode virar o sentido do que o aluno disse); conferir que as respostas
  erradas continuam erradas depois da dica.

## feedback para o aluno no fim (ideia de 18/11)

- hoje, ao terminar as 2 respostas, o aluno vê só a nota provisória (ex.: "0,5
  de 1"); não recebe nenhum retorno sobre o que acertou ou o que faltou.
- [ ] no fim, um feedback curto: o que ficou bom, o que faltou (ex.: "faltou
      citar o RecursionError") e onde estudar; só depois da revisão do
      professor, ou marcado como provisório enquanto ela não vem.
