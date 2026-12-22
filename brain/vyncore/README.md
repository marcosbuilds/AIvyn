# VynCore

VynCore é o primeiro cabeçote de decisão treinável do Brain. Ele não gera linguagem: recebe um vetor que representa a fala atual, o histórico anterior do mesmo falante e um fato candidato; retorna um escore de atribuição de persona.

O nome da versão experimental inicial é **VynCore 0.0-alpha.0**. A versão descreve um ganho medido para esta tarefa e benchmark; ela não declara estabilidade geral nem prontidão para produção. O hash de build identifica os bytes do bundle e muda quando o artefato é compilado. Uma compilação nova, por si só, não cria uma versão nova do modelo.

## Contrato de dados

- O encoder MiniLM multilíngue permanece congelado.
- O cabeçote logístico binário foi treinado em NumPy com falas humanas de pesquisa do Multi-Session Chat (MSC), sessões 2–3.
- Fatos pessoais permanecem fora dos pesos. O modelo não recebe `owner_id`, não mantém estado e não chama agentes ou ferramentas.
- O código de preparação registra histórico anterior, fala atual e origem temporal do rótulo. Fatos negativos vêm do outro falante e de turnos anteriores.
- O serving precisa obter o usuário autenticado no servidor, recuperar só a memória desse usuário, montar o contrato de features e chamar um runtime ONNX compartilhado. Não criar uma cópia dos pesos por conta.

## Bundle e serving

O bundle de inferência contém o encoder ONNX quantizado e seu tokenizador, mais `vyncore_head.onnx` (6.625 bytes). O cabeçote recebe um tensor `float32` `[N,1537]` com esta ordem:

1. embedding L2 normalizado do contexto (`prior_history` + `current_turn`), 384 valores;
2. embedding L2 normalizado do candidato, 384 valores;
3. diferença absoluta entre os dois vetores, 384 valores;
4. produto elemento a elemento entre os dois vetores, 384 valores;
5. similaridade cosseno, 1 valor.

O resultado é uma probabilidade `[N,1]`. O grafo ONNX não inclui autenticação, recuperação da memória, política, agentes, tokenização ou autorização de escrita. O caminho recomendado é Python para pesquisa/treino offline e um serviço nativo compartilhado com ONNX Runtime para inferência; o runtime recebe uma chamada por operação, sem iniciar Python para cada pessoa. A integração com backend permanece fora deste pacote de pesquisa.

## Treinar e reproduzir

Os dados e pesos ficam em `local/`, fora do Git e dos artefatos de deploy. A preparação usa o arquivo oficial `msc_v0.1.tar.gz`, hash registrado no manifesto. Na pasta `brain/`, com o ambiente isolado e dependências de `requirements-training.txt` instaladas:

```powershell
python vyncore/prepare_msc.py --msc-root ../local/data/msc/extracted --output ../local/data/vyncore/msc
python vyncore/train.py --data ../local/data/vyncore/msc --output ../local/models/vyncore/exp-msc-temporal-v1 --encoder-cache ../local/runtime/fastembed-cache --batch-size 512 --bootstrap-samples 2000
python -m unittest discover -s vyncore -p test_protocol.py -v
```

O script só lê o teste depois de selecionar encoder congelado, regularização, thresholds e três seeds com `train`/`valid`. A avaliação primária e os limites de alegação estão em [`RESULTS.md`](RESULTS.md); o artefato local, seu SHA-256 e a revisão de bundle estão no registro de versão.

## Fontes

- MSC, conversas humanas multi-sessão: [artigo ACL 2022](https://aclanthology.org/2022.acl-long.356/) e [página de dados ParlAI](https://parl.ai/projects/msc/).
- Encoder utilizado: [Qdrant MiniLM ONNX quantizado, Apache-2.0](https://huggingface.co/Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q).
- Portabilidade de inferência: [ONNX Runtime C API](https://onnxruntime.ai/docs/get-started/with-c.html).
