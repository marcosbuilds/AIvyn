# Organização do workspace

**Reorganizado em 27/12/2026.** O checkout mantém um único repositório Git.
its AIvyn é o workspace da empresa; AIvyn e Brain continuam com ownership,
documentação e ciclos de entrega próprios.

## Árvore principal

```text
its-aivyn/
├── AGENTS.md
├── README.md
├── products/
│   └── aivyn/
│       ├── app/
│       │   ├── agent/
│       │   ├── scripts/
│       │   └── windows/
│       ├── backend/
│       ├── docs/
│       └── frontend/
├── research/
│   └── brain/
│       ├── data/
│       ├── docs/
│       ├── experiments/
│       ├── lab/
│       ├── models/
│       ├── runtime/
│       ├── services/
│       ├── skills/
│       └── tests/
├── shared/
├── tools/
└── local/                 # ignorado; sem material de deploy
```

O nome `its-aivyn/` representa a raiz conceitual do checkout. O caminho local
do repositório permanece o mesmo.

## AIvyn

- `products/aivyn/frontend/`: site e superfícies web; raiz de publicação
  definida em Netlify.
- `products/aivyn/backend/`: API e gateway; raiz de deploy definida em
  ACLClouds.
- `products/aivyn/app/windows/`: cliente WPF. `app/agent/` contém o agente
  local; scripts de produto ficam em `app/scripts/`.
- `products/aivyn/docs/`: arquitetura, decisões, experiência, marca, operação,
  segurança e documentação legal do produto.
- Os antigos READMEs de Android/iOS foram arquivados em
  `docs/archive/mobile/`; não há diretórios de clientes móveis disponíveis.

## Brain e Loran

- `research/brain/braincore/`: pacote Python ativo do runtime.
- `research/brain/runtime/rust/`: protótipo Rust de laboratório, separado do
  modelo e da produção.
- `research/brain/models/`: um diretório por modelo. `models/loran/` concentra
  contrato, plano, resultados, treino e avaliações de Loran.
- `research/brain/experiments/`: estudos organizados por benchmarks,
  avaliações, integrações, protocolos, baselines, fixtures e suporte.
- `research/brain/services/api/`: serviço HTTP da Brain, separado da API do
  produto.
- `research/brain/lab/`, `data/`, `docs/`, `skills/` e `tests/` mantêm suas
  responsabilidades próprias.
- Pesos, bases, logs e demais artefatos gerados ficam em `local/brain/`; os
  detalhes não são necessários para navegar ou importar o código versionado.

## Estado local e builds

- A virtualenv existente do backend foi preservada em
  `local/venvs/aivyn-backend/`.
- Dados e checkpoints locais da Brain foram preservados em `local/brain/`.
- Saídas locais de compilação Rust e Windows foram retiradas das árvores de
  código e guardadas sob `local/build-artifacts/`.
- Caches Python foram centralizados em `local/cache/`. Saídas futuras devem
  continuar fora das pastas de código.
- `local/` é ignorado pelo Git e nunca é uma fonte de deploy.

## Git e publicação

O checkout local não é um repositório Brain aninhado. Um checkpoint global pode
conter mudanças de ambos os projetos, mas a publicação de AIvyn e Brain deve
usar os respectivos repositórios públicos e mudanças revisadas apenas do
projeto correspondente. Não envie um commit global misto como se pertencesse a
um único projeto.

Artefatos de deploy do produto ficam sob
`products/aivyn/backend/deploys/<data>/` e
`products/aivyn/frontend/deploys/<data>/`. A presença de código ou artefato
local não comprova integração nem publicação.
