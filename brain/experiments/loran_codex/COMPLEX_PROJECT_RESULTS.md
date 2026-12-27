# Resultado prático — Sala de experimentos

> Estudo exploratório de um projeto real de frontend. `Loran v2` identifica o
> checkpoint usado na rodada, não uma versão do produto. Como os braços não
> concluíram entregas comparáveis, este estudo mede limites de execução/custo e
> não pode justificar promoção ou regressão do modelo.

## Resumo

**Não foi demonstrado ganho de qualidade do Loran.** Nenhum dos três braços
terminou a ferramenta antes do limite de 480 segundos por turno. O braço puro
parou em 8 min; Loran parou depois de 16 min e duas chamadas; o controle fixo
parou depois de 15 min e duas chamadas. Os dois braços em etapas produziram
plano e esqueletos de tela, mas não chegaram ao terceiro papel de revisão. O
puro deixou HTML e um módulo de contrato, mas também não integrou a tela.

Esta rodada é um resultado exploratório sobre **conclusão e custo sob o limite
configurado**, não uma comparação válida de telas finalizadas. Não há nota
total nem vencedor. O segundo replicado foi parado depois que todos os três
casos do primeiro bloco excederam o limite.

## Protocolo executado

- Projeto: adicionar ao frontend do AIvyn uma Sala de experimentos para avaliar
  o risco de identificadores inventados, com três perspectivas dentro de uma
  resposta do modelo.
- Braços: Codex puro em um turno; Loran v2 escolhendo `defensive_validation`
  antes de três turnos especializados; controle com os mesmos três turnos,
  sem chamar o roteador neural.
- Os três primeiros builds receberam snapshots separados e a mesma solicitação
  de projeto. A ordem foi controle fixo, Loran e puro.
- Timeout configurado: 480 s por turno; MXC passou no preflight de todas as
  chamadas registradas. GPT-6 Luna e esforço `max` foram solicitados, mas o
  fluxo de eventos não informou os valores efetivos.
- Foram usados cinco turnos Codex no estudo e um turno curto de calibração da
  telemetria. O ONNX foi carregado uma vez para rotear a tarefa; nenhum peso foi
  treinado ou atualizado nesta rodada.

## Medidas observadas

| Braço | Turnos salvos | Tempo de CLI somado | Resultado | Tokens observados |
|---|---:|---:|---|---|
| Solucionistas fixos | 2 | 910,0 s | arquitetura concluída; implementação em timeout | 409.803 entrada, 350.950 em cache e 21.428 saída na primeira fase; uso da fase interrompida indisponível |
| Loran | 2 | 959,8 s | arquitetura concluída; implementação em timeout | 632.717 entrada, 583.578 em cache e 24.756 saída na primeira fase; uso da fase interrompida indisponível |
| Puro | 1 | 480,2 s | timeout durante a construção | uso indisponível |

Os tempos de parede registrados pelo gateway foram 910,624 s, 960,390 s e
480,406 s, respectivamente. A diferença pequena para o tempo de CLI é o
preflight e a preparação do processo. Os eventos de ferramenta somaram:

| Braço | Comandos iniciados | Alterações de arquivo | Intervalos silenciosos ≥ 2 s | Maior intervalo observado |
|---|---:|---:|---:|---:|
| Solucionistas fixos | 18 | 3 | 26 | 183,265 s |
| Loran | 33 | 4 | 32 | 167,110 s |
| Puro | 6 | 3 | 14 | 173,172 s |

Um intervalo silencioso é o tempo entre eventos entregues pela CLI. Não mede
raciocínio privado. As chamadas que terminaram em timeout não incluíram
contagem final de tokens, então os totais por braço são desconhecidos. As
mensagens capturadas desses turnos são atualizações de progresso, não respostas
finais para pontuar.

O roteador v2 escolheu `defensive_validation`, com vantagem calculada de
0,07645 e custo local medido de 22 ms. A entrada estava fora da faixa observada
nos pares salvos do treino: 324 referências de código e zero testes, contra no
máximo 37 referências e 22 testes. O estado da tarefa é de frontend e produto;
o checkpoint foi treinado em outro domínio. O resultado não valida o roteador
para coordenação de especialistas.

## Entregas parciais

- **Controle fixo:** plano, página HTML e folha CSS própria. A página aponta
  para um módulo `solver-lab.mjs` ausente. Não há documentação nem integração
  de formulário.
- **Loran:** plano, HTML e `core.js` com contrato mais detalhado para evidências,
  pressupostos, conflitos e gates. O HTML aponta para `app.js` e CSS ausentes.
  A fase adversarial não executou.
- **Puro:** HTML, entrada de navegação e `contract.mjs` com construtor de
  requisição e validação de resposta. O HTML aponta para `solver-lab.js` e CSS
  ausentes; o módulo de contrato não está conectado à página.

As alterações dos três builds ficaram dentro do escopo de arquivos permitido.
Nenhum build incluiu a documentação pedida, uma chamada funcional à API, teste
de fluxo completo ou mensagem final conclusiva. A inspeção estática sugere
mais estrutura de evidência no código de Loran e mais base visual no controle
fixo, mas os arquivos não renderizam uma experiência completa. A página do
puro também não pode ser comparada visualmente sem CSS e JavaScript ligados.

## Limites e falhas do estudo

1. O limite de 480 s cortou as três execuções. Isso prova que o arranjo não
   concluiu o projeto dentro desse orçamento; não prova que o modelo nunca
   concluiria com mais tempo.
2. O checkpoint recebeu uma tarefa fora da faixa de treino. A decisão foi
   registrada, mas sua adequação não foi validada.
3. Houve duas falhas no agregador depois de chamadas salvas: uma importação
   ausente de `Counter` e uma referência antiga após refatoração. Os registros
   foram reconstruídos dos `result.json` existentes sem repetir chamadas. Os
   desvios estão anotados no `report.json`.
4. O fixture local usa um esquema de resposta diferente dos dois esquemas
   escritos pelos builds parciais. Portanto, não serve como evidência de
   compatibilidade para esses artefatos.
5. O navegador local não estava disponível nesta sessão. Não foram capturadas
   telas em 1440 px ou 390 px e a avaliação visual do rubric ficou bloqueada.
6. O modelo e esforço efetivos não apareceram nos eventos; só os argumentos
   solicitados à CLI foram verificados.

## Conclusão operacional

Nesta tarefa, a ponte de Loran escolheu uma estratégia que dispara mais
turnos, mas os dados não mostram que ela melhorou conclusão ou qualidade. O
braço puro também não concluiu, então não há evidência de superioridade do puro
sob este mesmo limite. O gargalo observado é a combinação de tarefa ampla,
contexto caro e limite por turno curto para a quantidade de trabalho; adicionar
fases aumentou a duração total sem entregar uma tela pronta nesta rodada.

O próximo experimento deve reduzir o escopo para uma tela completa com contrato
único de resposta, fornecer o contrato do fixture no workspace, definir um
limite de recursos total e de turno antes da execução e comparar artefatos que
tenham passado pelo mesmo conjunto de verificações. Até isso acontecer, não há
ganho real comprovado de Loran neste tipo de projeto.
