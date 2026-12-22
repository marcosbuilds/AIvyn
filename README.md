# aivyn

AI that helps you Visualize Your Mind.

![Ilustração em aquarela sobre continuidade entre computador, telefone e caderno](docs/brand/illustrations/aivyn-workspace-continuity.png)

aivyn aproxima dispositivos e capacidades por uma conexão autorizada. O PC decide se aprova cada novo dispositivo. O backend tem raiz de deploy no ACLClouds; o frontend é estático e tem destino Netlify conforme `agents.md`.

## Estrutura

- `agents.md` — regras do projeto e critérios de verificação.
- `backend/` — raiz independente do servidor ACLClouds. Contém `main.py`, dependências, gateway, integrações, estado de execução e testes.
- `frontend/` — raiz independente do site/PWA Netlify. Contém as superfícies
  `index.html`, `account/`, `app/` e `help/`, além de assets, manifest e
  configuração da origem do backend.
- `app/` — fontes dos clientes Windows, Android e iOS, agente local e scripts.
- `brain/` — laboratório experimental do Brain para Vyn; o pacote Python ativo
  fica em `brain/vynbrain/` e o legado textual foi separado em
  `brain/experiments/baselines/v04/`. Não é raiz de deploy nem está conectado
  ao fluxo de produção. A auditoria de conversão está em
  `brain/docs/architecture/v04-migration-audit.md`.
  O diretório brain/runtime contém um protótipo Rust inativo; o runtime canônico continua em brain/vynbrain/.
- `local/` — estado de máquina ignorado pelo Git: modelos, runtimes, caches,
  logs, bancos, prévias e arquivos preservados.
- `shared/` — contratos mínimos realmente universais entre backend e app.
- `docs/` — decisões de arquitetura que não pertencem a um deploy específico.

Os assets oficiais de marca ficam separados por símbolo circular, wordmark e
mascote em `frontend/assets/brand/`; as fontes originais recebidas são
preservadas em `docs/brand/assets/`.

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

O destino atual do frontend é Netlify. Os registros e guias de Cloudflare em
`docs/operations/` registram uma topologia anterior; não mudam o alvo definido
em `agents.md`. O `frontend/config.js` aponta para a API canônica e o backend
aceita as origens permitidas por `AIVYN_ALLOWED_ORIGINS`.

O histórico de conversa é fonteado pelo backend e fica no banco ativo até a
pessoa apagá-lo. Memória pessoal é separada e exige confirmação explícita. A
implementação local usa SQLite e não está pronta para produção sem PostgreSQL,
volume persistente e plano testado de backup/restauração.

## Desenvolvimento local

```powershell
app\scripts\bootstrap.ps1
app\scripts\start-orbit.ps1
app\scripts\start-desktop-agent.ps1
```

Para manter a prévia web local com conta isolada, siga
`backend/scripts/start_local_login_sandbox.ps1`. Não use o banco de sandbox para
deploy.

Para a IA local opcional, use `app\scripts\install-local-ai.ps1` e `app\scripts\start-local-ai.ps1`. Os arquivos baixados ficam em `local/` e não entram nos ZIPs de publicação.

Para verificar o Brain, execute a suíte a partir de `brain/` usando
`..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
O contrato de integração e os limites atuais ficam em
`docs/architecture/brain-integration.md`; experimentos sintéticos e sua
transcrição ficam em `brain/experiments/e25/`, `brain/experiments/e26/` e
`brain/experiments/e27/`; a regressão do parser de estilo está em
`brain/experiments/e28-style-paraphrase-regression.md`.

O terminal local do Brain é iniciado por `app\scripts\start-brain-lab.ps1`.
Ele envia o pacote preparado pelo Brain ao cliente NVIDIA configurado no
backend e só abre o Chrome com perfil isolado quando uma tarefa pede navegação.
VynCore alfa fica restrito à atribuição experimental de persona; não gera
respostas de conversa. Os detalhes e limites estão em `brain/lab/README.md`.

## Verificação

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
```

Para o Brain, execute a partir de `brain/` com `..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
Para compilar o cliente Windows, use `dotnet build app\windows\Aivyn.Windows.csproj`.


