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

Hoje não há pesos treinados de Loran. O protótipo Rust usa receitas de esforço
fixas e chama o mesmo backend de linguagem em vários papéis; isso demonstra um
fluxo programado, não uma política neural treinada. O MiniLM local é um encoder
pré-treinado usado na recuperação de memória, não o modelo Loran. O experimento
MSC antigo de atribuição de memória foi arquivado separadamente e não é
apresentado como Loran.

O contrato proposto de observação e ação está em
[`loran/policy-contract.schema.json`](loran/policy-contract.schema.json). Ele
representa agentes, resultados, memória, perguntas, avisos e limites de ambiente
por campos tipados e referências opacas, sem entregar texto bruto à política.
Ainda não há inferência nem pesos executáveis de Loran.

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
