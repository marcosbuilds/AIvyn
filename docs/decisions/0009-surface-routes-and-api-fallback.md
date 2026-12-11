# 0009 — Routes de superfície e fallback de API

Status: accepted  
Owner: Marcos  
Date: 2026-12-11

## Contexto

Os registros DNS de `app`, `account` e `help` já apontavam para o Worker, mas
sem uma Route própria esses hosts retornavam `522`. Depois da criação das
Routes, o Worker passou a responder, porém o artefato publicado ainda era uma
versão antiga que entregava a home pública em todos os hostnames e não continha
as pastas atuais de superfície. O cadastro também não podia depender de um
alias de API que ainda retornava `404` por diferença de Host no ACLClouds.

## Decisão

- Manter o frontend em um artefato estático único, publicado manualmente.
- Vincular `app.itsaivyn.com/*`, `account.itsaivyn.com/*` e
  `help.itsaivyn.com/*` ao Worker `aivyn`.
- Usar o `index.html` raiz como encaminhamento de hostname para `/app/`,
  `/account/` e `/help/`; os links entre superfícies usam `config.js` e
  `site.js` para manter os hostnames separados.
- Tentar primeiro `https://api.itsaivyn.com` e aceitar o hostname direto do
  ACLClouds como fallback durante a transição. Respostas `404`, `405` e `5xx`
  do primeiro alias não devem impedir a tentativa do próximo endpoint.
- Não publicar frontend no ACLClouds. Ele continua sendo somente backend de
  continuidade até o deploy manual da versão atual e a correção de Host/CORS.

## Consequências

O DNS e a Route podem estar corretos antes que o conteúdo publicado esteja
atualizado. Por isso a verificação precisa separar: resolução/execução da
Route, existência dos arquivos de superfície, e health/CORS da API. O frontend
não contém segredos; o backend recebe as origens por `AIVYN_ALLOWED_ORIGINS`.

## Verificação

- Cloudflare: três Routes visíveis e vinculadas ao Worker `aivyn`.
- Público: raiz, `www`, `app`, `account` e `help` respondem; o artefato antigo
  ainda precisa ser substituído pelo `frontend/` atual para servir cada pasta.
- ACLClouds: hostname direto `/api/health` responde `200`; o alias canônico
  ainda requer aceite de Host/rewrite na origem.
