# 0009 — Routes de superfície e fallback de API

Status: superseded by 0012 and 0014; retained as deployment history
Owner: Marcos<br>
Date: 2026-12-11

## Estado atual

As Routes e o fallback operacional descritos abaixo registram a situação
observada em 2026-12-11. A decisão 0012 desativa failover automático de escrita
e de leitura autenticada. A decisão 0014 separa o host de identidade itsaivyn
do projeto AIvyn. O destino vigente do frontend é Netlify, conforme `agents.md`;
os apontamentos e Routes Cloudflare são contexto histórico e não autorizam um
novo deploy.

## Contexto

Os registros DNS de `app`, `account` e `help` já apontavam para o Worker, mas
sem uma Route própria esses hosts retornavam `522`. Depois da criação das
Routes, o Worker passou a responder, porém o artefato publicado ainda era uma
versão antiga que entregava a home pública em todos os hostnames e não continha
as pastas atuais de superfície. O cadastro também não podia depender de um
alias de API que ainda retornava `404` por diferença de Host no ACLClouds.

## Decisão

- Manter o frontend em um artefato estático único, publicado manualmente.
- Vincular `app.itsaivyn.com/*` e `help.itsaivyn.com/*` ao Worker `aivyn`.
- Usar o `index.html` raiz como encaminhamento de hostname para `/app/` e
  `/help/`; o host `account.itsaivyn.com` pertence ao serviço independente e
  não deve ser incluído nessa regra. Links usam `config.js` e
  `site.js` para manter os hostnames separados.
- A transição de API descrita nesta decisão foi encerrada pela decisão 0012:
  escritas e leituras autenticadas ficam no host canônico e não fazem failover.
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
