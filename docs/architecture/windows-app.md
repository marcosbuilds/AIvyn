# App Windows

## Limite de responsabilidade

`app/windows/` é o cliente desktop WPF do AIvyn. Ele não é o agente de
capacidades locais (`app/desktop_agent/`) e não é a superfície web publicada
(`frontend/`). O cadastro continua no site; o cliente desktop oferece somente
login.

## Fluxo inicial

1. A janela abre sem título, com minimizar, maximizar e fechar no canto superior.
2. A tela inicial mostra o símbolo da AIvyn sem mascote, em uma placa com o
   background aquarela, e o botão `Começar`.
3. A tela de login oferece `Continuar com itsaivyn` ou e-mail.
4. E-mail aceita apenas `@itsaivyn.com`, exige o check `Não sou um robô` e só
   então pede a senha.
5. O login direto usa `POST /api/auth/login` e os dois hosts configurados no
   site, sem gravar a senha.
6. O caminho itsaivyn abre o navegador com uma `return_uri` loopback e um
   `state`; o retorno deve carregar um código único, nunca um token de sessão.

## Estado de integração

O backend atual possui login direto e sessão de conta. Ainda não existe um
contrato de troca do código loopback emitido pelo seletor web por uma sessão do
cliente Windows. Por isso, `BrowserAuthBridge` prepara e valida o retorno, mas
não declara login concluído até o contrato de troca existir.

## Assets e publicação

Os backgrounds anexados foram copiados para `app/windows/Assets/Backgrounds/`.
Modelos, caches, perfis do navegador e logs continuam fora de qualquer pacote
de deploy; somente a UI desktop usa esses assets.
