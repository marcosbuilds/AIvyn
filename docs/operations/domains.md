# Domínios e subdomínios

Domínio principal informado: `itsaivyn.com`.

## Snapshot de infraestrutura observado em 11/12/2026

Este snapshot de DNS/Routes é histórico. O destino vigente do frontend estático
é Netlify, conforme `agents.md`; o registro DNS atual precisa ser confirmado no
provedor antes de qualquer operação.

| Hostname | Responsabilidade | Estado |
|---|---|---|
| `itsaivyn.com` | Site público e institucional | Worker `aivyn` vinculado |
| `www.itsaivyn.com` | Alias do site público | Worker `aivyn` vinculado |
| `app.itsaivyn.com` | Aplicação autenticada principal | CNAME proxied para `aivyn.ma1rcoswork.workers.dev` + Route `app.itsaivyn.com/*` → `aivyn` |
| `api.itsaivyn.com` | API pública da plataforma | CNAME proxied para `orbit-8781dee9.aclclouds.online`; origem ainda precisa aceitar o Host canônico |
| `download.itsaivyn.com` | Distribuição e atualização do aplicativo | Planejado |
| `help.itsaivyn.com` | Ajuda e documentação pública | CNAME proxied para `aivyn.ma1rcoswork.workers.dev` + Route `help.itsaivyn.com/*` → `aivyn` |
| `status.itsaivyn.com` | Estado operacional dos serviços | Planejado |
| `account.itsaivyn.com` | Serviço de identidade itsaivyn independente do AIvyn | Snapshot de 11/12 ainda o encaminhava ao Worker `aivyn`; destino deve ser migrado/confirmado no projeto itsaivyn |
| `mail.itsaivyn.com` | Atalho para a caixa de entrada | Reservado; só anunciar após SMTP, recebimento e envio testados |

## Evidência de DNS e Routes em 11 de dezembro de 2026

O painel citado abaixo é histórico. Em 14/12/2026, o usuário confirmou que o
serviço de identidade itsaivyn pertence a um projeto separado; portanto, a Route
de `account.itsaivyn.com` para o Worker AIvyn não é o destino desejado. Uma
visita ao host público mostrou a página AIvyn de criação de conta e um link de
login em `app.itsaivyn.com`, sinal de divergência ainda visível. Nenhuma
alteração de DNS foi feita neste trabalho.

- `app`, `account` e `help` aparecem na zona como CNAME proxied para o Worker
  `aivyn.ma1rcoswork.workers.dev`.
- O painel de Workers Routes mostra as três regras `app.itsaivyn.com/*`,
  `account.itsaivyn.com/*` e `help.itsaivyn.com/*`, todas vinculadas ao Worker
  `aivyn`. Antes disso, esses hosts retornavam `522`.
- `api` aparece como CNAME proxied para
  `orbit-8781dee9.aclclouds.online`.
- A zona é `itsaivyn.com`; não foi criado nenhum apontamento de frontend para
  o IP/porta do ACLClouds.
- A verificação de `https://api.itsaivyn.com/api/health` retornou `404 page not
  found`, enquanto `https://orbit-8781dee9.aclclouds.online/api/health`
  respondeu `200`. Isso indica que o ACLClouds ainda não está roteando o Host
  `api.itsaivyn.com` para a aplicação; o CNAME, sozinho, não substitui o
  virtual host/TLS/rewrite da origem.
- Após as Routes, os hosts `app`, `account` e `help` passaram a responder `200`
  na raiz. O artefato atualmente publicado ainda é antigo: a raiz pública é
  entregue nesses hosts e as rotas `/app/`, `/account/` e `/help/` retornam
  `404`. O próximo deploy manual precisa publicar o `frontend/` atual; seu
  `index.html` já redireciona cada hostname para sua pasta de superfície.

## Regras

- Começar com poucos hosts: `itsaivyn.com`, `app.itsaivyn.com`,
  `account.itsaivyn.com` (no projeto de identidade independente) e a ajuda
  estática. `download`, `status` e `mail` entram quando houver conteúdo ou
  contrato para sustentá-los.
- Não apontar nem publicar `account.itsaivyn.com` pelo deploy do AIvyn. O projeto
  itsaivyn deve confirmar DNS, OAuth e telas de conta sob sua própria
  configuração.
- Preferir rotas internas para módulos da mesma aplicação.
- Centralizar autenticação com cookies/sessões seguros e política de domínio cuidadosamente definida.
- Não compartilhar cookies entre subdomínios por padrão sem análise de segurança.
- Separar origens de marketing, aplicação e API quando isso reduzir risco.
- Documentar DNS, TLS, CORS, CSP, cookies e política de redirecionamento.
- O frontend inclui `_headers` para Netlify. Se houver nova decisão para outro
  host estático, mapear as mesmas proteções no provedor escolhido.

O DNS/Routes citados refletem somente o snapshot de 11/12. Isso não indica que
os deploys estejam atualizados nem que a API canônica esteja pronta para
cadastro. Revalidar os provedores antes de operar qualquer domínio.
