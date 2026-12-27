# 0008 — Entrada direta e cadastro responsivo

Status: partially superseded by 0014 for production authentication; retained for interaction and visual history
Owner: Marcos<br>
Date: 2026-12-10

## Contexto

As primeiras telas tinham chamadas demais, subtítulos genéricos e cartões com
bordas rígidas. O login também misturava seletor, e-mail e senha na mesma etapa.
As referências observadas no Claude e no fluxo de contas do Google usam uma
ação por vez, um painel vertical e detalhes apenas quando são necessários.

## Decisão

Este documento registra a hierarquia visual e os fluxos nativos AIvyn. Para
identidade itsaivyn, a decisão 0014 e o contrato OIDC do serviço independente
são a fonte atual. O login nativo AIvyn continua separado e só aparece no
preview; o caminho principal usa **Continuar com itsaivyn**.

- A home pública apresenta uma ação principal: `Abrir AIvyn`; a entrada oferece
  `Continuar com itsaivyn`.
- A marca de identidade itsaivyn usa o mascote Vyn transparente. O AIvyn usa o
  PNG circular transparente de rede neural como ícone de página.
- O login nativo AIvyn segue três estados: e-mail, verificação humana quando
  configurada e senha. O formulário some junto com os outros métodos depois
  que a pessoa escolhe o login nativo.
- O cadastro itsaivyn pergunta nome, sobrenome opcional, nome de usuário
  `@itsaivyn.com`, senha e confirmação. Não pede gênero ou data de nascimento.
- O nome visível do produto é `aivyn`. Hostnames e endereços continuam em
  minúsculas, como `itsaivyn.com`.
- O nome de usuário é conferido contra contas existentes e contra uma lista de
  nomes reservados para suporte, sistema e superfícies do produto.
- A composição usa Black, Bone e Oxide. A aquarela aparece como lavagem de
  papel, manchas e profundidade leve. Não se desenham novas logos em CSS.
- Cartões usam cantos opostos arredondados, bordas leves e menos caixas
  fechadas. No mobile, a etapa atual ocupa primeiro a tela e textos auxiliares
  são reduzidos.
- Campos nativos seguem a mesma geometria: `date` mantém o seletor do navegador
  com indicador em Oxide, `select` usa uma seta discreta e cantos opostos, e o
  foco acessível usa apenas um halo Oxide, sem o outline branco do navegador.
- Painéis que recebem linhas internas recortam o próprio conteúdo para que
  divisórias e acentos não atravessem as curvas do container.

## Referência de experiência

Claude: uma ação principal e poucas palavras antes do primeiro avanço. Google:
nome, informações básicas e endereço são pedidos em etapas curtas, com ajuda
contextual. Essas referências orientam hierarquia e ritmo; não são cópia de
marca, código ou conteúdo.

## Consequências

- A recuperação de conta itsaivyn é dona do provedor: localmente usa token de
  uso único e caixa de saída `data/outbox/`; em produção depende de SMTP seguro
  e verificação de e-mail.
- O login nativo AIvyn publicado usa Cloudflare Turnstile validado no backend.
  O preview local indica que o desafio não bloqueia o desenvolvimento.
- O serviço local valida disponibilidade e nomes reservados. Rate limit,
  recuperação de uso único e contas lembradas existem no serviço local.
  MFA/passkeys, verificação de e-mail e entrega de mensagens continuam
  requisitos antes de abrir cadastro em produção.

## Verificação

- Inspecionar home, seletor, três estados de login e quatro etapas de cadastro em
  1440, 1024, 768, 390 e 320 CSS px.
- Confirmar que a home não exige PC e não mostra dois CTAs concorrentes.
- Confirmar que o mobile não cria rolagem horizontal e que os controles têm
  área de toque adequada.
- Testar nome reservado, nome já usado e login fora do domínio permitido. Se um
  fluxo de idade for ativado, testar sua finalidade, retenção e exclusão.
