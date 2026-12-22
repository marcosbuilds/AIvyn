# Navegador do AIvyn para Windows

## Experiência atual

- O comando da conversa abre ou minimiza o navegador manualmente; o painel
  permanece fechado ao iniciar, em qualquer largura.
- Em janelas largas, o painel aberto divide a área com a conversa. Em janelas
  compactas, o navegador ocupa toda a área e mostra a aba Chat para voltar à
  conversa mantendo as abas do navegador.
- As abas rolam horizontalmente, com o botão de nova aba após a última. A barra
  de endereço navega ao pressionar Enter; não há botão Ir.
- A nova aba traz a marca AIvyn, busca central, histórico recente e restaura
  até oito abas abertas.
- Ctrl+T, Ctrl+W, Ctrl+Shift+T, Ctrl+L, Ctrl+Tab, Ctrl+1–9, F5 e Alt+setas
  funcionam enquanto o navegador está aberto.
- O perfil do navegador fica separado do WebView2 autenticado do AIvyn.
- O perfil local guarda até 40 endereços recentes e restaura até oito abas
  abertas. `Limpar histórico` apaga a lista recente; abas salvas e dados locais
  dos sites permanecem. O arquivo de estado não é enviado ao backend.

## Dados locais

O estado do workspace fica em `%LOCALAPPDATA%\Aivyn\Browser\workspace-state.json`.
Ele contém títulos, endereços completos (incluindo caminho, consulta e fragmento)
em texto legível, e a lista de abas que pode ser restaurada. O perfil WebView2
na mesma pasta pode manter cookies e armazenamento dos sites. A lista recente
tem um controle de limpeza, e cada aba pode ser fechada individualmente; a
interface ainda não oferece um comando para limpar todos os dados dos sites.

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
