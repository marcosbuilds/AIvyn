# App Windows

## Limite de responsabilidade

`app/windows/` é o cliente desktop WPF do aivyn. Ele não é o agente de
capacidades locais (`app/agent/`) e não é a superfície web publicada
(`frontend/`). O cadastro continua no site; o cliente desktop oferece somente
login.

## Fluxo implementado no checkout

Os passos abaixo descrevem a implementação atual do app Windows. A decisão
0014 define itsaivyn como serviço de identidade independente e o AIvyn como
cliente OAuth. O contrato OAuth está implementado para o fluxo web local, mas o
WPF ainda usa autenticação direta do backend e não foi migrado nesta etapa.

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

## Próxima etapa de identidade

Migrar o cliente Windows para iniciar a autenticação no serviço itsaivyn usando
o contrato OAuth já definido e retornar ao app por callback loopback protegido
por `state`. O backend AIvyn valida o resultado e emite sua sessão própria. O
callback de uso único já existente protege uma troca interna de sessão AIvyn;
ele não substitui o OAuth do provedor.

## Workspace de navegador

A janela Windows oferece navegação manual em um painel WebView2 com abas e perfil próprio, separado da sessão autenticada. IBrowserWorkspaceController expõe a superfície local para navegação e observação de controles. O Brain Lab ainda não consome esse contrato; a implementação do painel e seus limites estão em [windows-browser-workspace.md](windows-browser-workspace.md).

## Assets e publicação

Os backgrounds anexados foram copiados para `app/windows/assets/backgrounds/`.
Modelos, caches, perfis do navegador e logs continuam fora de qualquer pacote
de deploy; somente a UI desktop usa esses assets.
