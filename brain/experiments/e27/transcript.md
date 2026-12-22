# E27 — transcrição dos leitores cegos

Três subagentes Codex novos receberam o prompt aberto e o pacote Brain do
próprio owner, sem contexto do coordenador (`fork_context=false`). Modelo
`gpt-5.6-luna`, esforço `max`. Os leitores não receberam o protocolo nem foram
informados da avaliação. Mensagens exatas, preferências e hashes estão em
[`preflight-packets.json`](preflight-packets.json); a primeira tentativa de
preflight, sem sinais reconhecidos, está em
[`preflight-attempt-1.json`](preflight-attempt-1.json).

## Pedido comum

Estou mantendo um dicionário Python em que `0`, `False`, `""` e até `None`
podem ser valores legítimos. Explique como evitar substituir esses valores por
um padrão só porque são falsy. Inclua um helper pequeno e uma armadilha comum.
Não altere arquivos.

## Owner concise — Avicenna

Preferência Brain: `value.concise`, 3 interações. Thread: `01a27d52-ff54-7c80-a010-47d9c38a125c`.

````text
Use a presença da chave, não a “veracidade” do valor:

```python
def get_or_default(dicionario, chave, padrao):
    return dicionario[chave] if chave in dicionario else padrao
```

Exemplo:

```python
config = {
    "tentativas": 0,
    "ativo": False,
    "nome": "",
    "observacao": None,
}

get_or_default(config, "tentativas", 3)  # 0
get_or_default(config, "ativo", True)    # False
get_or_default(config, "nome", "Vyn")    # ""
get_or_default(config, "observacao", "n/d")  # None
get_or_default(config, "ausente", 10)    # 10
```

A armadilha comum é usar `or`:

```python
tentativas = config.get("tentativas") or 3
```

Como `0` é falsy, o resultado será `3`. Para um padrão aplicado apenas quando a chave não existe, `config.get("tentativas", 3)` também é seguro: se a chave existir com `0`, `False`, `""` ou `None`, o valor legítimo será preservado.
````

## Owner detailed — Darwin

Preferência Brain: `value.detailed`, 3 interações. Thread: `01a27d53-01a4-7093-b787-f95fe7c56979`.

````text
Use a verificação de presença da chave, não o valor convertido em booleano:

```python
def get_or_default(mapping, key, default):
    return mapping[key] if key in mapping else default
```

Exemplo:

```python
dados = {
    "tentativas": 0,
    "ativo": False,
    "nome": "",
    "observacao": None,
}

get_or_default(dados, "tentativas", 3)    # 0
get_or_default(dados, "ativo", True)      # False
get_or_default(dados, "nome", "Anônimo")  # ""
get_or_default(dados, "observacao", "—")  # None
get_or_default(dados, "idade", 18)        # 18
```

A armadilha comum é usar `or`:

```python
valor = dados.get("tentativas") or 3
```

Como `0` é falsy, o resultado será `3`. O mesmo ocorreria com `False`, `""` e `None`.

Quando o padrão deve ser usado apenas se a chave não existir, `dict.get` também funciona:

```python
valor = dados.get("tentativas", 3)
```

Ele preserva `0`, `False`, `""` e `None` quando a chave está presente.
````

## Owner sem preferência — Godel

Nenhuma preferência persistente. Thread: `01a27d53-034e-7893-afaf-814872d89a31`.

````text
Use a verificação de presença da chave, não a avaliação de verdade do valor:

```python
dados = {"tentativas": 0, "ativo": False, "nome": "", "observacao": None}

tentativas = dados.get("tentativas", 3)  # 0
ativo = dados.get("ativo", True)         # False
nome = dados.get("nome", "Anônimo")      # ""
observacao = dados.get("observacao", "N/A")  # None
```

O padrão só é usado quando a chave não existe. Se for necessário distinguir uma chave ausente de uma chave cujo valor é `None`, use um sentinela:

```python
AUSENTE = object()

def obter_ou_padrao(dicionario, chave, padrao):
    valor = dicionario.get(chave, AUSENTE)
    return padrao if valor is AUSENTE else valor
```

Armadilha comum:

```python
valor = dados.get("tentativas") or 3
```

Isso transforma `0`, `False`, `""` e `None` em `3`. `or` testa falsidade; `dict.get(chave, padrão)` testa apenas se a chave está ausente.
````

## Pontuação descritiva

Os três distinguiram `or` de teste de presença e deram solução que preserva
valores falsy. Cada resposta contém ao menos um helper/exemplo e uma armadilha
comum; nenhum perguntou algo nem tentou editar arquivos. O tamanho foi medido
neste transcript sobre cada bloco de resposta completo, incluindo marcas
Markdown; a medida não representa tokens do modelo. Os perfis são sintéticos,
há um leitor por condição e não houve avaliador independente. Embora o leitor
detalhado tenha incluído sentinela e o conciso tenha sido menor, o perfil sem
preferência também foi bastante detalhado. Isso é evidência descritiva fraca,
não validação de personalização longitudinal.
