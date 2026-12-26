# E-mail e caixa postal

**Estado:** proposta de produto e requisitos. Este checkout não implementa
caixa postal, inbox nem conectores de e-mail; consulte o
[estado atual](current-state.md).

## Separação de conceitos

- Conta aivyn: identidade e autenticação na plataforma, com login limitado ao
  domínio `@itsaivyn.com` nesta primeira etapa.
- Endereço de e-mail: endereço que o usuário pode possuir, como `nome@itsaivyn.com`.
- Caixa postal: armazenamento, envio, recebimento, pesquisa e organização de mensagens.
- Integração de e-mail: autorização para Vyn consultar ou agir sobre mensagens conforme escopo.

O identificador da conta usa `@itsaivyn.com`, mas isso não autoriza o produto a
afirmar que uma caixa postal já existe. Provisionamento, recebimento e envio
continuam dependendo do provedor de e-mail escolhido.

## Recomendação

O requisito do produto é não depender de um provedor terceirizado de mailbox.
Isso é possível no ACLClouds, mas só depois de confirmar IP fixo, PTR reverso,
porta 25, volume persistente, backup, antispam, abuso e reputação. O primeiro
desenho próprio usa Postfix/Dovecot/Rspamd/DKIM no servidor de e-mail e uma
caixa de entrada web em `app.itsaivyn.com/inbox`; `mail.itsaivyn.com` é apenas
um atalho. A entrega real deve ser testada antes de anunciar a caixa postal.

## Requisitos técnicos

- DNS MX, SPF, DKIM e DMARC corretamente configurados.
- Política de abuso, spam e reputação.
- Filas, retry, rastreamento de entrega e tratamento de bounce.
- Armazenamento, pesquisa, retenção e exclusão.
- Recuperação de conta independente da caixa postal.
- Permissões separadas para leitura, rascunho, envio, exclusão e organização.
- Aprovação humana para envios e ações sensíveis conforme risco.
- MX, SPF, DKIM, DMARC e PTR documentados por ambiente.
- Monitoramento de filas, bounce, reputação e ocupação do volume.

## Experiência

A caixa de entrada pode viver dentro de `app.itsaivyn.com/inbox`.
`mail.itsaivyn.com` deve ser um atalho para essa área, sem exigir aplicação
independente.

## Regra de identidade do remetente

O usuário pode receber mensagens de Gmail, iCloud e outros domínios na mesma
caixa, inclusive quando elas forem importadas por uma conexão autorizada. O
envio feito pela aivyn, porém, só sai por `@itsaivyn.com`. O adapter deve manter
`received_via`, `from`, `to`, `reply_to`, `provider_message_id` e o escopo de
autorização separados; a UI não pode transformar uma conta conectada em um
remetente disponível.
