# App Windows

## Limite de responsabilidade

`app/windows/` é o cliente desktop WPF do aivyn. Ele não é o agente de
capacidades locais (`app/agent/`) e não é a superfície web publicada
(`frontend/`). O cadastro continua no site; o cliente desktop oferece somente
login.

## Fluxo implementado no checkout

Os passos abaixo descrevem o checkout Windows. O botão itsaivyn abre o fluxo
web externo e retorna um código de uso único ao app. A janela também apresenta
login por e-mail; esse caminho continua no build `Release` e exige Turnstile.
Isso diverge da decisão 0014, que define itsaivyn como entrada de identidade
do produto. Trate a divergência como pendência de produto antes de publicar.
Produção e publicação do provedor não foram verificadas.

1. A janela abre sem título, com minimizar, maximizar e fechar no canto superior,
   sem rolagem nas interfaces iniciais e com limites de tamanho definidos.
2. A tela inicial mostra o símbolo da aivyn sem mascote, em uma placa com o
   background aquarela, e o botão `Começar`.
3. A tela de login oferece `Continuar com itsaivyn` e `Continuar com e-mail`,
   com o mesmo padrão visual do site. A segunda opção permanece exposta em
   `Release`; isso ainda não foi reconciliado com a decisão 0014.
4. E-mail aceita apenas `@itsaivyn.com`, pede a senha e exige Turnstile fora do
   bypass explicitamente habilitado para desenvolvimento local.
5. O login direto envia e-mail, senha e token Turnstile em
   `POST /api/auth/login`; o app não persiste a senha.
6. O caminho itsaivyn abre o navegador com uma `return_uri` loopback e um
   `state`; o retorno deve carregar um código único, nunca um token de sessão.

## Estado de integração

O backend possui login direto, sessão de conta e limitação de tentativas por
endereço observado diretamente pelo serviço. O contrato desktop emite um código
de uso único somente para uma sessão web ativa, prende o código ao `return_uri`
loopback e ao `state`, e o troca atomicamente por uma nova sessão de conta. O
`BrowserAuthBridge` aceita somente `127.0.0.1`, verifica o `state` em tempo
constante e continua ouvindo após retornos inválidos para evitar que uma
requisição forjada consuma o fluxo. Replays são rejeitados pelo consumo atômico
do código no backend.

A sessão de e-mail no Windows é persistida com DPAPI por usuário, nunca em
plaintext. A aplicação valida a sessão salva no backend antes de informar que
ela foi restaurada.

O CAPTCHA do login direto usa `TurnstileBridge` para hospedar uma página
loopback temporária no navegador. O token é enviado no corpo do
`POST /api/auth/login` e validado server-side quando
`AIVYN_TURNSTILE_SECRET_KEY` está configurada; `AIVYN_TURNSTILE_SITE_KEY`
configura o widget público no cliente Windows. Sem segredo, o backend falha
fechado fora de desenvolvimento explicitamente habilitado por
`AIVYN_ENV=development` e `AIVYN_ALLOW_INSECURE_TURNSTILE=true`.

## Gate de identidade em produção

Antes de tratar o fluxo como pronto, confirmar no ambiente publicado o client
itsaivyn, o retorno pelo navegador, o vínculo de sessão AIvyn e o domínio
canônico. O código local já usa callback loopback protegido por `state` e troca
atômica do código no backend. O caminho de e-mail/senha não muda a decisão
0014: itsaivyn continua sendo o proprietário da identidade do produto.

## Workspace de navegador

A janela Windows oferece navegação manual em um painel WebView2 com abas e
perfil próprio, separado da sessão autenticada. `IBrowserWorkspaceController`
expõe a superfície local para navegação e observação de controles. O Brain Lab
não consome esse contrato. Projetos, workspaces, leitura de arquivos e extração
de ZIP estão descritos em [dados locais](local-workspace-data-boundary.md).
O painel e seus limites estão em
[workspace do navegador](windows-browser-workspace.md).

## Assets e publicação

Os backgrounds anexados foram copiados para `app/windows/assets/backgrounds/`.
Modelos, caches, perfis do navegador e logs continuam fora de qualquer pacote
de deploy; somente a UI desktop usa esses assets.
