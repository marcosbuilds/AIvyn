# AIvyn for Windows

Esta pasta contém a primeira superfície desktop do AIvyn. Ela é independente do
site em `frontend/` e do agente local em `app/desktop_agent/`.

## Responsabilidades

- `MainWindow.xaml` e `MainWindow.xaml.cs`: janela sem título, estados inicial e de login.
- `Services/AivynAuthClient.cs`: login direto da conta AIvyn pelo contrato HTTP existente.
- `Services/BrowserAuthBridge.cs`: listener loopback para o retorno do seletor itsaivyn.
- `Services/TurnstileBridge.cs`: página local temporária para o desafio real do Cloudflare Turnstile.
- `Models/`: contratos mínimos da sessão.
- `Assets/`: backgrounds fornecidos e assets de marca copiados do pacote aprovado.

O app não cria contas. O cadastro continua no site. A caixa postal `@itsaivyn.com`
e a conta da plataforma AIvyn continuam conceitos diferentes, embora o login
aceite exclusivamente esse domínio.

## Build local

Use o SDK presente no disco D:

```powershell
& D:\dotnet\dotnet.exe build app\windows\Aivyn.Windows.csproj
& D:\dotnet\dotnet.exe run --project app\windows\Aivyn.Windows.csproj
```

## Retorno do navegador

O botão `Continuar com itsaivyn` abre `app.itsaivyn.com` com `desktop=1` e uma
`return_uri` loopback contendo um `state`. Para completar o fluxo, a superfície
web deve redirecionar essa URI somente depois de autenticar a conta, usando um
código de uso único:

```text
http://127.0.0.1:<porta>/auth/callback/?state=<state>&code=<one-time-code>
```

O app não aceita token de sessão na URL. O frontend autenticado chama
`POST /api/auth/desktop/code` com a sessão web e `{ return_uri, state }`. O
backend emite um código aleatório curto, vinculado ao hash da sessão web, ao
`return_uri` exato e ao `state`; depois do redirecionamento, o app chama
`POST /api/auth/desktop/exchange` com `{ code, return_uri, state }`. O código é
consumido atomicamente e só pode ser trocado uma vez. A resposta contém uma
nova sessão de conta, que o app grava apenas protegida pela DPAPI do usuário em
`%LOCALAPPDATA%\Aivyn\account.session`; o token não é colocado na URL, na UI,
em logs ou em arquivo plaintext.

O contrato local está implementado e testado. A integração externa real do
seletor itsaivyn ainda depende de a superfície publicada executar o contrato de
callback acima; este checkpoint não faz deploy nem presume que essa versão já
esteja publicada.

## CAPTCHA

O desafio é aberto em uma página loopback temporária no navegador. Configure
`AIVYN_TURNSTILE_SITE_KEY` no ambiente do Windows e
`AIVYN_TURNSTILE_SECRET_KEY` no backend. O navegador envia o token por `POST`
loopback; o app nunca o coloca na URL. O backend valida o token no
`https://challenges.cloudflare.com/turnstile/v0/siteverify` antes de criar a
sessão. Sem a chave secreta, o login falha fechado; o bypass só existe quando
`AIVYN_ENV=development` e `AIVYN_ALLOW_INSECURE_TURNSTILE=true` estão definidos
explicitamente para desenvolvimento local.
