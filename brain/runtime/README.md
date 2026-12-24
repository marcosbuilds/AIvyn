# Loran 0.1.5

**Estado:** protótipo Rust de pesquisa, isolado do produto. `brain/vynbrain/`
continua sendo o runtime canônico do laboratório; nenhum serviço de produção
importa este pacote.

Loran recupera memórias localmente por busca semântica e lexical. Usa um
encoder multilingual MiniLM congelado, HNSW, BM25 por escopo e fusão de ranks
recíprocos (RRF, constante 60), com persistência SQLite. Não gera texto e não
inclui pesos Loran treinados.

Loran é a identidade estável do Brain; o modelo configurado por ambiente é um
backend substituível de geração de linguagem. A sessão usa o contrato de saída
`brain-session-event-v2`, expõe `brain_model_id` como `loran` e mantém o
identificador do backend separado para diagnóstico. Consumidores do v1 devem
validar a versão antes de processar os eventos. O manifesto também usa
`brain-model-v2` para declarar a identidade estável e os limites de progresso.
Eventos de progresso refletem fases observadas. Chamadas síncronas do provedor
não emitem pulsos periódicos nem afirmam progresso interno que o runtime não
consegue observar.

O namespace geral é compartilhado apenas dentro do mesmo ambiente. Memória
pessoal também é limitada por proprietário; o host precisa autenticar a pessoa
antes de chamar o runtime. Para recuperação remota, registros locais são
filtrados antes da busca lexical.

O encoder usa CPU por padrão. `BRAIN_EMBEDDING_THREADS` limita threads de 1 a
64; `BRAIN_EMBEDDING_DEVICE=directml` habilita o caminho experimental no
Windows quando compilado com `--features directml`. DirectML pode enviar alguns
operadores à CPU. No recorte local de 24 perguntas do LongMemEval, DirectML
preservou MRR, Recall@10 e a primeira posição em todas as perguntas; o top 10
completo coincidiu em 23/24. O tempo medido foi 113 s contra 230 s no CPU.
Esse recorte mede compatibilidade e desempenho, não substitui a avaliação de
105 perguntas nem certifica qualidade geral.

Em um diálogo sintético de 25 turnos com Gemini, a regra para só informar o
modelo quando perguntado reduziu menções não solicitadas de 24 para zero e os
tokens de entrada de 16.397 para 15.421 (−6%), mantendo a recuperação do código
guardado. É uma única conversa, não uma medida de qualidade geral.

## Executar o binário local

A partir da raiz do repositório, inspecione o modelo compilado:

```powershell
local\runtime\brain-loran\build\release\brain.exe model
```

Para abrir uma sessão de chat, configure o provedor no ambiente do processo e
depois inicie o binário:

```powershell
$env:BRAIN_MODEL_PROVIDER = "nvidia"
$env:BRAIN_MODEL_ID = "nvidia/nemotron-3-ultra-550b-a55b"
$env:BRAIN_MODEL_DEVELOPER = "NVIDIA Corporation"
$env:BRAIN_MODEL_API_KEY = "<chave configurada localmente>"
$env:BRAIN_PRIVACY_MODE = "remote_allowed"
local\runtime\brain-loran\build\release\brain.exe chat local owner
```

A chave é lida apenas do ambiente e não é salva pelo runtime. Limpe a variável
depois da execução. O encoder precisa estar no caminho fixado mostrado por
`brain doctor`; o binário não baixa os pesos automaticamente.

## Avaliação de recuperação

Na raiz do repositório, o comando abaixo reproduz a fatia selecionada do
LongMemEval-S. Para avaliar o arquivo local completo, remova os parâmetros de
amostragem.

```powershell
cargo run --manifest-path brain/runtime/Cargo.toml --release --bin loran_retrieval_eval -- --sample-modulus 5 --sample-remainder 2 --output local/runtime/brain-loran/loran-v012-longmemeval-r2.json
```

O runner usa o caminho híbrido de recuperação e compara resultados com ranking
semântico exato, BM25 e fusão de ranks. Registra o hash do dataset, intervalos
bootstrap pareados e a taxa de fallback de busca exata. O benchmark não envia
texto à NVIDIA e não treina nem ajusta parâmetros.

### Reexecução local registrada em 24/12/2026

Um binário local `loran_retrieval_eval.exe` avaliou 105 perguntas selecionadas
entre 500 entradas de `longmemeval_s_cleaned.json` (SHA-256
`d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442`):

| Métrica | Híbrido | BM25 lexical | Baseline semântica exata |
|---|---:|---:|---:|
| MRR | 0,902 | 0,912 | 0,715 |
| Recall-any@10 | 0,981 | 0,990 | 0,943 |
| Recall-all@10 | 0,933 | 0,895 | 0,781 |

O intervalo bootstrap de 95% para a diferença de MRR entre híbrido e baseline
semântica exata foi `[0,131; 0,250]`. Para híbrido menos BM25, foi
`[-0,060; 0,039]`, que inclui zero; esta amostra não demonstra vantagem de MRR
sobre o lexical. O fallback exato ocorreu em 18,1% das consultas.

O executável local está em `local/runtime/brain-loran/build/release/` e tem
SHA-256 `46334cd3aab55d374f31a616a2e4cbf8103cf80880e933d74d993eebca370d66`.
O relatório reexecutado, `local/runtime/brain-loran/loran-v012-longmemeval-r2-rechecked.json`,
tem SHA-256 `8db87cec4d683195d1504344294079fe57bb636b3f6cd2638e10307c6e79fbcd`.

**Limite de proveniência:** o executável avaliado foi compilado em 23/12/2026,
antes da alteração observada em `src/main.rs` em 24/12. `cargo` não estava
disponível no `PATH` para recompilar a fonte neste ambiente. Portanto, os
números identificam esse artefato local e não certificam a fonte atual. O
benchmark cobre recuperação em inglês; não mede geração de respostas nem
estabelece qualidade em português.

`src/bin/research_ranker.rs` é outro utilitário de pesquisa que ajusta um
pequeno ranking por consulta. Loran não o carrega e esta versão não inclui
pesos aprendidos por ele.
