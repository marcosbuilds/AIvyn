# Handoff — AIvyn Brain Lab 0.9

Leia primeiro [decisões](docs/core/decisions.md), [fronteiras do pacote](../docs/architecture/brain-integration.md),
[protocolo](docs/research/protocol.md), [resultados](docs/research/results.md),
[pesquisa comportamental](docs/research/behavior-policy-review.md) e [roadmap](docs/engineering/roadmap.md).

## Estado desta rodada

- A pasta Python duplicada foi renomeada: `brain/vynbrain/` é o runtime;
  `brain/` continua sendo o laboratório e raiz de testes/experimentos.
- Store, recuperação associativa por texto, agenda/vcl/model adapter antigos e
  E14/E16/E17 foram arquivados em `brain/experiments/baselines/v04/`.
  Permanecem executáveis como comparação e não são importados pelo runtime.
- `vynbrain/` usa grafo tipado, IDs de origem e pacote compacto. A entrada atual
  é transitória; o runtime não lê o histórico inteiro como arquivo textual.
- A memória universal de fatos de identidade continua fechada a Vyn/AIvyn. A
  política universal de comportamento agora é manifesto versionado separado,
  com fontes e sem escrita por usuário.
- O solucionista prepara áreas, evidências conhecidas, lacunas e validações;
  não salva cadeia de pensamento. Ele evita pergunta já respondida e só
  reaproveita permissões de escopo idêntico e ainda válido.
- Correções de estilo repetidas podem adaptar concisão/detalhe por proprietário
  após três mensagens distintas. Nenhum texto de mensagem é persistido ali;
  fatos pessoais seguem exigindo confirmação. Isso não treina pesos do LLM.
- Equipe local tem sete papéis determinísticos. Seus relatórios agora chegam
  ao compositor; não são sete modelos ou processos independentes.
- Testes nesta rodada: **92 ativos + 38 baseline**, ambos passaram; o replay
  baseline de agenda também executou. Sem backend, clientes ou deploy alterados.
- E25 tem 16 turnos sintéticos em leitores Codex, sondagem indireta de
  identidade acertada em leitor fresco, revisão de código que marcou riscos
  como riscos e abstenção correta para endpoint ausente. Um caso de feedback
  de estilo foi inicialmente classificado errado; após a correção, o mesmo
  dossiê longo não criou preferência persistente no owner limpo.
- Cinco preflights finais para pedido de 10.585 caracteres deram p50 1.629 ms
  (faixa 1.588–1.660 ms). São execuções locais sem geração do leitor. Runs
  anteriores não foram intercalados; não inferir ganho causal. Nenhum token do
  subagente foi fornecido.
- E26 usou três leitores frescos sem contexto herdado e três perfis sintéticos
  (conciso, detalhado e sem preferência). Os três acertaram os fatos e não
  fizeram pergunta extra; as respostas tiveram 532, 523 e 572 caracteres e a
  preferência não mudou o formato/tamanho de forma observável. Personalização
  eficaz segue sem evidência neste teste.
- E27 usou uma resposta aberta com três leitores frescos: 3/3 corretos; 860,
  930 e 889 caracteres para conciso, detalhado e sem sinal. A direção favorece
  detalhe, mas o efeito é pequeno (8,1%) e inconclusivo. O primeiro preflight
  reconheceu apenas 2/3 e 1/3 correções; ficou preservado e não chamou leitores.

## Limites que não devem ser ocultados

A conversão concluída é do runtime ativo, conforme a [matriz de migração](docs/architecture/v04-migration-audit.md).
O baseline textual foi preservado intencionalmente; o repositório temporal
guarda títulos/notas na fonte, separado do grafo e ainda não conectado ao gate.
Não houve migração de bancos antigos locais nem do `OrbitMemoryStore` do
backend. A migração exige inventário de origem, autorização e reconciliação
registro a registro.

A agenda de solução recebe slots e permissões estruturadas do chamador; não
entende toda autorização em prosa. Ela não verifica semanticamente todas as
alegações da resposta. O guard de identidade continua baseado em padrões.
A adaptação de estilo é uma regra experimental, estreita e owner-scoped; ainda
precisa de precisão/erro em corpus independente. O manifesto anti-clichê usa
fontes de Wikipedia como heurística editorial e artigos empíricos como
evidência limitada, sem tentar burlar detectores.

## E25 executado e próximos passos

O [protocolo e resultados](docs/research/e25-codex-blind.md) e a
[transcrição](experiments/e25/transcript.md) registram o que foi enviado e
respondido. Próximo experimento: congelar prompts/paráfrases novos, owners
independentes, conflitos e tarefas fora das heurísticas atuais; obter gold por
avaliador independente e contagem real de tokens via endpoint.

E26 está registrado em `experiments/e26/` e E27 em `experiments/e27/`;
ambos estão resumidos em `docs/research/results.md`. Próximo teste de estilo
deve usar paráfrases novas e rubrica aplicada sem mostrar owner/perfil. Não
ajustar o Brain com E26/E27.

E28 corrigiu separadamente a cobertura para seis paráfrases vistas no primeiro
preflight E27: 6/6 classificadas, perfis owner-scoped após três sinais e 8/8
testes focados passaram. Isso não prova descoberta passiva nem mudança na
resposta do leitor; o relatório está em `experiments/e28-style-paraphrase-regression.md`.

Dados e bancos sintéticos de runtime vão para `local/experiments/`; protocolos
e transcrições sintéticos ficam em `experiments/e25/`–`e27/`. As chamadas
Codex E25–E27 não usaram credencial NVIDIA.
