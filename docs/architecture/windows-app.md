# App Windows

## Limite de responsabilidade

`app/windows/` é o cliente desktop WPF do aivyn. Ele não é o agente de
capacidades locais (`app/desktop_agent/`) e não é a superfície web publicada
(`frontend/`). O cadastro continua no site; o cliente desktop oferece somente
login.

## Fluxo inicial

1. A janela abre sem título, com minimizar, maximizar e fechar no canto superior,
   sem rolagem nas interfaces iniciais e com limites de tamanho definidos.
2. A tela inicial mostra o símbolo da aivyn sem mascote, em uma placa com o
   background aquarela, e o botão `Começar`.
3. A tela de login oferece `Continuar com itsaivyn` ou e-mail, com o mesmo
   padrão de botões do site: cantos alternados, borda Bone discreta e hover Oxide.
4. E-mail aceita apenas `@itsaivyn.com`, pede a senha e deixa o desafio real
   Turnstile como a última etapa.
5. O login direto usa `POST /api/auth/login`, envia o token Turnstile e os dois hosts configurados no
   site, sem gravar a senha.
6. O caminho itsaivyn abre o navegador com uma `return_uri` loopback e um
   `state`; o retorno deve carregar um código único, nunca um token de sessão.

## Estado de integração

O backend atual possui login direto, sessão de conta e limitação de tentativas
por endereço observado diretamente pelo serviço. Ainda não existe um
contrato de troca do código loopback emitido pelo seletor web por uma sessão do
cliente Windows. Por isso, `BrowserAuthBridge` prepara e valida o retorno, mas
não declara login concluído até o contrato de troca existir.

O CAPTCHA do login direto usa `TurnstileBridge` para hospedar uma página
loopback temporária no navegador. O token é enviado no corpo do
`POST /api/auth/login` e validado server-side quando
`AIVYN_TURNSTILE_SECRET_KEY` está configurada; `AIVYN_TURNSTILE_SITE_KEY`
configura o widget público no cliente Windows.

## Assets e publicação

Os backgrounds anexados foram copiados para `app/windows/Assets/Backgrounds/`.
Modelos, caches, perfis do navegador e logs continuam fora de qualquer pacote
de deploy; somente a UI desktop usa esses assets.
