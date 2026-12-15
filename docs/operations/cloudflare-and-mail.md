# Cloudflare, ACLClouds e e-mail

**Status:** registros de infraestrutura observados em dezembro de 2026 e
propostas de arquitetura. As observações podem ter mudado. `agents.md` define
Netlify como destino atual do frontend; nenhuma proposta de e-mail ou conector
abaixo foi aprovada nesta rodada.

## Hosts e topologia histórica validada

A observação abaixo descreve o painel no período em que foi consultado. Em
14/12/2026, o usuário confirmou que `account.itsaivyn.com` pertence a um projeto
de identidade separado. O vínculo antigo desse host ao Worker AIvyn está em
divergência com a ownership confirmada e não deve orientar alterações novas.

Naquele snapshot, o frontend AIvyn ficava dividido em `itsaivyn.com`,
`app.itsaivyn.com`, `account.itsaivyn.com` e `help.itsaivyn.com`, todos atendidos
pelo Worker `aivyn` por meio de DNS proxied e Routes próprias por hostname. A
ownership de `account` foi corrigida depois; esse mapeamento não é mais desejado.
O backend de
continuidade fica no serviço `aivyn` do ACLClouds. O
hostname exibido pelo serviço é `orbit-8781dee9.aclclouds.online`; o painel
também exibe `141.11.237.95:25198` como endereço/porta do servidor.

O CNAME `api.itsaivyn.com` foi criado para o hostname oficial do serviço e está
proxied. O endpoint direto em HTTPS responde, mas o alias canônico retornou
`404 page not found`, sinal de que a origem está diferenciando o cabeçalho
`Host`. Antes de considerar a API pública pronta, o deploy manual precisa:

1. publicar a versão atual de `backend/`;
2. aceitar `api.itsaivyn.com` como Host válido, com certificado/roteamento da
   origem, ou aplicar um rewrite de Host no proxy da Cloudflare;
3. validar `/api/health` pelo alias canônico; validar rotas de autenticação
   somente conforme o contrato OAuth acordado;
4. configurar `AIVYN_ALLOWED_ORIGINS` apenas para origens AIvyn que chamem a
   API. Não incluir `account` sem requisito explícito do contrato de identidade.

As Routes históricas já criadas no painel eram `app.itsaivyn.com/*`,
`account.itsaivyn.com/*` e `help.itsaivyn.com/*`, todas apontando para o Worker
`aivyn`. A Route de `account` precisa sair da configuração AIvyn e ser gerida
pelo projeto de identidade. As demais observações não comprovam o estado atual.

O Cloudflare deve terminar TLS, manter DNS proxied para HTTP/HTTPS quando isso
for compatível com WebSocket, e preservar `wss://api.itsaivyn.com/ws/mobile`.
O CNAME não transporta a porta `25198`; a rota pública precisa terminar em
HTTPS/443 no hostname do ACLClouds ou em um proxy que encaminhe para a porta do
serviço.
Não colocar segredo no Worker, no bundle estático ou em registros DNS.

## Proposta: caixa postal própria

Para não depender de um provedor de mailbox, a implantação futura pode usar
ACLClouds com Postfix, Dovecot, Rspamd e DKIM em uma máquina/volume dedicado.
Isso só deve ser liberado depois de confirmar IP público fixo, PTR reverso,
portas SMTP, backup, antispam, retenção, abuse desk e monitoramento de bounces.

Registros necessários: `MX`, `SPF`, `DKIM`, `DMARC` e, quando aplicável,
`autoconfig`/`autodiscover`. O webmail não deve ser confundido com o login da
aivyn: `nome@itsaivyn.com` é o identificador nesta primeira etapa, enquanto
`mail.itsaivyn.com` só será anunciado como caixa postal após entrega e
recebimento reais serem testados.

O inbox integrado deve viver em `app.itsaivyn.com/inbox`, com `mail.itsaivyn.com`
como atalho. A IA recebe escopos separados para ler, escrever rascunhos,
enviar, organizar e excluir; envio e exclusão começam com aprovação explícita.

## Proposta: recebimento e envio

O requisito do produto é uma caixa unificada, não fingir que a aivyn é Gmail ou
iCloud:

- mensagens recebidas em `@itsaivyn.com` entram pelo domínio aivyn e ficam no
  armazenamento próprio, com SPF, DKIM, DMARC, antispam, bounce e retenção;
- Gmail, iCloud e outros provedores podem ser conectados por OAuth ou API oficial
  para importar mensagens e sincronizar pastas, sempre com escopos separados;
- a interface pode mostrar várias origens de recebimento, mas o remetente de
  qualquer envio pela aivyn será um endereço `@itsaivyn.com`;
- nunca usar senha de Gmail/iCloud, nunca forjar o remetente desses provedores e
  nunca prometer envio externo antes de validar autorização, limites e política
  do provedor;
- enviar, apagar ou responder começa como rascunho com aprovação explícita.

Sequência sugerida, ainda sem aprovação: contrato de mensagem e identificadores; ingestão
do domínio aivyn; armazenamento criptografado e pesquisa; OAuth Gmail; adapter
iCloud compatível com as APIs disponíveis; fila de saída aivyn; bounces e
auditoria; por fim a tela `/inbox` no app.
