# Publicação do frontend na Cloudflare

**Status: guia histórico, não usar para publicação atual.** `agents.md` define o
destino corrente do frontend estático como Netlify. Este arquivo foi preservado
como registro de uma preparação anterior para Cloudflare. O backend mantém a
raiz ACLClouds; não publique o frontend no Worker sem uma nova decisão explícita.

## Pacote histórico preparado em 12 de dezembro de 2026

- Raiz estática: `frontend/deploys/2026-12-12/cloudflare-upload-publish/`
- 69 arquivos, cerca de 8,9 MiB. Exclui a documentação interna, o GLB de 146 MB e os diretórios de deploy.
- Configuração Wrangler: `frontend/deploys/2026-12-12/wrangler-publish.jsonc`
- SHA-256: `frontend/deploys/2026-12-12/SHA256SUMS-publish.txt`

Na data da preparação, o destino planejado era o Worker `aivyn`. Os comandos e
artefatos abaixo não representam o destino vigente e podem estar desatualizados.

## Comandos históricos (não executar como deploy atual)

O painel deixou o envio de pasta travado. Para esta atualização, publique a pasta estática com o Wrangler, que envia somente os 69 arquivos do pacote preparado:

```powershell
pnpm dlx wrangler@4 deploy --config frontend/deploys/2026-12-12/wrangler-publish.jsonc
```

Na primeira utilização do Wrangler nesta máquina, autentique uma vez com permissões limitadas ao deploy de Workers:

```powershell
pnpm dlx wrangler@4 login --browser=false --use-keyring --scopes account:read workers_scripts:write
```

O comando mostra o link de autorização sem abrir o Chrome; abra esse link no navegador interno e aprove o acesso do Wrangler. Depois execute o deploy acima. A configuração aponta para o Worker `aivyn` e não declara alterações às Routes e aos domínios existentes.

Depois de qualquer deploy AIvyn, verifique `https://itsaivyn.com/`,
`https://itsaivyn.com/app/`, `https://itsaivyn.com/account/`,
`https://itsaivyn.com/help/`, `/privacy/` e `/terms/`, além dos hosts
`app.itsaivyn.com` e `help.itsaivyn.com`. Não publique nem verifique
`account.itsaivyn.com` como parte deste deploy: ele pertence ao projeto de
identidade. O frontend usa `config.js` para os hosts públicos da API; nenhum
segredo deve ser configurado no Worker estático.

## Backend separado

O backend está em `backend/deploys/2026-12-11/zips/aivyn-backend-2026-12-11.zip`. Extraia o conteúdo na raiz do servidor ACLClouds e inicie com `python main.py`. Configure os valores privados do `.env.example` no ambiente do servidor, especialmente `AIVYN_ALLOWED_ORIGINS`; não envie banco, logs, tokens ou chaves.
