# Arquivo histórico: Brain na arquitetura do AIvyn

> Snapshot de 24/12/2026 preservado para contexto. Os caminhos e descrições abaixo não representam a estrutura atual. Veja [a fronteira de integração vigente](../../architecture/brain-integration.md).

## Estado e fronteiras

O laboratório do Brain fica em `brain/` e o pacote Python atual é
`brain/vynbrain/`. Ele está em pesquisa local: não é importado pelo backend,
clientes, frontend ou artefatos de deploy. O backend continua dono do
histórico de conversa, autenticação, aprovação de dispositivos, roteamento de
modelo e permissões reais. Este documento não cria uma integração.

| Caminho | Função |
|---|---|
| `brain/vynbrain/` | Runtime local ativo: percepção, grafo, política, solucionista, agentes e adaptador de composição |
| `brain/runtime/` | Protótipo Rust inativo de laboratório, separado dos caminhos de produção |
| `brain/lab/` | Terminal experimental, Nemotron pelo cliente NVIDIA do backend, Chrome isolado, skills e inferência do cabeçote de atribuição MSC ONNX |
| `brain/experiments/baselines/v04/` | Código e testes da memória textual antiga, preservados para comparação |
| `brain/data/universal/vyn.json` | Fatos universais fechados de identidade e projeto |
| `brain/data/universal/behavior-v1.json` | Regras comportamentais universais versionadas, namespace separado do grafo de identidade |
| `local/brain/` ou `local/` | Artefatos de execução e bancos; nunca são fonte de deploy |
| `backend/integrations/memory/` | Store preexistente do backend; não foi migrado nem conectado ao Brain |

O antigo caminho `brain/brain/` era uma pasta de projeto chamada `brain/`
contendo um pacote Python também chamado `brain`. O runtime foi renomeado para
`vynbrain/`; o legado textual foi movido para `experiments/baselines/v04/`.
Agora cada diretório tem uma responsabilidade identificável.

`brain/runtime/` segue fora do caminho de produção. Os commits recentes
acrescentaram recuperação híbrida, episódios opcionais e um protótipo orientado
a eventos. Esse código de pesquisa não substitui `vynbrain/`.

## Fluxo local ativo

```text
mensagem atual
  -> parser local: conceitos, sinais temporários e candidatos tipados
  -> grafo pessoal: seleção limitada por owner, tempo, relação e orçamento
  -> memória universal de identidade + política universal comportamental
  -> SolutionPlan: evidências conhecidas, slots ausentes e checagens planejadas
  -> oito papéis Python: proteção, afeto, razão, skill, recalls, candidato, verificador
  -> pacote tipado + relatórios dos papéis
  -> (E29 opt-in) três especialistas NVIDIA com saídas fechadas
  -> adaptador do modelo leitor
```

O Brain seleciona antes do leitor. O histórico passado não é enviado como um
bloco textual nesse caminho. A mensagem atual acompanha o pacote até o leitor
porque é o pedido que deve ser respondido. O grafo persiste IDs, relações,
estados, validade, confiança e referências opacas; não guarda a frase da
conversa. O encoder local é somente um componente perceptivo, não um gerador.

O `SolutionPlan` é um resumo estruturado, não cadeia de pensamento. Ele pode
suprimir slot conhecido ou já perguntado e expõe no máximo um ID de slot
essencial ausente; o compositor ainda formula a pergunta. As checagens listadas
são planejadas, não prova de execução. O ledger precisa vir de um chamador
confiável e não é extraído semanticamente de toda a prosa. O reaproveitamento
de autorização exige dono, ação, recurso e finalidade idênticos e validade
atual. Aprovação do PC para dispositivo novo não é reutilizável pelo
solucionista.

Os oito papéis locais são funções Python determinísticas, não oito LLMs. Seus
relatórios estruturados são inseridos no contexto do compositor. No E29 há um
caminho laboratorial opt-in de três chamadas sequenciais: Decision 8B seleciona
entre skills já ativadas localmente; Lightning 30B revisa o plano e critica
evidências; Vyn continua no cliente NVIDIA existente com Nemotron 3 Ultra.
As chaves do time de agentes e de Vyn são separadas. O caminho não grava
memória, não autoriza ferramentas e não está conectado ao backend.

No E25, dois subagentes Codex reais revisaram escopo/evidência e houve composição manual
com seus relatórios; isso não criou integração persistente de agentes no
runtime. O verificador
confere namespaces e allowlist de fatos universais; ainda não confere
semanticamente cada afirmação factual da resposta.

`BrainModelAdapter.complete()` não aceita evidência substituta: envia o
`PreparedTurn` que o gate criou. O braço de histórico integral é montado apenas
no runner sintético E20. A verificação de gate/equipe é contrato de API no
mesmo processo Python, não isolamento contra código hostil nesse processo.

## Memórias e política

O grafo universal de identidade contém somente a apresentação `Vyn` e a
atuação no projeto `AIvyn`, em banco separado e congelado. O manifesto de
comportamento tem outra função: apresenta regras universais de resposta com
versão e IDs de fonte; não amplia fatos de identidade e não aceita conteúdo de
usuário como regra. A análise das cinco Wikipédias e estudos empíricos está em
[`brain/docs/research/behavior-policy-review.md`](https://github.com/marcosbuilds/brain/blob/main/docs/research/behavior-policy-review.md).

Memória factual pessoal continua isolada por proprietário e sujeita a
confirmação. Uma exceção experimental estreita aprende apenas estilo de
resposta (concisão/detalhe) após três mensagens de correção distintas e
consistentes. Salva valores, IDs, hashes e tempos, sem prosa. Não infere
personalidade psicológica nem treina pesos. A política ainda não foi avaliada
em corpus independente.

O módulo temporal mantém dados de agenda/diário em um repositório de fonte
separado, com revisão, autorização, validade e confirmação; não é lido pelo
`BrainGate` nem incluído automaticamente no pacote. O histórico da conversa e
`OrbitMemoryStore` do backend permanecem intactos e fora desta revisão.

## O que foi verificado

- Um registro de 16/12/2026 cita 103 testes do pacote ativo e 38 do baseline
  v0.4. Na revisão de 24/12/2026, passaram 262 testes do pacote ativo e 38 do
  baseline com os comandos atuais registrados no README do Brain. O total
  antigo é histórico; a diferença de escopo não foi reconciliada.
- E29 executou 3 especialistas NVIDIA e o compositor Vyn Nemotron 3 Ultra em
  um fixture sintético; a primeira tentativa falhou fechada no contrato de
  saída do planejador, e a execução final passou após explicitar o schema.
- O replay histórico do benchmark de agenda executou e reproduziu seus três
  níveis de ruído.
- O terminal E31 fez um turno sintético passar por `BrainGate`, `BrainTeam` e
  Nemotron Lightning pela API NVIDIA configurada no backend; o Chrome 159 abriu
  com perfil separado e DevTools limitado ao loopback. Turno e contexto são
  enviados ao provedor remoto; o terminal não inicia Qwen local.
- O terminal verificou SHA-256 do cabeçote de atribuição MSC, encoder, tokenizador e
  contrato de features antes da inferência. No primeiro par reservado do MSC,
  classificou corretamente o caso positivo e errou o negativo; isso é uma
  demonstração de execução com um falso positivo, não uma avaliação de qualidade.
- Os pacotes de skill fornecidos pelo usuário estão em `brain/skills/` e só
  entram no prompt para tarefas de código, depuração ou teste. Seus scripts não
  são executados.
- O agente de correção global é um módulo experimental determinístico. Ele
  registra regra, escopo e matriz; uma skill global só ativa após cada
  plataforma passar com referência de evidência. O escopo ainda é informado por
  uma pessoa e o módulo não controla ações de navegador.
- O adaptador passou a rejeitar evidência textual fornecida pelo chamador; o
  compositor exige o mesmo objeto `TeamTurn` que sua instância emitiu.
- Novos testes cobrem política universal separada, slot já respondido,
  pergunta única, escopo/expiração de permissão, correção de estilo, hashes,
  citações, código, isolamento por proprietário e presença dos relatórios dos
  agentes no handoff.
- Os resultados antigos E18–E24 e os experimentos E25–E28 estão descritos em
  [`brain/docs/research/results.md`](https://github.com/marcosbuilds/brain/blob/main/docs/research/results.md).
  E26 não demonstrou efeito de estilo; E27 mostrou diferença pequena e
  inconclusiva. E28 corrigiu seis paráfrases específicas, sem provar estilo
  aprendido passivamente ou efeito de leitor.
  Nenhum desses resultados valida produção.
  E31 também é só local: não usa WhatsApp/Instagram, backend ou frontend.

## Próximas quatro etapas

1. Medir extração tipada em holdout com 300–500 turnos e anotação dupla,
   incluindo correções, terceiros, citações, idioma e abstenção.
2. Comparar grafo, lexical, vetor, híbrido e histórico integral no LongMemEval-S;
   depois avaliar resposta aberta com adjudicação cega.
3. E25–E27 foram executados com leitores sintéticos; E28 corrigiu seis
   paráfrases vistas no desenvolvimento. A resposta aberta E27 mostrou efeito
   pequeno e inconclusivo. Repetir com frases ainda não usadas em ≥5
   perfis/seeds e rubrica cega. Obter gold independente e tokens do provedor.
4. Só após gates e revisão de contrato, experimentar modo shadow em staging
   sintético/consentido, com validação de permissão no backend, telemetria
   redigida, fallback e rollback. Nada aqui habilita produção.

5. Separar correções factuais de correções comportamentais: fatos gerais
   precisam de fonte, validade e revisão; skills globais precisam de regra
   reutilizável e regressão cross-platform. Identidade universal, conhecimento
   geral, política comportamental e memória pessoal continuam namespaces
   separados.

## Segurança e integração futura

O modelo e especialistas não autorizam ferramentas, dispositivos ou memória.
O backend deve validar novamente proprietário, finalidade, escopo, validade e
permissão imediatamente antes de materializar qualquer fonte ou executar
efeito. O contrato de leitura do Brain precisará representar referências que o
backend possa resolver e revogar sem expor segredos. Não empacotar
`brain/experiments/baselines/v04/`, dados, modelos ou resultados como runtime
de deploy.
