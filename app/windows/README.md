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

O app não aceita token de sessão na URL. A troca do código por sessão ainda
precisa de um contrato de backend e da integração correspondente no frontend;
até isso existir, o app informa que recebeu o retorno sem declarar login
concluído.

## CAPTCHA

O desafio é aberto em uma página loopback temporária no navegador. Configure
`AIVYN_TURNSTILE_SITE_KEY` no ambiente do Windows e
`AIVYN_TURNSTILE_SECRET_KEY` no backend. O navegador envia o token por `POST`
loopback; o app nunca o coloca na URL. O backend valida o token no
`https://challenges.cloudflare.com/turnstile/v0/siteverify` antes de criar a
sessão quando a chave secreta estiver configurada.
