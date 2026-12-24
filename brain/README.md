# Brain Lab

**Estado:** pesquisa local; não está integrado ao backend, aos clientes ou aos
artefatos de deploy.

`brain/` é a raiz do laboratório. `vynbrain/` é o runtime Python canônico
ativo; `runtime/` contém um protótipo Rust do Brain Runtime, mantido separado.
Loran é a identidade planejada do modelo neural; esse protótipo não tem pesos
próprios do Loran. Os caminhos de laboratório não representam capacidade de
produção.

## Onde procurar

- [Fronteira com o produto](../docs/architecture/brain-integration.md)
- [Resultados e limites de pesquisa](docs/research/results.md)
- [Protocolo experimental](docs/research/protocol.md)
- [Terminal Brain Lab](lab/README.md)
- [Brain Runtime Rust Lab](runtime/README.md)
- [Auditoria do baseline v0.4](docs/architecture/v04-migration-audit.md)

`experiments/baselines/v04/` preserva a implementação textual antiga para
comparação. Não é o runtime ativo. Modelos, bancos e resultados locais ficam em
`local/`, fora do Git e fora de deploy.

## Verificação local

No PowerShell, a partir desta pasta:

```powershell
..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\backend\.venv\Scripts\python.exe -m unittest discover -s experiments\baselines\v04\tests -v
```

Na revisão de 24/12/2026, passaram 262 testes do runtime Python e 38 testes do
baseline. A suíte atual não valida o protótipo Rust nem prova qualidade geral,
desempenho em português ou integração com o produto.

O relatório E32 registra 310 testes em 22/12/2026. Esse total histórico não foi
reproduzido pelos comandos acima; o escopo da contagem anterior permanece sem
reconciliação. Para resultados de um benchmark de recuperação Rust, consulte
[runtime Rust de laboratório](runtime/README.md) e confira a data e o artefato usado.
