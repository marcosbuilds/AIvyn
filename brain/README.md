# AIvyn Brain Lab 0.9 — experimental

Este diretório é o laboratório local do Brain inspirado para a Vyn. O nome
`brain/` identifica o laboratório no workspace; o pacote Python de execução é
`vynbrain/`. O runtime não está conectado ao backend, aos clientes ou ao
deploy. As mudanças nesta árvore não alteram produção.

O alvo é memória associativa tipada, recuperação por relações e evidência,
planejamento verificável e uma passagem pequena ao modelo leitor. As metáforas
reptiliano/límbico/neocórtex significam prioridade e proteção, estado afetivo e
deliberação. São funções de software, não equivalência anatômica.

## Loran Rust experimental

`brain/runtime/` contém Loran 0.1.2, um runtime Rust compilado de busca semântica e lexical, com MiniLM congelado, HNSW, estatísticas BM25 por escopo e persistência SQLite. Não é um LLM nem tem pesos próprios treinados; um único modelo do host gera linguagem. A recuperação híbrida usa Reciprocal Rank Fusion para combinar os candidatos semânticos e lexicais. Na terceira partição disjunta e ainda não usada do LongMemEval-S (105 perguntas respondíveis, hash do ID módulo 5 = 2), Recall-any@10 foi 0,981 contra 0,943 da busca semântica; o MRR foi 0,902 contra 0,715 (delta +0,187; IC bootstrap pareado de 95%: +0,131 a +0,250). BM25 puro ficou ligeiramente acima do híbrido em Recall-any@10 (0,990), e o caminho integrado usou fallback exato em 19/105 consultas. São resultados de recuperação em inglês, não de respostas, e não estabelecem qualidade em português. A avaliação NVIDIA cobre quatro turnos sintéticos de identidade, não qualidade geral. `vynbrain/` continua canônico; autenticação do proprietário e resolução de fontes seguem pendentes.

## Limites de arquitetura

| Caminho | Responsabilidade | Persiste texto livre? |
|---|---|---:|
| `vynbrain/graph.py` | Grafo SQLite por proprietário: nós, arestas, confiança, validade e referência de evidência | Não |
| `vynbrain/pipeline.py` | Percepção da mensagem atual, recuperação, plano estruturado e pacote pré-modelo | Só mantém o turno atual em memória de processo |
| `vynbrain/team.py` | Oito papéis Python determinísticos; valida também relatórios externos opt-in | Não |
| `vynbrain/skills.py` | Competências curtas e versionadas, ativadas por áreas de tarefa reconhecidas localmente | Não |
| `lab/` | Terminal experimental, cliente NVIDIA do backend, Chrome de perfil isolado, pacote de skills e inferência alfa do VynCore | Histórico só em memória; ledgers redigidos em `local/` |
| `vynbrain/agent_runtime.py` | Roteador, revisor e crítico NVIDIA opt-in com saídas fechadas | Não; só envia turnos sintéticos no E29 |
| `vynbrain/behavior.py` + `data/universal/behavior-v1.json` | Política universal versionada de qualidade de resposta | Não; manifesto curto e revisado |
| `data/universal/vyn.json` + `vynbrain/memory_scope.py` | Identidade universal fechada: Vyn e atuação no AIvyn | Não |
| `vynbrain/style_memory.py` | Preferências pessoais de estilo por proprietário, aprendidas de correções repetidas | Não; guarda IDs, valores, hashes e instantes |
| `vynbrain/temporal.py` | Relógio/agenda tipada; título e diário permanecem na fonte temporal, fora do grafo e do pacote padrão | Sim, apenas no repositório da fonte temporal |
| `experiments/baselines/v04/` | Implementação antiga de Store/agenda textual e seus testes, preservada para comparação | Sim, deliberadamente |
| `local/` | Estado de máquina, modelos, banco de dados, cache e resultados | Pode conter dados de experimento; nunca é fonte de deploy |

O pacote não é um diretório de transcrições. E16 e os módulos textuais v0.4
foram movidos para `experiments/baselines/v04/`; nenhum módulo em `vynbrain/`
os importa. `vynbrain/temporal.py` é a exceção de armazenamento de texto em
um repositório de fonte separado para títulos/notas temporais. O `BrainGate`
atual não consulta nem injeta esse repositório. O histórico de conversa
continua pertencendo ao backend e não foi migrado nesta tarefa.

A matriz componente-a-componente do que foi substituído, arquivado ou ainda
guarda texto está em [auditoria de migração v0.4](docs/architecture/v04-migration-audit.md).

## Política, solucionista e personalização

O manifesto comportamental reúne recomendações verificáveis sobre resposta
direta, evidência, estrutura proporcional, incerteza, perguntas repetidas e
escopo de autorização. As observações de cinco Wikipédias são heurísticas de
contexto editorial, não regras científicas nem detector de autoria. Estudos
controlados sustentam o risco de homogeneização; não sustentam uma lista de
palavras proibidas. A análise e a bibliografia estão em
[behavior-policy-review.md](docs/research/behavior-policy-review.md).

`SolutionPlan` carrega áreas da tarefa, referências conhecidas, slots ausentes
e checagens planejadas; expõe no máximo um ID de slot essencial ainda não
respondido/perguntado. Não formula uma pergunta nem executa as checagens, e não
guarda cadeia de pensamento. Uma autorização só é reutilizada para o mesmo
proprietário, ação, recurso e finalidade enquanto vigente. Aprovação do PC
para dispositivo novo fica fora dessa reutilização.

A adaptação de apresentação está limitada a feedback sobre a resposta anterior
(por exemplo, pedir para encurtá-la), sem exigir que a pessoa declare uma
preferência permanente. Três interações distintas e consistentes podem criar
uma preferência local ao proprietário. Ainda não infere estilo silencioso de
uso passivo. Não inferimos personalidade psicológica, saúde, crenças, objetivos
privados ou permissões. Isso é adaptação de política/memória, não treinamento
dos pesos do modelo. Memórias pessoais factuais continuam sujeitas à
confirmação individual.

## Estrutura do laboratório

- `vynbrain/` — pacote Python ativo.
- `tests/` — testes do caminho atual.
- `experiments/` — E18 em diante, resultados e ponte local de teste.
- `experiments/baselines/v04/` — código/testes de comparação histórica.
- `data/universal/` — manifestos universais versionados; identidade e política
  comportamental são namespaces separados.
- `docs/` — decisões, pesquisa, arquitetura, protocolo e limites.
- `local/` — bancos, datasets, modelos e resultados ignorados pelo Git.

## Executar testes e experimentos (PowerShell)

Na raiz deste diretório, use o ambiente virtual do backend. Em Windows, a
dependência `tzdata` está declarada em `requirements.txt`.

```powershell
..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend\.venv\Scripts\python.exe -m unittest discover -s experiments\baselines\v04\tests -v
..\backend\.venv\Scripts\python.exe experiments\e19_simulated_aivyn.py
..\backend\.venv\Scripts\python.exe experiments\e21_unseen_holdout.py
..\backend\.venv\Scripts\python.exe -m experiments.e24_longmemeval_retrieval
..\backend\.venv\Scripts\python.exe -m experiments.baselines.v04.experiments.run
..\backend\.venv\Scripts\python.exe -m experiments.e26.prepare_packets
..\backend\.venv\Scripts\python.exe -m experiments.e27.prepare_packets
..\backend\.venv\Scripts\python.exe -m experiments.e29_nvidia_agent_team
..\backend\.venv\Scripts\python.exe -m experiments.e29_nvidia_agent_team --execute
```

E29 sem `--execute` só mostra a rota planejada. Com `--execute`, o runner usa
um fixture sintético, chama os três especialistas NVIDIA e encaminha o turno
verificado ao cliente já existente de Vyn, configurado para Nemotron 3 Ultra.
As credenciais usam `AIVYN_BRAIN_NVIDIA_API_KEY` (agentes) e
`ORBIT_NVIDIA_API_KEY` (Vyn); nunca devem ser intercambiadas. O runner não faz
retries e salva somente metadados, uso reportado e métricas em
`local/experiments/e29-nvidia-agent-team.json`, sem prompt ou resposta.

E20 só envia chamadas se executado com `--execute`; o relatório histórico tem
64 chamadas sintéticas ao Nemotron. E23 é o comparativo histórico v0.7/v0.8.
E25 foi executado com subagentes Codex e prompts sintéticos; a transcrição,
protocolo e limites estão em `experiments/e25/` e
`docs/research/e25-codex-blind.md`. Não há integração de produção.
E26 comparou três owners com sinais de estilo diferentes em leitores frescos;
os três acertaram a explicação, mas as respostas não mostraram o efeito de
concisão/detalhe esperado. Os pacotes, protocolo e transcrições estão em
`experiments/e26/`. E27 repetiu com resposta aberta: os três leitores
acertaram, mas a diferença de tamanho foi pequena (860/930/889 caracteres).
O primeiro preflight E27 também expôs baixa cobertura a paráfrases de feedback;
ele foi preservado sem chamar leitores em `experiments/e27/`.
Os comandos acima apenas geram os handoffs; eles não chamam os leitores Codex.
E28 adicionou uma regressão para seis dessas paráfrases: 6/6 reconhecidas e
dois perfis isolados após três sinais. Isso testa o parser, não o efeito no
leitor nem a descoberta passiva de estilo.

## Evidência existente e estado

Na verificação de 16/12/2026, passaram **103 testes do runtime ativo** e **38 testes
da baseline v0.4**. Em 17/12/2026, a suíte completa do Brain passou **148 testes**
após o protótipo VynCore. O runner E29 também completou quatro chamadas NVIDIA com
fixture sintético; resultados e limites estão em `docs/research/results.md`.
O script antigo `experiments.baselines.v04.experiments.run`
também reproduziu os resultados arquivados. Isso valida contratos locais e
reprodutibilidade desse fixture; não prova qualidade geral.

Os resultados anteriores E19/E20/E21/E23/E24 e suas limitações estão em
[research/results.md](docs/research/results.md). Em particular, E20 mediu
tokens reais de entrada numa tarefa sintética de rótulo fechado; E21 foi
holdout interno sem anotação independente; E24 é recuperação lexical de
sessões, não resposta do Brain. E23 avaliou uma versão anterior num único
caso cego. E25 é uma amostra sintética pequena, sem contagens confiáveis de
tokens do leitor e sem adjudicação independente. E26 não demonstrou diferença
de estilo em explicação estruturada; E27 encontrou diferença pequena e
inconclusiva em resposta aberta. Não transportar esses números para produção.

E30 treinou **VynCore 0.0-alpha.0**, um cabeçote de atribuição de persona em
MSC inglês, com 127.326 pares de treino, holdout de 501 conversas e três seeds.
O ganho passou o portão definido para essa tarefa estreita, mas não mede
extração livre em português, recuperação por pergunta, abstenção, esquecimento,
resposta final ou isolamento do serving. O encoder MiniLM continua congelado;
somente o cabeçote foi treinado. O cabeçote e o encoder estão agora carregados
no terminal de laboratório com verificação de hash; continuam fora do `BrainGate`
de produção e do backend.

E31 adicionou o terminal experimental. A geração conversacional usa o cliente,
endpoint e chave NVIDIA configurados no backend. O modelo padrão do laboratório
é `nvidia/nemotron-3.5-lightning-30b-a3b`; cada turno e contexto recente são
enviados à API. O Nemotron Ultra do backend estava degradado no endpoint durante
o teste, e sua configuração não foi alterada. O Chrome 159 foi aberto com perfil
isolado.
O primeiro par do teste MSC executou pelo ONNX: o caso positivo foi classificado
corretamente e o negativo ficou como falso positivo. Esse par comprova inferência
real do artefato, não qualidade do modelo ou memória geral. O relatório e os
limites estão em [`docs/research/e31-terminal-lab.md`](docs/research/e31-terminal-lab.md).

E32 acrescentou navegação experimental por plano semântico e ferramentas observadas no Chrome isolado. Operações incertas levam a reinspeção; login, campos secretos, CAPTCHA e ações que exigem confirmação pausam para a pessoa. A evidência cobriu páginas públicas e fixtures, mas não jogos, login automatizado nem canvas/arraste. Na suíte geral do Brain executada em 22/12/2026, 310 testes passaram. O Brain Lab continua separado do painel Windows e sem integração de produção; detalhes e limites em [docs/research/e32-browser-tools.md](docs/research/e32-browser-tools.md).

Os pacotes de skill `maintainer` e `codigo-limpo` foram instalados sob
`brain/skills/` e são carregados apenas em tarefas de engenharia de software.
O agente experimental de correção global exige matriz cross-platform aprovada
com evidências antes de ativar uma regra; ainda não infere autonomamente o
escopo nem está ligado ao fluxo de produção. A política desta instalação está
em [`skills/SOURCES.md`](skills/SOURCES.md).

Ainda faltam extração de diálogo livre com cobertura ampla, referências de
origem resolvíveis sob autorização atual, avaliação independente de respostas,
tratamento semântico abrangente de alucinação, contagem real de tokens nos
leitores E25–E27, efeito robusto de personalização em português, testes de
isolamento de storage/cache e contrato de integração com backend. Os papéis
locais do runtime ativo continuam funções determinísticas; E29 acrescenta uma
rota NVIDIA remota apenas sob execução explícita do runner sintético, ainda sem
integração com backend. O índice dos resultados E18–E30 está em
[`docs/research/results.md`](docs/research/results.md); o protocolo, o contrato
de features e o registro de versão VynCore estão em [`vyncore/`](vyncore/).
