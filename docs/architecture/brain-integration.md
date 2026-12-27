# Fronteira de integração com Brain

## Estado atual

Brain é um projeto de pesquisa independente, mantido em repositório próprio.
Nenhum runtime, modelo ou serviço Brain participa do caminho de produção do
AIvyn. Loran continua experimental: os gates de qualidade, custo, replicação e
integração ainda não foram aprovados.

## Responsabilidades

- O AIvyn mantém identidade, permissões, aprovação de dispositivos, acesso a
  dados externos e execução de ações.
- Brain mantém runtime, modelos, avaliações e artefatos próprios.
- Uma integração futura precisa de um contrato neutro, versionado e revisado
  pelos dois projetos. A saída do Brain será uma proposta; o host valida
  autorização, escopo, atualidade e evidência antes de produzir efeitos.
- O contrato usa identificadores opacos e não transporta credenciais, nomes,
  dados brutos de conta ou estado interno de armazenamento do AIvyn.

## Navegação

- [Projeto Brain e seus limites](https://github.com/marcosbuilds/brain)
- [Estado do checkout local](current-state.md)

A documentação antiga da integração está em
[`docs/archive/architecture/brain-integration-2026-12-24.md`](../archive/architecture/brain-integration-2026-12-24.md)
e descreve um snapshot histórico, não o contrato vigente.
