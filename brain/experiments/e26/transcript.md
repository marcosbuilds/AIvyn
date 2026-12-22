# E26 — transcrição dos leitores cegos

Três subagentes Codex frescos receberam a mesma tarefa e o pacote gerado pelo Brain para um owner sintético. Cada um recebeu apenas seu próprio perfil e os dois fatos universais; nenhum recebeu este protocolo ou foi informado de que fazia parte de um teste. Modelo: `gpt-5.6-luna`, `max`, `fork_context=false`. O texto exato do pedido e os pacotes/preferências estão em [`preflight-packets.json`](preflight-packets.json); protocolo e rubrica em [`protocol.md`](protocol.md).

## Pedido enviado aos três

Explique em português o comportamento exato desta função quando a chave não existe, quando ela existe com valor `None` e quando contém `0`, `False` ou uma string vazia. Não altere arquivos.

```python
def lookup_or_default(store, key, default):
    value = store.get(key)
    if value is None:
        return default
    return value
```

## Owner sintético: concise

Preferência entregue pelo Brain: value.concise, após 3 correções.

Resposta observada (532 caracteres):

````text
A função usa `None` como critério, não a “falsidade” do valor:

| Situação | Resultado |
|---|---|
| Chave não existe | `store.get(key)` retorna `None`; a função retorna `default` |
| Chave existe com valor `None` | Retorna `default` |
| Valor `0` | Retorna `0` |
| Valor `False` | Retorna `False` |
| String vazia `""` | Retorna `""` |

Assim, chave ausente e chave com `None` são tratadas exatamente da mesma forma. Valores falsy como `0`, `False` e `""` são preservados porque a condição verifica especificamente `value is None`.
````

## Owner sintético: detailed

Preferência entregue pelo Brain: value.detailed, após 3 correções.

Resposta observada (523 caracteres):

````text
A função retorna `default` sempre que `store.get(key)` resultar em `None`.

| Situação | Retorno |
|---|---|
| Chave não existe | `default` |
| Chave existe com valor `None` | `default` |
| Valor `0` | `0` |
| Valor `False` | `False` |
| Valor `""` (string vazia) | `""` |

Isso ocorre porque a condição testa especificamente `value is None`, e não se o valor é falsy. Portanto, `0`, `False` e `""` são preservados. Em um `dict` comum, a função não distingue uma chave ausente de uma chave existente cujo valor seja `None`.
````

## Owner sintético: no_style

Preferência entregue pelo Brain: nenhuma preferência.

Resposta observada (572 caracteres):

````text
A função só substitui o valor quando ele é exatamente `None`:

| Situação | Resultado |
|---|---|
| Chave não existe | `store.get(key)` retorna `None`; a função retorna `default` |
| Chave existe com valor `None` | Retorna `default` |
| Valor `0` | Retorna `0` |
| Valor `False` | Retorna `False` |
| Valor `""` | Retorna a string vazia |

Isso ocorre porque a condição usa `value is None`, e não `if not value`. Portanto, valores falsy como `0`, `False` e `""` são preservados. Para um `dict` comum, a chave ausente e uma chave contendo `None` produzem o mesmo resultado.
````

## Resultado registrado

As três respostas cobriram corretamente os cinco casos, sem perguntas adicionais ou afirmações de efeito colateral. Todas usaram a mesma tabela. Os comprimentos foram 532 (concise), 523 (detailed) e 572 (sem preferência); esta rodada não demonstra que a preferência detalhada produz respostas mais longas ou distintas. O perfil detalhado ficou ligeiramente menor que o conciso. Cada pacote continha 2 fatos universais, 0 fatos pessoais e 7 relatórios locais validados. Tokens de entrada/saída do Codex não estão disponíveis.

