# 0011 — Histórico no servidor e memória pessoal confirmada

Status: accepted by user request<br>
Owner: Marcos<br>
Date: 2026-12-13

## Contexto

O navegador era a fonte do histórico enviado em cada chamada de chat. O backend
também copiava automaticamente mensagens do usuário e da resposta para a
memória pessoal, sem aplicar a preferência `memory_preference`. Isso misturava
continuidade de conversa com lembranças persistentes e permitia que o cliente
enviasse turnos anteriores ou mensagens `system` fabricadas.

## Decisão

- O backend é a fonte do histórico. O cliente envia somente a mensagem nova,
  seu identificador idempotente e, quando existe, o identificador da conversa.
  O servidor deriva o proprietário da sessão, carrega o contexto e nunca aceita
  mensagens `system` fornecidas pelo browser.
- O histórico fica no banco ativo do servidor até a pessoa apagar a conversa.
  Listar, ler, salvar uma memória derivada e apagar sempre filtram pelo
  `user_id` verificado.
- Repetições do mesmo `message_id` devolvem a resposta salva ou informam que o
  envio ainda está pendente/fracassou. O servidor não executa de novo uma ação
  desktop para a mesma chave. A reserva é transacional; a conclusão não
  recria uma conversa apagada durante a geração.
- A conversa não escreve automaticamente na memória pessoal. Cada memória exige
  ação explícita e o backend busca o texto da mensagem original. O valor legado
  `automatic` não autoriza gravação automática.
- Memórias antigas sem marca de confirmação continuam pendentes e não entram
  em recuperação. `never` bloqueia confirmação nova e recuperação; `ask` e
  `automatic` permitem confirmação explícita por registro.
- Apagar conversa remove suas mensagens ativas. Uma memória confirmada é um
  registro separado e sobrevive à exclusão da conversa; deve ser apagada na
  área Memória.
- NVIDIA recebe somente a instrução do sistema e a mensagem atual. Histórico e
  memórias confirmadas são enviados apenas ao modelo local configurado.
- A persistência implementada usa SQLite local de desenvolvimento. Não publicar
  como retenção de produção até migrar para PostgreSQL, habilitar volume
  persistente e definir/testar backup, restauração e exclusão de cópias.

## Consequências

O histórico atravessa recargas e dispositivos que consultem o mesmo backend.
O painel permite selecionar e apagar conversas e confirmar ou apagar memórias.
O servidor limita contexto do modelo às 20 mensagens mais recentes; a
interface pagina mensagens em grupos de 100 e listas de conversas e memórias
em grupos de 50. Os itens anteriores continuam navegáveis até o fim.

Pedidos para a mesma conversa são serializados com um lock em memória do
processo. Esse mecanismo não coordena múltiplos workers e não é a solução de
produção para ordenação compartilhada.

Se uma ação desktop não recebe resposta a tempo, o backend registra o turno
como `unknown`, sem reenviá-lo. A interface pede que a pessoa verifique o PC;
uma reconciliação automática de resposta atrasada ainda não está implementada.

Excluir uma conversa remove suas linhas ativas no SQLite. Excluir uma memória
remove também sua entrada no índice FTS. Nenhuma dessas exclusões remove
conteúdo já transmitido a um provedor durante uma solicitação nem define
expurgo de backups; esses pontos continuam pendentes para produção.

## Verificação

O contrato e as rotas foram implementados localmente. A suíte de testes não foi
executada nesta rodada. A revisão negativa de isolamento e do caminho de
idempotência permanece necessária antes de qualquer publicação.
