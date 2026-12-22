# VynCore 0.0-alpha.0 — resultado experimental

## Resultado resumido

O primeiro cabeçote treinável passou o portão definido para **atribuição de fatos de persona no MSC**. Em 501 conversas de teste nunca usadas para ajuste, as três seeds superaram o baseline de similaridade cosseno. O intervalo de 95% do ganho de F1, reamostrado por conversa, ficou acima de zero em cada seed.

Isso autoriza o rótulo **VynCore 0.0-alpha.0** para este experimento delimitado. `alpha` é pré-lançamento experimental; não significa modelo estável ou Brain pronto para produção.

## Dados e protocolo

- **Corpus:** Multi-Session Chat v0.1, conversas multi-sessão entre pessoas com personas atribuídas; sessões 2–3.
- **Origem:** [artigo ACL 2022](https://aclanthology.org/2022.acl-long.356/) e [página oficial do MSC no ParlAI](https://parl.ai/projects/msc/). O artigo descreve conversas humanas; o corpus é inglês e role-play.
- **Licença:** a [documentação acadêmica de responsabilidade de dados](https://sigdialinlg2023.github.io/static/papers/sigdial/30_Paper.pdf) reporta o MSC distribuído via ParlAI sob MIT. Antes de distribuir pesos derivados fora deste laboratório, preservar a atribuição e confirmar os termos do pacote de dados específico.
- **Arquivo utilizado:** `msc_v0.1.tar.gz`; SHA-256 `e640e37cf4317cd09fc02a4cd57ef130a185f23635f4003b0cee341ffcb45e60`.
- **Treino:** 127.326 pares (63.663 positivos e 63.663 negativos), 3.997 conversas contribuíram com exemplos; IDs brutos de treino: 4.000.
- **Validação:** 21.522 pares em 500 conversas.
- **Teste congelado:** 22.492 pares em 501 conversas. Nenhum ID bruto se sobrepõe entre treino, validação e teste.
- **Rótulo:** fatos anotados em `persona_text` versus fatos anteriores do outro falante. O input mantém separado o histórico anterior do falante e a fala atual. Negativos só vêm de fatos vistos antes daquele turno.
- **Distribuição:** cada positivo foi pareado com um negativo, resultando em prevalência artificial 50/50. Isso mede a escolha entre personas neste protocolo, não a prevalência de memória relevante em produção.

O manifesto de dados registra zero sobreposição bruta, zero sessões 3 sem sessão anterior e zero sentenças novas fora do agregado validado. Os testes de protocolo também verificam ordem temporal e agrupamento dos pares.

## Modelo

- **Nome:** VynCore.
- **Encoder congelado:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, servido pelo artefato ONNX quantizado do Qdrant, dimensão 384; revisão `faf4aa4225822f3bc6376869cb1164e8e3feedd0`, licença Apache-2.0.
- **Parte treinada:** cabeçote de regressão logística binária em NumPy, otimizado com Adam em mini-lotes. Regularização selecionada na validação: `0.0001`; o encoder não foi fine-tuned e não treinamos um LLM.
- **Bundle:** encoder, tokenizador e cabeçote somam 252.145.331 bytes (aprox. 240,4 MiB). O cabeçote ONNX tem 6.625 bytes.
- **Build:** SHA-256 `5fb0e4e26e93232a258b490f401952707b6a358ffc5e525c2c6bb00cd77d6bb0`.
- **ONNX:** entrada `float32 [N,1537]`; saída de probabilidade `[N,1]`. Erro absoluto máximo versus NumPy: `6,56×10⁻⁷` (limite: `1×10⁻⁵`).
- **Latência:** `0,00042 ms/par` mede somente o cabeçote ONNX em lote. Não mede o encoder, tokenização, recuperação em banco, rede ou agentes; não é latência de requisição online.

Pesos compartilhados não contêm conversas AIvyn. Cada pessoa continua com seus fatos, correções, datas e controles em estado externo protegido por `owner_id`; o modelo não recebe esse ID nem mantém estado. Para servir, um único runtime pode carregar o bundle uma vez e atender operações de todos os donos depois que a camada confiável montar o contexto isolado. A autorização, o namespace da memória e os agentes API não fazem parte deste modelo.

## Comparação no teste

Cada threshold foi escolhido só na validação. O intervalo foi obtido por bootstrap de 2.000 amostras agrupadas por conversa. O baseline aplica similaridade cosseno ao mesmo encoder e às mesmas features de contexto/candidato.

| Métrica | Baseline cosseno | Seed 26017 (artefato registrado) | Ganho da seed 26017, IC 95% agrupado |
|---|---:|---:|---:|
| F1 | 0,6687 | 0,7133 | +0,0446 [0,0365; 0,0529] |
| Precisão | 0,5376 | 0,5731 | — |
| Recall | 0,8845 | 0,9441 | — |
| Acurácia | 0,5618 | 0,6205 | — |
| AUROC | 0,6754 | 0,7944 | +0,1190 [0,1029; 0,1365] |
| AUPRC | 0,6745 | 0,7899 | +0,1150 [0,0937; 0,1370] |

| Seed | F1 de teste | Ganho de F1 sobre baseline | IC 95% agrupado por conversa | AUROC | AUPRC |
|---|---:|---:|---:|---:|---:|
| 26017 | 0,7133 | +0,0446 | [0,0365; 0,0529] | 0,7944 | 0,7899 |
| 26018 | 0,7406 | +0,0719 | [0,0626; 0,0814] | 0,7983 | 0,7893 |
| 26019 | 0,7280 | +0,0593 | [0,0508; 0,0675] | 0,7913 | 0,7908 |

Uma segunda reamostragem de 1.000 amostras, feita após o treino com o artefato ONNX congelado, confirmou IC positivo para o F1, AUROC e AUPRC da seed primária. O artefato principal é a seed 26017, escolhida pelo melhor F1 de validação entre as três seeds do regularizador selecionado.

## Portão e limites

O portão passou porque todas as seeds superaram o baseline no teste, o limite inferior do IC de F1 ficou acima de zero em cada seed, nenhuma seed ficou mais de 0,01 abaixo do baseline na validação, AUROC não regrediu, a paridade ONNX passou e os dados não apresentaram vazamento temporal ou sobreposição de conversas.

O resultado **não** demonstra extração geral de fatos, recuperação por pergunta, abstenção, correção/esquecimento, personalização em português, isolamento de storage/cache multiusuário, resposta final de LLM ou economia de custo em produção. O dataset é inglês, encenado com personas e balanceado 1:1. A variação de F1 entre seeds também recomenda uma validação independente em português antes de uma versão mais ampla.

`VynCore 0.0-alpha.0` permanece um artefato de laboratório em `brain/`, sem importação pelo backend e sem deploy. O próximo portão científico é um conjunto em português anotado por duas pessoas e holdout longitudinal com mudança/correção de fatos, abstenção e esquecimento. A integração exige contrato separado; os dados pessoais continuam fora dos pesos.

## Artefatos auditáveis

- Métricas completas, thresholds e seeds: `local/models/vyncore/exp-msc-temporal-v1/report.json`.
- Intervalos pós-treino para seed primária: `local/models/vyncore/exp-msc-temporal-v1/posthoc_metrics.json`.
- ONNX e seu SHA-256: `local/models/vyncore/exp-msc-temporal-v1/vyncore_head.onnx`.
- Registro de versão, build e checksums: [`model-registry.json`](model-registry.json).
- Contrato de entrada e ordem dos 1.537 atributos: [`FEATURE_CONTRACT.json`](FEATURE_CONTRACT.json).

Fontes do encoder: [model card Qdrant, Apache-2.0](https://huggingface.co/Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q). O grafo é portátil via [ONNX Runtime C API](https://onnxruntime.ai/docs/get-started/with-c.html); isso não inclui o serving ou a política do Brain.
