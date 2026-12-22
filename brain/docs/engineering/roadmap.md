# Roadmap do Brain para AIvyn

Estado em 16/12/2026. Prioridade vem dos resultados medidos. O laboratório não
está conectado ao backend de produção. Esta revisão registra o avanço em cada
uma das quatro etapas, sem marcar um gate como aprovado antes da evidência.

## Quatro etapas que mais compensam agora

| Ordem | Etapa e estado agora | Evidência disponível | Gate para avançar |
|---|---|---|---|
| 1 | **Ingestão tipada — v1 local implementada; gate ainda aberto.** `ConversationIngestor` embrulha regras conservadoras, emite candidatos tipados e hash/versão de proveniência; o `BrainGate` consome a entrada atual. | Não guarda texto original no grafo; teste de candidato, negação, citação e dono. Ainda não extrai entidades/eventos/datas livres com cobertura ampla. E21 teve recall 46% perfil e 68% tarefa. | Holdout reservado de 300–500 turnos, anotação dupla, P/R por classe, conflitos/correções, zero vazamento e abstenção calibrada. |
| 2 | **Histórico externo — harness e corrida retrieval-only implementados.** Dataset LongMemEval-S completo oficial foi baixado para `local/`; E24 mediu BM25 em 500 históricos e por estrato. | Top-5 BM25: 96,8% recall de ao menos uma sessão de evidência, 82,0% de todas, ~65.109 caracteres médios. Não é recuperação do grafo Brain nem qualidade de resposta. | Acrescentar recuperação vetorial/híbrida e representação tipada sem olhar respostas; depois rodar leitor fixo, adjudicar respostas e reportar atualização/abstenção. |
| 3 | **Longitudinal pareado — E25/E26/E27 e regressão E28 executados; gate aberto.** E25 usou `gpt-5.6-luna` (`max`) em 16 turnos; E26/E27 usaram três leitores frescos cada, em tarefa estruturada e aberta. | E25: identidade indireta correta em 2/2. E26: 3/3 corretos, sem efeito de estilo. E27: 3/3 corretos; detalhado 930 chars vs. conciso 860 e sem sinal 889 — diferença pequena. E28: 6/6 paráfrases específicas reconhecidas e 2/2 perfis owner-scoped após três sinais. Sem tokens confiáveis nem avaliação independente. | Testar paráfrases novas e ambiguidade, comparar ≥5 perfis/seeds, obter anotação independente do parser e adjudicação cega de conteúdo/estilo, medir tokens via servidor/tokenizer e manter holdout fora do ciclo de ajuste. |
| 4 | **Shadow — contrato local parcial; staging ainda não iniciado.** `PreparedTurn`, namespaces universais/pessoais, especialistas determinísticos e verificador estão no laboratório. | Testes locais cobrem isolamento, bloqueio de escrita, pacote compacto e guard de saída. Backend, consentimento, observabilidade e fallback não foram conectados. | Revisão do contrato e gates 1–3 aprovados; depois staging sintético, telemetria redigida, fallback e carga. Canário opt-in requer decisão própria. |

## Plano técnico da ingestão (etapa 1)

1. Manter regras explícitas para sinais de alta precisão e abstenção.
2. Evoluir o parser v1 por camadas para segmentos, atores, entidades,
   predicados e marcadores temporais; tratar negação e citação antes de gravar.
3. A v1 já converte sinais reconhecidos em candidatos tipados com confiança,
   classe de evidência, hash de origem e versão do parser; nenhuma frase inteira
   vira memória. A cobertura das classes abertas ainda não foi demonstrada.
4. Separar memória episódica/evento de preferências, objetivos e perfil. Cada
   fato tem validade, proprietário, proveniência, estado e mecanismo de
   correção/revogação.
5. Não promover preferência persistente por uma frase isolada ambígua. Usar
   confirmação do usuário ou política calibrada com corpus; preservar estado
   corrente curto com TTL.
6. Anotar desacordos entre avaliadores antes de treinar ou escrever regras.
   Reservar o holdout fora do ciclo de desenvolvimento e registrar hashes do
   parser, dados e protocolo.

As dimensões reptiliano/límbico/neocórtex são tratadas como metáforas de
prioridade/segurança, estado afetivo e deliberação. A neurociência atual não
fundamenta três órgãos de software isolados; controle e emoção usam redes
integradas. O sistema não infere diagnóstico ou personalidade clínica.

## Sequência de execução

### Próximas ações, após v0.9

- Preservar E19 como regressão conhecida e E21 como holdout interno fechado;
  não reajustar regras sobre E21.
- Produzir o conjunto reservado independente para extração e recuperação, com
  critérios de ouro antes de ajustar o parser.
- Ampliar ingestão para entidades, eventos, datas, contradição e correção;
  manter os sinais atuais como candidatos até revisão/confirmação.
- Rodar BM25, vetor e híbrido com o mesmo top-k no LongMemEval-S inteiro; só
  depois aplicar o leitor fixo e o avaliador oficial em respostas.
- Preservar `e24-longmemeval-s-retrieval.json` como baseline retrieval-only;
  não usar os acertos BM25 como pontuação do Brain.

### Depois de passar o holdout

- Repetir avaliação do leitor com respostas abertas e adjudicação cega,
  comparando os mesmos itens e a mesma ordem de braços.
- Executar Qwen local e NVIDIA em braços separados. Registrar tokens reportados
  pelo servidor/tokenizer, p50/p95, uso de CPU/GPU/RAM e falhas; não inferir
  custo ou generalização do número de caracteres.
- Testar correção, esquecimento, transferência entre sessões, perfil mutável e
  novos fatos por usuário por semanas simuladas.

### Antes de qualquer integração real

- Manter a rota de produção intacta até que o contrato `PreparedTurn`,
  isolamento, escopos e política de escrita tenham revisão específica.
- Implementar primeiro modo shadow em ambiente de staging com tráfego sintético
  ou explicitamente consentido; não influenciar resposta enquanto compara
  recuperação e latência.
- Habilitar canário opt-in somente após revisão de segurança/privacidade,
  controles de correção e remoção por usuário, monitoramento e rollback
  verificáveis.

## Estado anterior preservado

E00–E18 continuam como regressões e referências no [protocolo](../research/protocol.md)
e nos [resultados](../research/results.md). O E16 Store textual fica apenas
como baseline. E19–E21 são experimentos locais, não fluxo da aplicação. E20
foi a primeira comparação de 64 chamadas reais ao Nemotron, mas a seleção entre
endpoint NVIDIA e Qwen para a AIvyn continua aberta. Nenhum backend, deploy ou
usuário foi conectado.
