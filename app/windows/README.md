# AIvyn for Windows

Esta pasta contém a primeira superfície desktop do AIvyn. Ela é independente do
agente local em `app/agent/`. Depois de autenticar, a janela hospeda a área do
site `frontend/app/` com WebView2 para reaproveitar navegação e fluxos existentes.

## Responsabilidades

- `MainWindow.xaml` e `MainWindow.xaml.cs`: janela, início, login, navegação e área autenticada do site.
- `services/`: clientes e pontes locais do fluxo de autenticação.
- `models/`: contratos mínimos da sessão.
- `assets/`: backgrounds e marca, além do estilo e da camada de interação próprios do app Windows.

O app não cria contas. O cadastro continua no site. A caixa postal `@itsaivyn.com`
e a conta da plataforma AIvyn continuam conceitos diferentes, embora o login
aceite exclusivamente esse domínio.

## Build local

Use o SDK presente no disco D:

```powershell
& D:\dotnet\dotnet.exe build app\windows\Aivyn.Windows.csproj
& D:\dotnet\dotnet.exe run --project app\windows\Aivyn.Windows.csproj
```

O projeto usa o SDK WPF do WebView2 e precisa do Microsoft Edge WebView2 Runtime
instalado no Windows. O perfil dedicado fica em `%LOCALAPPDATA%\Aivyn\WebView2`.

## Endpoints locais e conta de teste

Os builds `Debug` usam por padrão o preview `http://127.0.0.1:4178/app/` e a
API local `http://127.0.0.1:4179`. Esses são os endpoints do sandbox descrito
em `docs/operations/deployment.md`. O app abre o preview no navegador padrão
para autenticar; se já houver uma sessão ativa ali, ela é reaproveitada pelo
código de uso único do fluxo desktop. Depois da autorização, `Conversa` abre
dentro da janela Windows. O app não cria uma segunda conta.

Na área autenticada, o Windows aplica uma camada visual local sobre a mesma
interface e os mesmos fluxos do site. Essa camada unifica o canvas, organiza a
janela e a conversa e mantém as mudanças fora do deploy web. As escolhas de
aprovação, modelo e raciocínio ficam salvas no perfil local do app; a API atual
não recebe essas preferências. O app mostra anexos escolhidos localmente e pode
inserir um trecho de texto revisado na mensagem; não envia os bytes originais
nem metadados de anexos à API. Resumo de conversa ainda não está disponível.

`AIVYN_APP_URL` e `AIVYN_API_ORIGIN` permitem apontar o build local para outros
endereços de desenvolvimento. O seletor atual mostra `Padrão`; a API ainda não
recebe a escolha de modelo, velocidade ou raciocínio. Essas preferências ficam
locais ao app.

Builds `Release` usam a superfície e a API publicadas por padrão. O login direto
por e-mail acompanha o bypass local de verificação somente no `Debug`, com a API
em loopback; builds `Release` mantêm a verificação humana obrigatória. A opção
por e-mail continua visível em `Release`, o que diverge da decisão 0014 de usar
itsaivyn como entrada de identidade do produto. Trate isso como pendência de
produto, não como exceção aprovada pela presença de Turnstile.

## Navegador integrado

O botão de navegador da conversa abre ou minimiza o painel manualmente. Em
janelas largas, ele divide a área com o chat; em janelas compactas, ocupa toda
a área e inclui uma aba Chat para voltar à conversa. As abas têm rolagem
horizontal, e o botão de nova aba fica após a última aba. A nova aba mostra
busca central, histórico recente e marca AIvyn. Ctrl+T, Ctrl+W, Ctrl+Shift+T,
Ctrl+L, Ctrl+Tab, Ctrl+1–9, F5 e Alt+setas funcionam com o navegador aberto.

O perfil WebView2 fica separado da sessão autenticada do AIvyn em
`%LOCALAPPDATA%\Aivyn\Browser`; cookies e dados dos sites são mantidos ali.

O app guarda nesse perfil até 40 endereços visitados recentemente e até oito
abas abertas para restaurar o workspace. Os endereços completos ficam em texto
legível em `workspace-state.json`, apenas no perfil local do Windows; não são
enviados ao backend. `Limpar histórico` remove a lista recente, mas mantém as
abas abertas salvas e os dados de sites do perfil WebView2, como cookies e
armazenamento dos sites. As abas podem ser fechadas individualmente; ainda não
há um comando para limpar os dados de sites.

`IBrowserWorkspaceController` é a interface própria do app para as abas,
navegação, observação da página e interação com controles. `MainWindow.BrowserController`
expõe essa superfície para o runtime final consumir o mesmo navegador quando o
modelo for compilado e instalado. A interface permanece dentro do app: não
importa o pacote de laboratório, abre portas ou aponta para outro checkout.
Campos de senha continuam sob controle manual da pessoa.

O projeto inclui `skills/` no build e na publicação do Windows. As skills de
uso do computador, navegador interno, arquivos locais e comandos definem
limites e capacidades pretendidas; o manifesto marca essa integração como
parcial. Elas ainda não são carregadas pelo modelo de conversa. O navegador
também ainda não recebe tarefas do modelo: a observação e as ações DOM estão
disponíveis pela interface C#, mas não há captura visual nem controle do cursor
nativo. O agente de desktop conectado ao serviço pede uma confirmação nativa
para cada ação de aplicativo ou sistema, sempre com “Não” como opção padrão.

O modo de aprovação de arquivos vale para esta janela. “Solicitar aprovação”
confirma cada leitura/extração; “Aprovar por mim” permite leituras comuns,
mantendo confirmação para conteúdo sensível e extrações ZIP; “Acesso completo”
dispensa confirmações comuns para arquivos anexados e extrações locais depois
da confirmação nativa. Os arquivos permanecem no PC. Um trecho só vai ao modelo
remoto depois que a pessoa revisa e confirma o texto exibido na conversa.
Nome, tipo, tamanho e marcadores de anexos ficam no `localStorage` do WebView2;
não são enviados à API, mas não há limpeza específica por conversa. O prazo
desses metadados locais ainda não foi definido.

## Retorno do navegador

O botão `Continuar com itsaivyn` abre o endereço definido por
`AIVYN_APP_URL` (ou o endereço padrão do tipo de build) com `desktop=1` e uma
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
`%LOCALAPPDATA%\Aivyn\account.session`. Ao abrir o site dentro do app, a sessão
também é aplicada como cookie `HttpOnly` no domínio da API do WebView2; ela não
fica disponível ao JavaScript da página nem é colocada na URL. O logout remove
o cookie do WebView2 e a sessão local protegida por DPAPI. Navegações para outra
origem são bloqueadas; links externos `https` são abertos no navegador padrão.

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
