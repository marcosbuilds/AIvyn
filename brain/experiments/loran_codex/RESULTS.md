# Primeiro diagnóstico do Loran com Codex

> `v1` e `v2` neste histórico são rótulos de checkpoints/rodadas, não versões de
> produto. O documento preserva a evidência e as falhas daquele estudo; a
> primeira identificação de trabalho do modelo é `0.0-alpha.1` conforme B41.

**Histórico da primeira tentativa.** A rodada seguinte resolveu o bloqueio do
sandbox, executou o comparativo e treinou dois modelos experimentais.
Veja os [resultados com MXC](MXC_RESULTS.md).

Data: 26/12/2026. **Não foi comprovado ganho do Loran. Nenhum peso novo foi
treinado. A comparação prática não chegou a executar uma tarefa pelo agente.**

## Descoberta que muda a decisão

O checkpoint v1 existe e executa. Porém, ao oferecer duas estratégias com a mesma
capacidade `repo.change`, ambas viram exatamente o mesmo vetor de entrada. O
ONNX retornou `-2.4147984981536865` para cada alternativa. A implementação
seleciona o primeiro candidato em caso de empate.

Uma ablação com o ONNX real confirmou:

| Ordem dos candidatos | Escolha |
|---|---|
| `minimal_patch`, `test_first` | `minimal_patch` |
| `test_first`, `minimal_patch` | `test_first` |

Isso identifica um problema de representação, não falta de épocas de treino.
Com entradas iguais, este scorer determinístico não pode aprender a distinguir
as estratégias. Mais treinamento v1 não resolve essa limitação. O encoder v2 já
representa a classe de estratégia e passou a verificação de que os dois vetores
diferem, mas ainda não há checkpoint v2 com evidência prática elegível.

Artefatos observados: `local/runtime/brain-loran/codex-smoke/legacy-policy-diagnostic.json`
e `order-ablation.json`. Checkpoint:
`0b646d094fe663123521860f454444b843289ed1b2c5cf684a8c0e025eb58034`.

## O que foi implementado

- `../codex_gateway/gateway.py`: executor CLI com modelo solicitado
  `gpt-6-luna`, esforço `max`, sandbox de escrita, sem subagentes, plugins,
  memórias ou pesquisa web. Não altera a configuração global. Erros, timeout e
  uso desconhecido permanecem explícitos; logs são allowlisted, sem reasoning,
  stdout/stderr brutos ou corpos de erro. O timeout encerra o processo e seus
  descendentes. A pré-checagem do sandbox ocorre antes da chamada de modelo.
- `run.py`: snapshots separados, hashes de fontes/testes/prompts/CLI/pesos,
  ordem aleatória pré-registrada, detecção de edições fora do escopo, recibos,
  patches e comparação descritiva pareada entre os três braços. Só declara
  matriz completa quando todas as células esperadas aparecem exatamente uma vez.
- `tasks.py`: três trabalhos de manutenção sobre arquivos atuais, sem defeitos
  injetados, avaliados por testes originais e regressões em Docker sem rede.
  Os testes do agente não substituem o grader preservado pelo host.
- `brain/README.md`: corrigida a informação obsoleta de que nenhum peso existia.

O runtime canônico `braincore/`, backend, frontend, checkpoints anteriores e
defaults do treinador v2 não foram alterados. Não houve deploy ou integração de
Loran em produção.

## Qualificação dos graders

| Família real | Testes originais passando | Regressões passando antes da correção | Controle de referência |
|---|---:|---:|---:|
| Identidade de evidência de estilo | 8/8 | 2/6 | 14/14 |
| Integridade de embeddings do grafo | 13/13 | 2/11 | 24/24 |
| Consistência de agregados da política | 5/5 | 3/5 | 10/10 |

As referências passaram **48/48 casos de teste** e o código original falhou nos
defeitos-alvo, preservando **26/26 testes originais**. As contagens são casos
`unittest`, com subcasos agrupados no caso pai. A referência é um controle escrito
pelo implementador para qualificar o grader; **não é saída de LLM, comparação
Loran, dado de treino ou prova de produtividade**. Ela não entra nos snapshots
entregues aos agentes.

Foi corrigido durante a qualificação um erro no reaproveitamento do TestLoader
entre as duas suítes e a contagem de falhas em subcasos. Os testes de referência
foram então repetidos com sucesso. Esses ajustes ocorreram antes da matriz final.

## Execução observada e bloqueios

1. O smoke de texto pelo CLI aceitou `gpt-6-luna`/`max` e retornou `READY`:
   5.688 ms, 14.502 tokens de entrada e 5 de saída. O stream não atesta
   separadamente a rota de modelo/effort efetiva; os metadados são **solicitados**.
2. As três sessões do time interromperam o trabalho com a mensagem
   `Your workspace is out of credits`. Pesquisa e críticas já tinham sido
   entregues; a implementação delegada ficou incompleta. O coordenador terminou
   localmente o código e os testes. A revisão independente do diff final não
   ocorreu; não confundir a revisão do desenho com validação independente final.
3. Um smoke de escrita terminou com status CLI `completed`, mas **não criou**
   `probe.txt`. Consumiu 21.027 tokens de entrada e 371 de saída, em 12 s. Isso
   demonstrou por que terminar o turno não significa concluir a tarefa.
4. A sonda direta do sandbox retornou exit code 1:
   `app runtime provisioning service is unavailable; refusing helper fallback`.
   O gateway agora bloqueia antes de chamar o modelo quando essa pré-condição
   falha. Nenhuma permissão foi ampliada para contornar o bloqueio.
5. A matriz `20261226-pilot-02` foi congelada para **18 células**:
   3 famílias × 2 repetições × `direct`, `fixed_test_first`, `loran_v1`.
   O primeiro despacho parou com `sandbox_runtime_provisioning_unavailable`.
   **Zero chamadas de modelo na matriz, zero pares avaliáveis e nenhuma nota de
   qualidade atribuída ao bloqueio.** Os checks do snapshot sem edição são
   diagnóstico do artefato inicial, não desempenho de um agente.

O diretório anterior `20261226-pilot-01` foi preservado: havia um erro de relatório
ao tratar `policy=None`. Seu registro bloqueado foi recuperado sem reexecutar a
célula e marcado como inválido. O bug recebeu regressão; a nova matriz foi
pré-registrada separadamente. Não foram preenchidas células seletivamente.

Protocolo final e estado:

- `local/runtime/brain-loran/codex-study/20261226-pilot-02/protocol.json`
- `local/runtime/brain-loran/codex-study/20261226-pilot-02/report.json`
- `local/runtime/brain-loran/codex-study/20261226-pilot-02/runs/run-001/execution/result.json`

## Decisão e próximo experimento útil

**Não continuar treinando v1 como se fosse coordenador de estratégias.** Há um
caminho testável para v2, mas ainda não evidência para promovê-lo:

1. Recuperar créditos para o time e o serviço de provisionamento do sandbox.
   Primeiro exigir o smoke real de leitura/escrita, não só uma resposta de texto.
2. Rodar uma nova coleta contrafactual pré-registrada em diretório novo. Uma
   matriz interrompida não é retomada preenchendo apenas as células ausentes.
3. Medir se estratégias diferentes têm utilidade diferente em estados
   observáveis. Se uma regra fixa vence em todos os contextos, usar a regra.
   Se o melhor candidato por tarefa não melhora sobre a regra, não existe sinal
   de seleção útil para os pesos aprenderem nesse domínio.
4. Onde houver discordância repetível, ampliar famílias/linhagens distintas,
   reservar treino/validação/teste antes de ajustar e colher outcomes próprios de
   cada alternativa. Um ganho num único par pode ser variância do GPT.
5. Só então treinar uma política que represente estratégia e, se necessário,
   preveja sucesso e recursos separadamente. Calibrar seleção/abstenção na
   validação e congelar antes do teste. Comparar com regra fixa, controle
   aleatório e agente direto, medindo o custo completo da seleção.

A hipótese mais específica é aprender **quando uma verificação ou revisão extra
compensa seu custo**, em vez de maximizar o número de papéis. Isso continua sendo
hipótese. [BEST-Route](https://proceedings.mlr.press/v267/ding25d.html) motiva medir
roteamento e recursos conjuntamente; [Smit et al.](https://proceedings.mlr.press/v235/smit24a.html)
mostram que debate multiagente não vence de forma confiável sem ajuste. Nenhum
desses resultados prova utilidade do Loran.

O conjunto atual permanece inelegível para treino e sem split confirmatório.
Os requisitos existentes de cinco famílias e 100 decisões por split não foram
reduzidos. Mesmo atingir esses pisos não demonstraria poder estatístico nem 4×.

## Reprodução

Verificação final executada no ambiente do projeto, a partir de `brain/`:

- `..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v`:
  **262 passaram**, 22,318 s, exit code 0.
- `..\backend\.venv\Scripts\python.exe -m unittest discover -s experiments\baselines\v04\tests -v`:
  **38 passaram**, 0,082 s, exit code 0.
- `..\backend\.venv\Scripts\python.exe -m pytest -q`:
  **456 passed, 1 skipped**, 116,49 s, exit code 0. O motivo do skip não é
  detalhado pela saída `-q` capturada; não foi contado como aprovação.
- Checagem final do diff e whitespace: sem erro. Nenhuma alteração em
  `braincore/` ou nos arquivos anteriores de `loran_model/`.

Log completo: `local/brain-loran-codex-full-tests-20261226.log`. Uma primeira
coleta da suíte detectou colisão de nome com o `test_run.py` preexistente; o teste
novo foi renomeado para `test_study.py` e a suíte completa foi repetida. Esses
resultados validam software e graders, não ganho de qualidade do Loran.

Comandos a partir de `brain/`, usando o ambiente do projeto:

```powershell
..\backend\.venv\Scripts\python.exe -m pytest -q experiments/codex_gateway experiments/loran_codex
..\backend\.venv\Scripts\python.exe -m experiments.loran_codex.run inspect-policy
```

Após restabelecer a capacidade, usar um **novo** caminho sob
`local/runtime/brain-loran/codex-study/`:

```powershell
..\backend\.venv\Scripts\python.exe -m experiments.loran_codex.run prepare --output "D:\projetos\Its AIvyn\local\runtime\brain-loran\codex-study\nova-coleta" --repetitions 2 --timeout-seconds 480
..\backend\.venv\Scripts\python.exe -m experiments.loran_codex.run execute --output "D:\projetos\Its AIvyn\local\runtime\brain-loran\codex-study\nova-coleta"
```

Permissões de leitura contra um agente malicioso não foram provadas; os graders
ficam fora do contexto e somente a cópia de código entra no Docker. A CLI não
expõe teto de tokens/cobrança nesta interface: o limite comum é de tempo do
processo; uso efetivo é medido, não igualado artificialmente.
