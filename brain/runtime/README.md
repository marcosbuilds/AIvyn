# Loran 0.1.7

**Estado:** runtime Rust experimental de laboratório, isolado do produto.
`brain/vynbrain/` continua sendo o runtime canônico; nenhum serviço de produção
importa este pacote.

Loran recupera memórias por busca semântica e lexical, mantém objetivos e
eventos de execução em SQLite por ambiente e proprietário e expõe planos e
evidências pelo contrato NDJSON `brain-session-event-v4`. O encoder multilingual
MiniLM é congelado. Loran não tem pesos próprios de modelo de linguagem.

Loran controla a memória, o formato do plano, a política de perguntas, a
privacidade e as regras de evidência. O backend configurado ainda gera o texto
de raciocínio e a resposta. `solver` e `humanizer` são políticas compiladas e
compactas; não são agentes treinados separados nem chamadas adicionais ao
provedor. A identidade `brain_model_id=loran` fica separada do `model_id` do
backend. Eventos de progresso reportam fases observadas; chamadas opacas não
emitem pulsos inventados.

Com `BRAIN_TASK_MEMORY_MODE=host_events`, o runtime persiste o objetivo,
solicitações recentes, passos propostos e estados informados pelo host. Após
reiniciar, o consumidor envia o mesmo `task_id` para recuperar esse estado. Um
plano não significa que uma ação aconteceu. Um evento `succeeded` exige uma
referência de evidência, fornecida pelo host. Os eventos podem ser consultados
com `task-events` e removidos com `forget-task`.

Cada mensagem pode incluir `platform_context` com `platform_id`, `version`,
instruções e skills. O runtime limita o tamanho e fixa a versão ao `task_id`
quando a memória de tarefa está ativa. O host ainda autentica `owner` e decide
aprovações e ações; o runtime NDJSON local não fornece autenticação de rede.
Uma API hospedada continua sendo trabalho futuro, usando o mesmo contrato com
identidade de tenant e chaves do provedor mantidas no servidor.

O campo opcional `effort_level` aceita `low`, `medium`, `high`, `extra` ou
`max`; se a plataforma não o enviar, Loran usa `medium`. O nível ajusta a
quantidade máxima de memórias e eventos recuperados, o teto de tokens da
resposta e uma política compilada de profundidade. Esses são limites, não uma
garantia de raciocínio melhor. Todos os níveis ainda fazem uma chamada ao
backend por turno; perfis maiores podem gastar mais tokens, e a calibração
comparativa ainda está pendente. Não existe treino de pesos de Loran nesta
versão.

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

## Executar o binário local

A partir da raiz do repositório, inspecione o modelo compilado:

```powershell
local\runtime\brain-loran\build\release\brain.exe model
```

O runtime aceita GPT, Claude, Gemini, DeepSeek e NVIDIA, além de servidores
locais com API compatível. Claude usa a Messages API; os demais usam o formato
OpenAI Chat Completions. O modo `local` restringe o endpoint ao loopback e não
encaminha `BRAIN_MODEL_API_KEY`. Exemplo com servidor local compatível:

```powershell
$env:BRAIN_MODEL_PROVIDER = "local"
$env:BRAIN_MODEL_ID = "qwen-model-id"
$env:BRAIN_MODEL_BASE_URL = "http://127.0.0.1:11434/v1"
$env:BRAIN_PRIVACY_MODE = "local_only"
$env:BRAIN_TASK_MEMORY_MODE = "host_events"
local\runtime\brain-loran\build\release\brain.exe chat local owner
```

Para provedores remotos, use `BRAIN_PRIVACY_MODE=remote_allowed` e coloque a
chave em `BRAIN_MODEL_API_KEY` no processo. O runtime não a grava. O encoder
precisa estar no caminho fixado mostrado por `brain doctor`; o binário não baixa
os pesos automaticamente.

## Evidência desta versão

`cargo fmt -- --check`, `cargo clippy --all-targets -- -D warnings` e
`cargo test` passaram; a suíte tem 45 testes. O binário de release compila em
`local/runtime/brain-loran/build/release/brain.exe`.

O smoke controlado de continuidade usa um backend falso local e dois processos:
Loran propõe uma ação, o segundo processo registra a evidência do host,
recupera o objetivo original e responde com essa evidência. O teste também
envia `max` na primeira sessão e omite o campo na segunda, verificando a
recuperação do objetivo e o padrão `medium`. O banco termina com dois eventos.
Isso verifica contratos e persistência, não qualidade de um modelo de
linguagem.

No Gemini `gemini-3.5-flash-lite`, seis turnos reais passaram um smoke de
identidade: um sem `effort_level` e um em cada nível. As seis respostas
identificaram Loran como runtime do Brain, sem chamá-lo de provedor. Um diálogo
sintético separado de 25 turnos fez 25 chamadas e recuperou `ORBIT-7421` após
24 mensagens de distração, ignorando três códigos parecidos. Esse é um único
recorte de memória episódica, não um benchmark geral. Os relatórios ficam em
`local/runtime/brain-loran/` e não incluem credenciais.

O próximo gate está no manifesto: 300 cenários de continuidade, três execuções
cada e comparação cega com baselines; a calibração de esforço compara os cinco
níveis em 100 tarefas pareadas, também com três execuções. Precisamos medir
falsas alegações de conclusão, vazamentos, efeitos duplicados, estado após
reinício, tokens, latência e custo. Loran não tem pesos próprios treinados;
esta versão acrescenta controle de inferência e regras compiladas.

O comando `session` aceita um evento JSON por linha. Exemplo da primeira etapa:

```powershell
@'
{"type":"user_message","task_id":"task-demo","text":"Abra a página solicitada no navegador.","effort_level":"medium","platform_context":{"platform_id":"aivyn","version":"lab.1","instructions":"Use o navegador isolado da plataforma.","skills":[]}}
{"type":"end_session"}
'@ | local\runtime\brain-loran\build\release\brain.exe session lab owner session-1
```

O host executa o plano e, ao retomar o processo, envia um `host_execution_event`
com o mesmo `task_id`, `action_id`, `source_sequence` crescente e evidência se
teve sucesso. Para inspecionar e apagar a continuidade:

```powershell
local\runtime\brain-loran\build\release\brain.exe task-events lab owner task-demo local
local\runtime\brain-loran\build\release\brain.exe forget-task lab owner task-demo
```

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
