# Confiabilidade e operação

## Métricas mínimas

- Disponibilidade por serviço.
- Latência de conversa e execução.
- Taxa de sucesso verificado por tipo de tarefa.
- Taxa de falha e resultado parcial.
- Tempo de reconexão do agente.
- Erros de sincronização.
- Taxa de recuperação de tarefas após falha.
- Custo por tarefa e por usuário ativo.

## Observabilidade

Logs estruturados, métricas e traces devem usar IDs de correlação. Evitar conteúdo de conversas, segredos, cookies e dados pessoais nos logs. Acesso a logs deve ser controlado e auditável.

## Continuidade

Definir backup, RPO/RTO, restauração testada, migrações seguras e comportamento quando um serviço externo ou modelo estiver indisponível.

## Estados de tarefa

Queued, running, waiting_approval, succeeded, partially_succeeded, failed, cancelled e unknown devem ter semântica explícita. Não converter timeout em sucesso presumido.
