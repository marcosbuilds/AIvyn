# Permissões e aprovações

**Estado:** requisitos de segurança, não catálogo de permissões já disponíveis.
As capacidades locais presentes estão em
[estado do checkout](../architecture/current-state.md).

## Princípio

Conectar um serviço ou dispositivo não concede autorização ilimitada.

## Escopos por capacidade

Exemplos: visualizar, pesquisar, criar rascunho, editar, enviar, publicar, excluir, baixar arquivo, executar ação local, controlar entrada, transferir arquivo e administrar configurações.

Cada conector e executor deve declarar exatamente quais operações oferece.

## Aprovação

Exigir confirmação humana proporcional ao impacto para: envio de mensagens externas, publicação, compras, transferências, exclusões, compartilhamento de arquivos, mudanças de segurança, operações financeiras e criação/alteração de contas quando aplicável.

A aprovação deve apresentar alvo, conteúdo/dados envolvidos e consequência esperada. Não usar um consentimento genérico para cobrir operações futuras sem relação.

## Revogação

O usuário deve poder interromper uma tarefa, desconectar um serviço, remover um dispositivo e revogar sessões. A revogação deve bloquear novas operações e tratar tarefas em execução conforme política segura.
