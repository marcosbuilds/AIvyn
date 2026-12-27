# Fluxos planejados por página

Este mapa separa a intenção de cada página. As telas não devem ser cópias de
um único formulário ou cartão; cada uma resolve uma etapa diferente e aponta
para a próxima.

## Início público (`/`)

- Explica em poucas linhas o que Vyn faz e mostra uma ação principal para abrir
  o AIvyn.
- Não coleta senha nem perfil. Ajuda e informações legais ficam em rotas de
  leitura próprias.
- A transição para o app mantém a continuidade visual sem prender a navegação.

## Entrada do AIvyn (`/app/`)

- A ação principal é **Continuar com itsaivyn**. O backend inicia OIDC e o
  serviço de identidade mostra as contas lembradas neste navegador.
- O AIvyn não pede a senha da identidade nem cria contas itsaivyn.
- No preview local, também aparece a opção de conta nativa AIvyn. Ao escolhê-la,
  os métodos de entrada somem enquanto a pessoa informa o e-mail, passa pelo
  Turnstile onde ele está configurado e digita a senha. Um botão volta aos
  métodos. Esse login é independente da identidade itsaivyn.
- Se a sessão não puder ser validada por uma falha temporária, preserva o token
  local e mostra uma mensagem de nova tentativa. Sessão inválida pede uma nova
  autenticação.
- Se uma pessoa autenticada voltar à apresentação pública, o site consulta a
  sessão AIvyn e retorna ao workspace. O logout libera a navegação pública.

## Ponte de identidade (`/account/`)

- É apenas uma passagem curta para `account.itsaivyn.com`; não tem cadastro,
  formulário de senha ou armazenamento de credenciais.
- Mantém uma volta clara ao AIvyn e cabe na viewport sem depender de arte de
  fundo que provoque rolagem.
- A tela pública observada em 14/12/2026 é apenas um snapshot histórico. O
  projeto itsaivyn mantém seu próprio seletor de contas e fluxo de identidade.

## Recuperação de acesso (`/account/recovery/`)

- Encaminha para o serviço de identidade, que é responsável por recuperação,
  fatores de acesso e confirmação de titularidade.
- O AIvyn não promete envio de mensagem ou recuperação até o serviço confirmar
  que essa opção está disponível.

## Workspace (`/app/#...`)

- Conversa é a primeira área; histórico, atividade, contas conectadas, memória,
  dispositivos e configurações têm estados e conteúdo próprios.
- A ausência de PC não bloqueia o uso do app. A tela de dispositivos mantém os
  estados de encontrar, aguardar aprovação, conectado, indisponível e tentar
  novamente; o PC mantém a decisão final sobre novo dispositivo.
- Trocas entre áreas animam somente a entrada do conteúdo. A preferência por
  movimento reduzido desativa as animações.

## Próximas páginas

- **Ajuda:** instruções curtas para identidade, conversa e capacidades. Não
  apresenta protocolo ou detalhe interno no fluxo principal.
- **Privacidade e termos:** páginas de leitura com estado honesto de revisão;
  não reutilizam o layout de autenticação.
- **Histórico e memória:** projetar primeiro estados vazio, carregamento,
  indisponibilidade, erro e exclusão; o servidor é a fonte dos registros.
- **Contas conectadas:** explicar escopo e revogação para cada serviço; não
  aparecer como lista fictícia antes de existir API.

## Dependências externas

O botão de identidade inicia OIDC pelo backend. O contrato local, callback,
escopos e claims ficam documentados no checkout independente itsaivyn. Não
inventar parâmetros no frontend nem afirmar que publicação, domínio de
produção, e-mail verificado ou recuperação por e-mail estão operacionais.
