# Brain Lab

Pesquisa local e isolada. `brain/` não é deploy root e ainda não está integrado
ao backend ou aos clientes.

`vynbrain/` continua sendo o runtime Python canônico deste workspace. `runtime/`
é um protótipo Rust separado. O **Loran** planejado é um modelo neural de
coordenação: recebe estado estruturado da tarefa e decide quais capacidades ou
agentes de linguagem chamar, quando verificar, perguntar, emitir progresso,
continuar ou encerrar. Loran não precisa gerar texto nem substituir os modelos
de linguagem natural dos especialistas. Uma distribuição comercial de Loran
pode incluir esses especialistas por trás de uma única API; eles continuam
componentes separados da política neural. O runtime executa as decisões e
aplica memória, permissões, privacidade, limites e persistência.

Há um checkpoint experimental Loran v1 treinado e exportado para ONNX em estado
local. Sua auditoria identificou um atalho de capacidade que empata com uma regra
fixa; ainda não há ganho comprovado dos pesos em coordenação de tarefas reais.
Dois checkpoints de desenvolvimento v2 foram treinados com correções reais.
Cada um escolheu a mesma estratégia em todo o domínio de entradas variáveis
do ensaio. Veja os [resultados com Codex](experiments/loran_codex/MXC_RESULTS.md)
e os [limites do modelo](experiments/loran_model/RESULTS.md). O protótipo Rust usa
receitas de esforço fixas e chama o mesmo backend de linguagem em vários papéis;
isso demonstra um fluxo programado. O MiniLM local é um encoder pré-treinado
usado na recuperação de memória, não o modelo Loran. O experimento MSC antigo
de atribuição de memória foi arquivado separadamente e não é apresentado como Loran.

O contrato proposto de observação e ação está em
[`loran/policy-contract.schema.json`](loran/policy-contract.schema.json). Ele
representa agentes, resultados, memória, perguntas, avisos e limites de ambiente
por campos tipados e referências opacas, sem entregar texto bruto à política.
A inferência experimental está em `experiments/loran_model/`; ela não está
integrada ao runtime canônico. O [piloto Codex](experiments/loran_codex/PROTOCOL.md)
avalia a execução em cópias de código real. A [rodada v2](experiments/loran_codex/DEVELOPMENT.md)
separa treino, validação e avaliação de novas tarefas.

## Componentes

- `vynbrain/`: runtime Python ativo, conforme as instruções do workspace.
- `runtime/`: runtime Rust experimental, contrato local NDJSON e memória SQLite.
- `experiments/baselines/v04/`: baseline textual preservado para comparação.
- `experiments/memory_attribution/`: experimento MSC estreito, sem orquestração.
- `lab/`: terminal de pesquisa e integrações isoladas.
- `local/`: dados, pesos e resultados da máquina; fora do Git e de deploy.

## Verificação local

No PowerShell, a partir desta pasta:

```powershell
..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend\.venv\Scripts\python.exe -m unittest discover -s experiments\baselines\v04\tests -v
```

Os testes do runtime não provam qualidade geral do Brain nem ganho de
coordenação neural. Para o experimento MSC e o binário Rust, veja seus próprios
comandos e limites em [memória MSC](experiments/memory_attribution/README.md) e
[runtime Rust](runtime/README.md).
