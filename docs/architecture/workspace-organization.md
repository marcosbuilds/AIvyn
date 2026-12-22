# Organização do workspace

## Limites

```text
backend/    servidor e raiz de deploy ACLClouds
frontend/   site estático e raiz de deploy Netlify
app/        clientes Windows/Android/iOS, agente local e scripts
brain/      runtime de pesquisa e laboratório do Brain; sem deploy ou import em produção
shared/     contratos pequenos compartilhados
docs/       arquitetura, decisões, marca, operação e segurança
tools/      ferramentas de manutenção agrupadas por responsabilidade
local/      estado ignorado da máquina; nunca é fonte de deploy
```

Cada diretório de código guarda somente o material necessário para construir
ou operar aquela superfície. Modelos, runtimes, bancos, logs, caches, prévias e
arquivos históricos preservados ficam em `local/`, separados do código e do
Git.

## Frontend

- `styles/`: folhas de estilo compartilhadas.
- `scripts/`: scripts compartilhados do site.
- `moments/`: runtime e módulos de momentos visuais.
- `assets/brand/`, `assets/icons/` e `assets/watercolor/`: arte ativa usada
  pelo site.
- `account/`, `app/`, `help/`, `privacy/`, `signup/` e `terms/`: superfícies
  de página, cada uma com seus arquivos específicos.
- `deploys/<data>/`: somente artefatos históricos de publicação.

## Aplicativos

- `app/windows/`: cliente WPF, com `assets/`, `models/` e `services/`.
- `app/android/`: área reservada para o cliente Android.
- `app/ios/`: área reservada para o cliente iOS.
- `app/agent/`: agente local que mantém a aprovação final no PC.
- `app/scripts/`: comandos de bootstrap e operação local.

O ambiente Python canônico fica em `backend/.venv`; nenhum ambiente virtual,
modelo ou runtime é necessário dentro de `app/`.

## Preservação

Durante a reorganização, nada pesado foi descartado. Artefatos locais foram
movidos para `local/archives/`, caches para `local/cache/`, prévias para
`local/previews/`, dados para `local/data/`, logs para `local/logs/`, modelos
para `local/models/` e runtimes para `local/runtime/`.
