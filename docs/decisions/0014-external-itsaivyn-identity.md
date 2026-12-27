# 0014 — Identidade itsaivyn fora do produto AIvyn

Status: accepted<br>
Owner: Marcos<br>
Date: 2026-12-14

## Contexto

O usuário confirmou que itsaivyn.com é o serviço de identidade independente do
AIvyn. O AIvyn usa esse serviço de OAuth, do mesmo modo que um produto usa um
provedor de identidade. A identidade não é uma conta criada nem administrada
pelo frontend AIvyn.

## Decisão

- O serviço itsaivyn é dono de credenciais, cadastro, escolha de conta e
  recuperação de identidade.
- O AIvyn é o cliente consumidor de identidade. A entrada principal diz
  **Continuar com itsaivyn** e inicia OAuth pelo backend. O serviço mostra
  contas lembradas em uma janela vertical separada de 440 × 680 px, login de
  outra conta ou criação de uma nova conta.
- `frontend/account/` e `frontend/account/recovery/` neste repositório são
  páginas de encaminhamento. Não coletam senha nem criam contas itsaivyn.
- As contas lembradas ficam no serviço itsaivyn em cookies HttpOnly revogáveis;
  o AIvyn não mantém lista de credenciais ou sessões itsaivyn.
- O projeto AIvyn não inventa endpoint OAuth, `client_id`, callback, escopos,
  claims ou formato de sessão. O contrato OIDC local está definido no projeto
  de identidade; a configuração de produção ainda depende do ambiente publicado.
- A janela de retorno usa página AIvyn de mesma origem, confere origem, janela e
  `state`, e envia somente o resultado. O backend exige issuer exato e e-mail
  verificado antes de emitir um ticket curto e HttpOnly.
- Transições de navegação devem ser breves, manter orientação e respeitar
  `prefers-reduced-motion`. Cada página conserva sua própria hierarquia e
  estados.

## Estado e consequências

- O frontend AIvyn inicia a entrada através do endpoint de backend
  `/api/auth/itsaivyn/start`; rotas de hostname da identidade não devem ser
  mantidas no `route.js` do AIvyn.
- O backend deste repositório ainda contém `POST /api/auth/login` e
  `POST /api/auth/signup` para contas nativas AIvyn; o preview mostra esse
  caminho só em desenvolvimento. O fluxo OAuth de início, callback e troca de
  sessão está implementado com o contrato local do projeto itsaivyn. Client de
  produção, publicação e validação de domínio seguem pendentes.
- **Registro histórico:** a inspeção de 24/12 encontrou login por e-mail
  visível no cliente Windows. No checkout de 27/12, `MainWindow.xaml` apresenta
  “Continuar com AIvyn” e o fluxo segue para o navegador; não encontrei a
  opção de login por e-mail nessa janela. Isso resolve a divergência visível
  nesta superfície local, mas não comprova build, jornada ponta a ponta ou
  publicação.
- A restauração de sessão termina antes de mostrar os métodos de login. Se o
  servidor não responder, a tela oferece nova tentativa sem afirmar que a
  pessoa saiu da conta.
- A conta de teste do preview local usa uma base isolada e não possui
  privilégios administrativos. A sessão do navegador usa cookie `HttpOnly`;
  a UI nunca guarda senha ou bearer em armazenamento legível pelo JavaScript.
- A tela do host público observada em 14/12/2026 é um snapshot histórico. Ela
  não comprova o estado atual nem a implantação das mudanças no projeto
  itsaivyn.

## Verificação

- Em produção, confirmar que **Continuar com itsaivyn** abre o serviço de
  identidade e que o retorno autorizado cria uma sessão AIvyn validada no
  servidor.
- No preview, confirmar que a conta de teste é a única credencial de demonstração
  local e que não há segredo ou token em armazenamento legível pelo JavaScript.
- Confirmar que a rota AIvyn `/account/` não apresenta cadastro e não cria
  rolagem causada por imagem de fundo.
