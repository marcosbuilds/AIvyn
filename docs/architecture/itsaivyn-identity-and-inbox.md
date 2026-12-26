# Identidade itsaivyn e notificações internas

## Estado local em 15/12/2026

O usuário confirmou que itsaivyn é um serviço independente de identidade e que
o AIvyn consome seu OAuth. O contrato local do projeto separado usa OIDC
Authorization Code com PKCE S256, `state`, `nonce`, JWKS e callback server-side.
O Orbit inicia o fluxo pelo backend; o provedor mostra as contas lembradas,
login, cadastro e recuperação. O AIvyn não recebe a senha itsaivyn.

O código e a integração local estão em desenvolvimento nos dois checkouts; isso
não confirma publicação, DNS, client de produção, SMTP, verificação de e-mail,
revisão legal nem operação em `account.itsaivyn.com`. A tela do host público
observada em 14/12 era um snapshot anterior e não deve ser tratada como estado
atual do serviço.

No frontend AIvyn, a entrada itsaivyn abre uma janela vertical fixa de
440 × 680 px. O serviço independente usa a mesma linguagem visual de papel
aquarelado e mascote transparente; seu backend e banco permanecem separados.
Uma tela de retorno AIvyn de mesma origem envia apenas `state` e resultado por
`postMessage`. O AIvyn valida a janela e o estado, depois troca um ticket
HttpOnly de curta duração por uma sessão própria.

## Fronteira de identidade

- O serviço itsaivyn mantém cadastro, credenciais, troca de conta, fatores de
  autenticação e recuperação.
- O AIvyn é cliente do provedor; não recebe a senha itsaivyn nem cria essas
  identidades.
- O backend AIvyn valida a resposta do provedor, associa a identidade a um
  usuário interno e emite sua própria sessão. O identificador estável vem do
  contrato do provedor, não de um e-mail informado pelo navegador.
- O fluxo deve usar endpoints, callback, escopos e claims documentados pelo
  projeto itsaivyn. Não inventar `client_id`, parâmetros, URL de autorização ou
  formato de token.
- O contrato OIDC local usa Authorization Code + PKCE, `state`, `nonce` e
  vínculo por `(issuer, sub)`. Produção ainda precisa de client e configuração
  validados no ambiente que será publicado.
- O backend verifica issuer exato e `email_verified=true`; a sessão é
  restaurada antes de apresentar métodos de autenticação.
- O frontend web deste projeto usa uma ponte em `/account/`, sem formulário de
  cadastro ou senha. Seu preview local também expõe a opção legada de conta
  nativa AIvyn. O cliente Windows ainda apresenta e-mail/senha em `Release`,
  embora a decisão 0014 defina itsaivyn como entrada de identidade; isso é uma
  divergência pendente, não uma mudança da decisão.

## Notificações e caixa postal

Notificações, inbox e caixa postal continuam propostas independentes. Um
identificador `@itsaivyn.com` não prova entrega de e-mail. Nenhuma API de
notificações, SMTP, IMAP, POP, webmail ou envio entre usuários é declarada
implementada por esta decisão.

Se notificações forem aprovadas no futuro, o destinatário deve vir da sessão
validada no backend, nunca de um `user_id` escolhido no cliente. Registros
precisam de retenção limitada, exclusão e isolamento por usuário.

## Infraestrutura

Snapshots Cloudflare e de encaminhamento de e-mail são históricos. O usuário
definiu que o serviço de identidade pertence a projeto separado; logo, as
Routes/DNS do host `account.itsaivyn.com` não devem ser inferidas a partir do
deploy AIvyn. Confirme o projeto e o destino com o responsável por itsaivyn
antes de alterar DNS.

MFA TOTP, sessões revogáveis, verificação por e-mail, Turnstile e migração
versionada estão implementados localmente no repositório de identidade e
cobertos por testes. Domínio/TLS, PostgreSQL provisionado, SMTP real, chaves
Turnstile, aprovação legal, revisão independente e deploy seguem pendentes; a
lista operacional está em `docs/operations/production-readiness.md` no
repositório de identidade.
