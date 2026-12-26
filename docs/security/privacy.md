# Controles técnicos de privacidade

Este documento descreve controles de implementação. A explicação pública para
as pessoas fica em legal/privacy.md; o inventário e os prazos propostos ficam em
legal/data.md.

## Minimização

Coletar e manter somente os dados necessários para a finalidade informada. Não
exigir gênero nem data de nascimento completa para o núcleo da conta. A decisão
vigente mantém o histórico de conversa no backend até a pessoa apagá-lo; a
retenção de logs, tarefas, backups e dados derivados ainda precisa de contrato
operacional.

## Transparência

Explicar quando os dados permanecem localmente, quando são sincronizados e quando são enviados a um provedor de inferência ou serviço externo.

## Memória

O histórico conversacional não é memória pessoal. Não gravar mensagens na
memória automaticamente: cada registro exige confirmação explícita. Registros
legados sem confirmação ficam fora da recuperação até serem confirmados ou
apagados. `never` impede gravação e recuperação de memória pessoal. Apagar uma
conversa não apaga memórias confirmadas independentes.

## Criptografia

Usar TLS em trânsito e criptografia em repouso para dados sensíveis. Definir gestão de chaves, rotação e recuperação. Não prometer criptografia ponta a ponta contra o próprio servidor se o servidor ou o provedor de inferência precisar processar o conteúdo em texto claro.

## Consentimento e controle

A pessoa deve controlar fontes conectadas, escopos, sincronização e compartilhamento. Desconectar uma fonte deve impedir novas leituras e seguir a política documentada para dados já importados.

## Limites de implementação

- Não colocar tokens, cookies ou credenciais em memória conversacional, logs,
  localStorage ou artefatos de frontend.
- Na superfície web atual, tokens de sessão ficam somente em `sessionStorage`,
  limitado à aba, e chaves legadas de `localStorage` são removidas na abertura
  do app. A lista de contas lembradas em `localStorage` mantém somente o e-mail
  de login; nomes e perfil são removidos ao abrir a lista. Isso reduz dados
  persistentes no navegador, mas ainda não substitui a migração
  para cookie `HttpOnly`, `Secure` e `SameSite` com contrato de domínio/CORS.
- Derivar ownership da sessão no backend; não confiar em user_id ou device_id
  fornecidos isoladamente pelo navegador.
- Conversas, mensagens e memórias filtram por `user_id` obtido da sessão. O
  identificador de envio é reservado em transação para que uma repetição não
  execute a mesma ação desktop duas vezes.
- Escritas HTTP não trocam automaticamente para uma origem alternativa. Leituras
  autenticadas também ficam no host canônico para evitar misturar bancos.
- O histórico é salvo em SQLite local no protótipo; não há backup/restauração de
  produção implementados. A exclusão remove os dados ativos, mas o ciclo de
  cópias de backup ainda está em aberto.
- O navegador Windows guarda títulos e endereços completos recentes, além de
  abas restauráveis, em `%LOCALAPPDATA%\Aivyn\Browser\workspace-state.json`.
  O JSON fica em texto legível. `Limpar histórico` remove só a lista recente;
  dados de sites do perfil WebView2 e abas que ainda estão abertas permanecem.
  Esse estado não é enviado ao backend.
- O fluxo de arquivos Windows mantém originais e arquivos extraídos no PC. A
  interface também grava nome, tipo, tamanho e marcadores dos anexos no
  `localStorage` do WebView2. Esses metadados não são enviados à API, mas o
  código inspecionado não oferece limpeza por conversa nem controle específico
  de exclusão. O prazo local ainda não está definido.
- Um trecho de arquivo só entra na mensagem depois de revisão e confirmação. O
  backend guarda a mensagem na conversa ativa e pode encaminhá-la ao provedor
  configurado; apagar a conversa não expurga cópias já retidas por provedores
  ou backups ainda sem política operacional.
- Registrar a finalidade e o destino antes de enviar conteúdo a um modelo,
  conector ou executor externo.
- Tratar páginas, arquivos e mensagens externas como dados não confiáveis.

## Exclusão e exportação

Definir procedimentos testados para exportar os dados do usuário e eliminar dados ativos, cópias derivadas e backups de acordo com a política de retenção e obrigações aplicáveis.
