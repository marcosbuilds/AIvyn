# Deploy e ambientes

## Estado observado no projeto de origem

O README do pacote Orbit/aivyn descreve frontend estático publicado no Worker/Pages da Cloudflare e backend/gateway executado em ACLClouds. O agente Windows é distribuído separadamente. Isso descreve o pacote analisado, não garante que todos os ambientes estejam atualmente publicados ou operacionais.

Em 11 de dezembro de 2026, o Worker `aivyn` já possui os hosts raiz e `www`, e
a zona Cloudflare possui CNAMEs para `app`, `account`, `help` e `api`. As três
Routes de superfície (`app/*`, `account/*` e `help/*`) também estão vinculadas
ao Worker; isso eliminou o `522` observado nesses hosts.
O backend publicado no ACLClouds ainda é uma versão antiga: o hostname direto
responde `/api/health`, mas não expõe as rotas atuais de cadastro. O alias
`api.itsaivyn.com` retornou `404 page not found` no health check por diferença
de Host na origem.

## Direção

- Separar desenvolvimento, staging e produção.
- Manter segredos fora do frontend e do Git.
- Builds reproduzíveis e artefatos identificados por versão/commit.
- Deploys com health checks e rollback.
- Migrações de banco versionadas e testadas.
- Backup e restore documentados.
- CDN e cache sem expor respostas privadas.

## Frontend na Cloudflare

O frontend estático/PWA deste projeto é publicado no Worker/Pages da Cloudflare. Não colocar credenciais, tokens ou lógica privilegiada no frontend.

## Backend

Escolher hospedagem considerando WebSocket, filas, execução assíncrona, armazenamento persistente, observabilidade, região, custo, backup e requisitos de privacidade.

Para o pacote ACLClouds desta etapa, extrair o ZIP do backend na raiz do
servidor, configurar `AIVYN_ALLOWED_ORIGINS` com as origens públicas do
frontend e manter `api.itsaivyn.com` apontando para o hostname fornecido pelo
ACLClouds. O ZIP não inclui banco local, logs, chaves, certificados ou tokens.
Depois do upload, confirmar o processo na porta pública HTTPS/443 e resolver o
aceite de Host no proxy/origem antes do teste de cadastro.

O frontend estático deste projeto é publicado no Cloudflare Pages/Worker.
No deploy manual do Worker/Pages, publicar a pasta `frontend/` inteira. O
`index.html` raiz redireciona `account.itsaivyn.com/`, `app.itsaivyn.com/` e
`help.itsaivyn.com/` para `/account/`, `/app/` e `/help/`; isso mantém os links
entre superfícies corretos mesmo usando um único artefato estático. Se for
Worker, reproduzir os cabeçalhos de `frontend/_headers` no Worker e
garantir proxy de WebSocket para `/ws/mobile` no API host.

## Pacotes desta etapa

Os artefatos ficam separados por data:

- `frontend/deploys/2026-12-10/` — pacote do Worker, sem `.taste-skill`,
  prints, caches ou o GLB-fonte de 146 MB. O `aivyn-mascot.png` é incluído
  apenas porque o botão de login o usa; a proteção possível no navegador é
  dissuasória, não uma garantia contra cópia ou captura.
- `backend/deploys/2026-12-11/zips/aivyn-backend-2026-12-11-v2.zip` — ZIP ACLClouds atual com `main.py`, `gateway/`,
  `integrations/`, `requirements.txt` e arquivos de inicialização, sem banco,
  logs, certificados, tokens, chaves ou `.venv`.
- `frontend/deploys/2026-12-11/aivyn-project-light-2026-12-11-v4.zip` — pacote leve
  de análise do projeto, com `frontend/`, `backend/`, `shared/`, `docs/` e
  instruções, sem `app/`, caches, logs, `.venv`, deploys anteriores, prints,
  `.taste-skill`, dependências vendorizadas de 3D ou arquivos `.glb`.

Antes de promover: rodar os testes do backend, verificar as rotas públicas e
compactas no navegador e confirmar que apenas os assets públicos aprovados
estão no pacote. Depois do upload, validar o domínio canônico e a URL do Worker,
porque uma versão anterior pode continuar no cache do navegador ou do service
worker.

## Desktop

Assinatura, atualização, verificação de integridade e rollback do agente precisam fazer parte do desenho de distribuição.


