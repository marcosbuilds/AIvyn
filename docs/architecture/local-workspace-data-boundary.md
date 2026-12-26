# Dados de projetos e arquivos locais

**Estado:** implementação presente no checkout Windows em 24/12/2026. O modelo
remoto não recebe acesso geral ao disco ou ao terminal.

## Onde os dados ficam

- Workspaces por conversa ficam em `%LOCALAPPDATA%\AIvyn\Workspaces`.
- O registro de projetos fica em `%LOCALAPPDATA%\Aivyn\projects.json`. Ele
  guarda nomes e caminhos de pastas escolhidas pela pessoa; os arquivos
  continuam na pasta original.
- O seletor nativo do Windows cria identificadores temporários para os arquivos
  escolhidos. O host mantém os caminhos em memória enquanto a janela está aberta.
- A interface guarda localmente, no `localStorage` do WebView2 autenticado, o
  nome, tipo, tamanho e alguns marcadores dos anexos vinculados a mensagens. O
  código inspecionado não tem rotina específica para remover esses registros;
  eles podem permanecer no perfil até que os dados locais do site sejam limpos.
- A Biblioteca web grava itens e arquivos no IndexedDB do navegador. Esse
  conteúdo não é sincronizado pelo backend.

## O que pode chegar ao serviço de IA

Escolher um arquivo não envia seus bytes nem o caminho local ao backend. Para
formatos de texto permitidos, o host pode ler o arquivo no PC e mostrar um
trecho editável. A pessoa precisa revisar e confirmar o envio antes de o trecho
entrar na mensagem da conversa.

Depois da confirmação, o trecho vira conteúdo da mensagem e pode ser enviado ao
provedor de IA configurado. O backend também persiste esse conteúdo na conversa
local; apagar a conversa remove as linhas ativas, mas não define expurgo de
backups futuros.

O backend tem campos para metadados limitados de anexos. No código de frontend
inspecionado, a requisição de chat envia a mensagem e o indicador
`local_context_approved`, mas não envia a lista de metadados. Não presuma que
nomes de anexos aparecem na API até o cliente enviar esses campos.

O rótulo local do anexo não inclui o caminho completo e não é enviado na
requisição de chat. A aplicação não oferece um controle específico para apagar
os rótulos guardados no perfil do WebView2; prazo e exclusão desses dados locais
continuam pendentes.

Arquivos ZIP são extraídos pelo host Windows para uma pasta nova dentro do
workspace da conversa ou da pasta do projeto escolhido. Os arquivos extraídos
ficam no PC. A extração valida caminhos e links e aplica limites de tamanho,
quantidade e profundidade.

## Aprovação no Windows

- **Solicitar aprovação:** o host pede confirmação nativa para cada leitura ou
  extração.
- **Aprovar por mim:** permite leitura de arquivos escolhidos, salvo nomes
  considerados sensíveis. Extração ZIP continua pedindo confirmação.
- **Acesso completo:** exige uma confirmação nativa. Na sessão atual, permite
  leitura e extração sem novo aviso para arquivos não classificados como
  sensíveis. Arquivos sensíveis continuam pedindo confirmação.

O host limita as operações às capacidades implementadas: escolher arquivos,
ler formatos de texto e extrair ZIP. Não oferece busca geral, edição arbitrária,
exclusão, sobrescrita ou shell para o modelo.

## Limites de confiança

As confirmações de acesso e de acesso completo são exibidas pelo host nativo.
A revisão do trecho compartilhado é renderizada no WebView da aplicação; o
conteúdo aparece em memória nessa superfície antes do envio. A proteção depende
de a janela carregar código AIvyn confiável.

Uma permissão para ler localmente não autoriza enviar o conteúdo ao modelo. O
envio sempre exige a etapa separada de revisão. Este fluxo não integra o Brain
Lab nem conecta o modelo a ferramentas gerais do computador.

Versões antigas podiam guardar texto extraído em registros de conversa. O
código atual não reinsere esse texto legado no contexto do modelo. Os registros
antigos não são apagados automaticamente; uma limpeza exigiria regra de
retenção e escopo por conta.
