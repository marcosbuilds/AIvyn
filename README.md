# aivyn

AI that helps you Visualize Your Mind.

aivyn aproxima celular e PC por uma ponte segura. O celular solicita a conexão; o PC decide se aprova ou não. O backend roda no ACLClouds e o frontend estático é publicado no Worker/Pages da Cloudflare\.

## Estrutura

- `agents.md` — regras do projeto e critérios de verificação.
- `backend/` — raiz independente do servidor ACLClouds. Contém `main.py`, dependências, gateway, integrações, estado de execução e testes.
- `frontend/` — raiz independente do site/PWA Cloudflare. Contém as superfícies
  `index.html`, `account/`, `app/` e `help/`, além de assets, manifest e
  configuração da origem do backend.
- `app/` — agente Windows instalável e recursos locais, incluindo o runtime opcional de IA.
- `shared/` — contratos mínimos realmente universais entre backend e app.
- `docs/` — decisões de arquitetura que não pertencem a um deploy específico.

## Deploys

Cada pacote tem a própria história de publicação:

```text
backend/deploys/YYYY-MM-DD/zips/aivyn-backend-YYYY-MM-DD.zip
frontend/deploys/YYYY-MM-DD/zips/aivyn-frontend-YYYY-MM-DD.zip
```

O ZIP do backend é extraído diretamente na raiz do servidor ACLClouds e iniciado com:

```text
python main.py
```

O frontend é publicado como arquivos estáticos no Netlify ou no Worker/Pages da
Cloudflare. No domínio `itsaivyn.com`, as superfícies `app`, `account` e `help`
usam Routes do Worker e o `index.html` raiz encaminha cada hostname para sua
pasta. Ele usa `frontend/config.js` para apontar para o backend ACLClouds; o
backend aceita as origens públicas por `AIVYN_ALLOWED_ORIGINS` e protege o
pareamento com código temporário + aprovação no PC.

## Desenvolvimento local

```powershell
app\scripts\bootstrap.ps1
app\scripts\start-orbit.ps1
app\scripts\start-desktop-agent.ps1
```

Para a IA local opcional, use `app\scripts\install-local-ai.ps1` e `app\scripts\start-local-ai.ps1`. Os arquivos baixados ficam em `app/` e não entram nos ZIPs de publicação.

## Verificação

```powershell
Set-Location backend
..\app\.venv\Scripts\python.exe -m pytest -q
```

