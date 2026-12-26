# Alinhamento com anexos e confirmações do usuário

## Fontes e limites

- `planejamento.zip`, recebido em 13/12/2026, é um documento de planejamento.
  Suas propostas não passam a ser implementação aprovada só por estarem no ZIP.
- `AIvyn-kit-de-marca-v1.zip`, recebido em 14/12/2026, é a fonte visual para a
  wordmark AIvyn e o mascote Vyn sem boca. O símbolo circular anterior foi
  mantido conforme confirmação explícita do usuário.
- `AGENTS.md` define a operação deste workspace: backend em ACLClouds, frontend
  estático em Netlify, aprovação final de novo dispositivo no PC e conteúdo
  principal curto e sem detalhe técnico.

## Confirmações explícitas

- O histórico do chat fica no servidor até a pessoa apagar; memória pessoal só
  é gravada após confirmação explícita. A implementação está documentada na
  decisão 0011.
- `itsaivyn.com` é um serviço de identidade independente do produto AIvyn. O
  AIvyn usa seu OAuth como cliente consumidor; criação, troca de conta,
  credenciais e recuperação pertencem ao serviço itsaivyn. A decisão 0014 define
  a fronteira; o contrato OIDC e os fluxos locais estão implementados nos dois
  checkouts, enquanto publicação e prontidão de produção seguem pendentes.
- A interface AIvyn deve oferecer **Continuar com itsaivyn** e encaminhar a
  pessoa para o serviço, sem cadastro ou senha no fluxo AIvyn.
- O cliente Windows ainda apresenta uma opção de e-mail em `Release`. Esse
  estado do código diverge da confirmação acima e da decisão 0014; a divergência
  precisa ser resolvida antes de tratar a entrada desktop como alinhada.
- Cada página tem sua própria hierarquia e estados; transições devem ser breves
  e respeitar movimento reduzido. O mapa por página está em
  `docs/experience/page-flows.md`.

## Propostas do anexo que continuam em aberto

O anexo propõe OIDC/SSO, inbox e notificações persistentes, conectores Gmail e
iCloud e permissões de conectores. A confirmação do usuário aprova o serviço
OAuth itsaivyn. O contrato local definido no projeto independente usa OIDC
Authorization Code com PKCE. Essa escolha não aprova inbox, notificações ou
conectores, que continuam separados e sem implementação. O ambiente de
produção ainda precisa de configuração e validação próprias.

## Aplicação no repositório

1. A rota AIvyn `/account/` é uma ponte para o host externo; não cria ou
   administra identidades itsaivyn.
2. O botão de entrada passa pelo início OAuth server-side do backend AIvyn. O
   serviço itsaivyn escolhe a conta e retorna ao callback, que valida OIDC e
   emite uma sessão própria do AIvyn. O fluxo está disponível localmente; a
   publicação e a configuração real permanecem pendentes.
3. O backend mantém endpoints de login e cadastro para contas nativas AIvyn. O
   fluxo OIDC itsaivyn é separado e está configurado localmente. O preview usa
   contas isoladas; cada serviço guarda suas próprias sessões.
4. A tela do host público observada em 14/12/2026 é um registro histórico; não
   confirma a interface ou implantação atual do projeto itsaivyn.
5. Seguir os limites de deploy de `agents.md`. Os guias Cloudflare descrevem
   estado histórico e não transferem ownership de domínio.

## Estado de outras propostas

O uso de mailbox, mail routing, inbox, notificações e Gmail/iCloud continua
separado da identidade e não foi aprovado por esta correção. A caixa postal
`@itsaivyn.com` não é presumida funcional só por existir um identificador.
