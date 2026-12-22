# Navegador do AIvyn para Windows

## Experiência atual

- O comando de navegador da conversa abre um painel pela direita.
- Em janelas largas, conversa e navegador dividem a área. Em janelas menores,
  o navegador ocupa um painel sobreposto que pode ser fechado pelo botão ou
  pelo fundo.
- O navegador tem abas, endereço e pesquisa, voltar, avançar, recarregar e uma
  nova aba sem atalhos de produtos ou ferramentas.
- O perfil do navegador fica separado do WebView2 autenticado do AIvyn.

## Fronteira para o runtime final

`app/windows/services/IBrowserWorkspaceController.cs` é o contrato do app para
consultar abas, navegar, observar o texto visível e os controles da página,
clicar, preencher campos comuns, rolar e mover o ponteiro. `MainWindow.BrowserController`
expõe essa instância ao host Windows. Cada observação recebe um identificador;
ações baseadas nela expiram quando a página começa a navegar, evitando operar
com referências antigas.

Nenhum runtime de Brain é carregado ou chamado nesta versão. O contrato fica
dentro do app, não abre uma API de rede e não aponta para checkout ou pacote do
laboratório. Quando o modelo final for compilado, o runtime pode consumir essa
interface para usar o mesmo navegador e manter a página visível no painel. O
preenchimento por automação não aceita campos de senha; a pessoa continua
responsável por autenticação.
