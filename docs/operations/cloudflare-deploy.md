# Publicação do frontend na Cloudflare

O destino do frontend é o Worker `aivyn` na conta Cloudflare do projeto. O backend continua no ACLClouds e não entra neste pacote.

## Pacote pronto

- `frontend/deploys/2026-12-11/zips/aivyn-frontend-2026-12-11-final.zip`
- SHA-256 em `frontend/deploys/2026-12-11/SHA256SUMS.txt`

O ZIP contém o conteúdo de `frontend/` com caminhos relativos preservados. Não inclui caches, `.taste-skill`, deploys antigos, modelos, logs, banco ou segredos.

## Publicar

1. Abra o painel Cloudflare e selecione **Workers & Pages**.
2. Abra o Worker `aivyn` em **Production**.
3. Crie uma nova versão/deploy e envie o conteúdo do ZIP, extraído na raiz do Worker.
4. Preserve as Routes existentes para `itsaivyn.com/*`, `www.itsaivyn.com/*`, `app.itsaivyn.com/*`, `account.itsaivyn.com/*` e `help.itsaivyn.com/*`.
5. Publique e verifique `https://itsaivyn.com/`, `/app/`, `/account/` e `/help/`.
6. Confira no navegador compacto e no desktop. O frontend usa `frontend/config.js` para os hosts públicos da API; nenhum segredo deve ser configurado no Worker estático.

## Backend separado

O backend está em `backend/deploys/2026-12-11/zips/aivyn-backend-2026-12-11.zip`. Extraia o conteúdo na raiz do servidor ACLClouds e inicie com `python main.py`. Configure os valores privados do `.env.example` no ambiente do servidor, especialmente `AIVYN_ALLOWED_ORIGINS`; não envie banco, logs, tokens ou chaves.
