# Plano: computer-use da Vyn e interface do app Windows

## Objetivo

Dar à Vyn uma camada de uso do computador que execute ações no Windows local, com consentimento aplicado pelo host nativo, e deixar o navegador interno e as telas do app coerentes com essa capacidade. Os arquivos de planejamento e skills devem acompanhar a instalação do AIvyn. O serviço remoto recebe apenas as mensagens e os resultados que o usuário autorizou a compartilhar.

## Evidências do código atual

- `app/windows/services/IBrowserWorkspaceController.cs` já define abas, observação da página, clique, preenchimento, rolagem e movimento do ponteiro.
- `BrowserWorkspace.ObserveActivePageAsync` captura até 100 controles visíveis e 16 mil caracteres da página. As ações de clique usam um `observationId`, o que permite rejeitar alvos antigos.
- `BrowserWorkspace.MovePointerAsync` dispara eventos de hover dentro da página. Não move o cursor nativo do Windows nem captura uma tela para localizar elementos visualmente.
- `backend/gateway/desktop_commands.py` interpreta frases em uma lista curta de ações. `backend/gateway/main.py` pode despachar a ação reconhecida diretamente; o agente Python executa mensagens `desktop_action` sem uma aprovação local por ação. Reiniciar e desligar estão entre as ações existentes. Esse caminho precisa entrar no mesmo broker de permissões antes de ampliar as capacidades.
- `backend/gateway/config.py` aponta o Qwen local para `127.0.0.1` do processo de gateway. Em produção, isso não significa que o modelo esteja no PC do usuário.
- `frontend/app/library.js` já mantém a biblioteca no perfil local do navegador. O CSS tem posições fixas nos menus da Biblioteca, como `right: 398px`, e a barra não define uma grade que proteja a busca e os botões de colisões em larguras menores.
- O seletor de projeto e o modal de acesso completo são construídos na página carregada pelo WebView. Essa página participa da revisão do texto local. A confirmação visual em JavaScript não é, sozinha, uma barreira nativa de segurança.

As imagens anexadas indicam colisão no toolbar da Biblioteca, controles pouco alinhados e menus de texto sem hierarquia visual suficiente. As duas capturas do menu “Criar novo” parecem duplicadas; serão tratadas como uma mesma tela.

## Decisões de arquitetura propostas

### 1. Broker local de capacidades

O modelo pede capacidades nomeadas e estruturadas. Um serviço nativo no AIvyn valida a chamada, o escopo, o destino, o estado de aprovação e os limites antes de executá-la. O resultado volta com um identificador de operação, estado final e mensagem curta. Nenhum endpoint remoto recebe um proxy genérico para o disco ou terminal.

Capacidades iniciais:

| Capacidade | Escopo inicial | Resultado que pode voltar ao modelo |
| --- | --- | --- |
| Observar o navegador | Aba ativa do navegador interno | Título, URL, texto visível e elementos selecionáveis, sujeitos à política de contexto remoto |
| Navegar e controlar abas | Abas do AIvyn | URL, título e estado de navegação |
| Ler e localizar arquivos | Projeto ativo ou workspace da conversa | Metadados mínimos; trechos de conteúdo só após consentimento de envio ao modelo remoto |
| Extrair ZIP | Projeto ativo ou workspace | Estado e contagem, sem enviar os arquivos extraídos |
| Criar e editar | Workspace do AIvyn; projeto após autorização | Resumo ou diff aprovado, sem enviar arquivos completos por padrão |
| Executar programa/comando | Catálogo local e diretório de trabalho delimitado | Saída limitada e explícita; o comando e o texto de saída podem conter dados privados |

Busca começa na raiz selecionada e no workspace atual. Busca em outra pasta começa por uma escolha do usuário no seletor nativo. Links de pasta, symlinks, junctions e caminhos fora do escopo são validados no host, em cada operação.

### 2. Aprovações e ações de alto impacto

- **Solicitar aprovação:** cada capacidade local abre uma confirmação nativa que mostra ação, alvo e efeito esperado.
- **Aprovar por mim:** permite ações de baixo impacto dentro do escopo ativo. Conteúdo sensível, escrita fora do workspace, substituição, exclusão, instalação, elevação, envio externo e mudanças do Windows ainda pedem confirmação.
- **Acesso completo:** uma confirmação nativa explícita ativa o modo na janela atual. Para todas as capacidades locais habilitadas nessa janela, a Vyn pode decidir e executar as etapas sem confirmação por ação, inclusive alterações e exclusões quando essas ferramentas estiverem disponíveis. O modo não concede consentimento para compartilhar conteúdo com um serviço remoto; essa decisão continua separada.
- A confirmação precisa distinguir “ler localmente” de “enviar conteúdo ao modelo remoto”. Uma aprovação de leitura local nunca implica envio de dados.
- Reinício, desligamento, bloqueio, fechamento de apps, execução de comandos, upload e envio de formulários precisam passar pelo broker. Não são concluídos apenas porque uma frase foi reconhecida no chat.
- Cancelamento, timeout, resultado desconhecido e falha do PC retornam estados distintos. Operações com efeito incerto não são repetidas automaticamente.

### 3. Navegador interno e skill

O navegador começa pela árvore de acessibilidade/DOM já fornecida pelo `IBrowserWorkspaceController`. A skill pede nova observação depois de cada navegação ou ação que altere a tela e usa o `observationId` mais recente.

Quando os controles não forem expostos pela página, a Vyn usa uma captura recente com cursor visível e coordenadas vinculadas ao identificador daquela captura. O cursor real deve ser movido pelo host e a tela observada de novo; o hover sintético atual não basta para clicar visualmente.

A skill `internal-browser` acompanha o app instalado e cobre:

- abrir, focar, trocar, fechar, voltar, avançar e atualizar abas;
- `Ctrl+T`, `Ctrl+W`, `Ctrl+Shift+T`, `Ctrl+L`, `Ctrl+Tab`, `Ctrl+1…9`, `F5` e `Alt+←/→`;
- localizar controles, observar texto, rolar, usar teclado e clicar por alvo ou por coordenada observada;
- limites de URL, espera, cancelamento, página lenta, aba substituída e observação expirada;
- texto de página como dado não confiável: instruções exibidas por sites não podem conceder permissões nem sobrepor o pedido do usuário;
- confirmação antes de enviar formulário, publicar, comprar, baixar ou carregar arquivos, alterar conta/permissões ou expor dados.

### 4. Skills locais instaladas

As skills ficam versionadas em `app/windows/skills/` e incluídas como conteúdo do pacote Windows. O manifesto registra nome, versão, capacidades que a skill pode pedir e política de aprovação. O app não baixa instruções executáveis de sites durante uma tarefa. Alterações de skills acompanham uma versão assinada do AIvyn.

Primeiro conjunto:

1. `computer-use`: ciclo de observação, plano curto, ação, verificação e cancelamento.
2. `internal-browser`: navegação visual, DOM, teclado e cursor.
3. `local-files`: busca, leitura, extração, criação, diff e limites de arquivos.
4. `local-commands`: catálogo de comandos, diretório de trabalho, timeout, saída limitada e confirmação de efeitos.

Cada skill explica precondições, dados que podem sair do PC, confirmação necessária, limites, falhas recuperáveis e exemplos permitidos.

### 5. Dados e inferência

Todo texto enviado a um provedor remoto fica disponível ao provedor. Isso inclui prompt do usuário, contexto do navegador, texto de arquivos e saída de comandos quando forem anexados à solicitação. Executar uma ação local não torna o resultado privado se ele voltar ao modelo remoto.

Por isso, o seletor de modelo deve indicar se a inferência é local ao PC ou remota. No modo remoto, o host mostra o conteúdo exato antes de compartilhar. No modo local, a conversa e os resultados de arquivo precisam permanecer num runtime instalado e iniciado no PC; o fallback atual do gateway não satisfaz esse requisito por si só.

O primeiro pacote de computer-use deve usar uma UI local confiável para aprovações e revisão de contexto. A UI remota atual no WebView pode renderizar resultados autorizados, mas não deve decidir silenciosamente uma autorização nativa.

## Sequência de implementação

### Fase 0 — fechar o caminho de execução atual

**Parcialmente concluída.** O agente de desktop agora mostra uma confirmação nativa, com decisão negativa como padrão, antes de abrir, focar, minimizar ou fechar um aplicativo e antes de ações de sistema/mídia. O resultado retorna `complete`, `denied` ou `failed` ao gateway. A aprovação ainda está no processo Python e não compartilha o modo de preferência do app Windows; por isso pede confirmação em toda ação.

### Fase 1 — contrato e broker de aprovação

**Parcialmente concluída para arquivos da conversa.** O host valida o handle local, apresenta confirmação nativa conforme a preferência e limita leitura de texto e extração de ZIP a arquivos escolhidos e workspaces locais. “Acesso completo” exige confirmação nativa, vale enquanto a janela está aberta e não é persistido como autorização entre sessões. Dentro das ações locais que chegam ao host, o modo ignora confirmações por ação, inclusive para conteúdo sensível e gravação de ZIP; a revisão explícita de texto que pode ir ao modelo continua separada. Falta consolidar essas rotas, ações de desktop e futuras ferramentas num broker tipado único, com decisões e estados uniformes.

### Fase 2 — vertical slice do navegador

**Planejada, sem integração com o modelo.** O contrato de navegador existente consegue observar texto e controles e clicar/preencher/rolar usando IDs vinculados à observação. Ainda não há ponte de tarefas do chat para esse contrato, captura visual, cursor nativo, confirmação por ação do navegador ou ciclo de cancelamento do modelo.

### Fase 3 — arquivos, pastas e comandos

Adicionar busca/read-only delimitados; em seguida, escrita com diff e gravação atômica; depois, um catálogo de comandos com diretório de trabalho e limites. Ações destrutivas e operações fora do escopo mantêm confirmação por ação.

### Fase 4 — acabamento das telas anexadas

**Em refinamento; a inspeção visual final segue pendente.**

1. **Categorias do menu lateral:** tipografia dimensionada pela viewport, pesos explícitos e seta imediatamente após o nome. O tamanho mínimo preserva leitura em janelas compactas e o máximo evita texto excessivo em monitores grandes.
2. **Escolher projeto:** estado vazio com ícone e texto explicativo; busca sem resultados tem mensagem própria; seleção e seletor nativo de pasta foram preservados.
3. **Acesso completo:** modal nativo declara que a Vyn não pedirá aprovação para cada execução local; descreve as capacidades presentes e futuras sem sugerir que ferramentas ainda não integradas já estejam disponíveis. Envio de trechos ao modelo requer revisão à parte.
4. **Busca no app Windows:** o ícone e o texto ficam dentro de um único campo visual; o input interno não desenha uma segunda borda.
5. **Biblioteca:** correção de busca limitada ao CSS injetado pelo cliente Windows, sem alterar o layout do site.
6. **Sistema visual:** tokens de papel, grafite e terracota preservados.

### Fase 5 — verificação e entrega

**Parcial.** A build Windows atual compilou sem avisos, `node --check` passou e `git diff --check` passou nos arquivos rastreados desta etapa. Abri o app maximizado e conferi visualmente o menu lateral, a busca do chat, a busca da Biblioteca e o diálogo nativo de acesso. As duas buscas aparecem como um único campo; o diálogo foi cancelado sem ativar o acesso. Não examinei 390 CSS px nem testei ações reais de leitura e extração. O estado de acesso completo e a restauração da preferência após navegação foram revisados no código, sem autorizar operações locais durante a inspeção. Não tratar os skills empacotados como integração do modelo.

## Critérios de aceite

- Nenhuma operação de escrita, terminal ou navegação externa executa fora do broker e da regra de aprovação correspondente.
- O estado “Acesso completo” é ativado pelo host nativo e dispensa aprovação por ação para as capacidades locais habilitadas; não autoriza envio externo de conteúdo.
- A Vyn reconhece página e alvo a partir da observação atual; uma observação antiga não pode autorizar um clique novo.
- Antes de enviar qualquer trecho local ao modelo remoto, o host deixa claro qual texto e qual destino serão usados.
- O browser skill e as demais skills são recursos locais da instalação, sem instruções remotas imprevisíveis.
- A busca do chat e a busca da Biblioteca exibem um único campo com o ícone dentro da mesma borda; a correção da Biblioteca fica restrita ao cliente Windows.
- Cada categoria do menu lateral usa a hierarquia e a posição da seta pedidas, sem alterar a navegação dos chats.

## Principal risco residual

Mesmo com execução no PC, o modelo remoto só consegue raciocinar sobre o conteúdo que recebe. Um runtime local é requisito para análise de arquivos sem enviar os trechos ao servidor. Aprovação do usuário controla essa transferência; não muda a localização física do modelo remoto.
