# Organização do workspace

**Estado observado em 27/12/2026.** O checkout usa um único repositório Git
raiz para AIvyn e a pasta de trabalho `brain/`; os repositórios públicos são
separados. Portanto, commits do checkout não devem ser enviados diretamente
como se fossem commits exclusivos de um dos projetos. A publicação de cada
projeto precisa selecionar e revisar somente seu conteúdo.

`its AIvyn` é o nome da empresa/workspace. `AIvyn` é a plataforma; `Brain` é
um projeto independente de runtime e pesquisa; `Loran` é o primeiro modelo do
Brain planejado para o lançamento da plataforma, sem promoção até passar pelos
gates de qualidade e integração.

## Limites

```text
backend/    servidor e raiz de deploy ACLClouds
frontend/   site estático e raiz de deploy Netlify
app/        cliente Windows prioritário; áreas mobile não são prioridade atual
brain/      projeto Brain: runtime e laboratório; sem deploy ou import em produção
shared/     contratos pequenos compartilhados
docs/       arquitetura, decisões, marca, operação e segurança
tools/      ferramentas de manutenção agrupadas por responsabilidade
local/      estado ignorado da máquina; nunca é fonte de deploy
```

Cada diretório de código deve guardar somente o material necessário para
construir ou operar aquela superfície. O checkout ainda contém saídas de build
e estado local em algumas subárvores; sua presença não é uma decisão de
arquitetura. Identifique ownership e regras de ignore antes de removê-las ou
movê-las para `local/`.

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
