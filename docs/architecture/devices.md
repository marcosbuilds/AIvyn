# Dispositivos e continuidade

Este documento define requisitos de arquitetura para dispositivos e aprovação.
Não confirma clientes móveis nem integração completa; veja o
[estado do checkout](current-state.md).

## Tipos

- Navegador web.
- Aplicativo móvel.
- Computador com agente local.
- Futuras interfaces ou dispositivos autorizados.

## Vínculo

O usuário inicia o pareamento, vê a identidade do dispositivo, confirma a vinculação e pode revogar o acesso. O dispositivo precisa provar sua identidade em reconexões; o servidor não deve confiar apenas em IP, nome ou User-Agent.

## PC opcional

A ausência de PC não deve bloquear cadastro, conversa, memória, arquivos ou capacidades que rodam na plataforma.

## Conexão do agente

Preferir conexão de saída autenticada do agente até o backend, evitando expor portas locais publicamente. O canal precisa de autenticação mútua adequada, rotação de credenciais, heartbeat, limites de tamanho, proteção contra replay e revogação.

## Roteamento

Toda ação deve ser direcionada a um device_id/agent_id pertencente ao usuário autorizado. É proibido selecionar “o primeiro agente conectado” em uma lista global como critério de roteamento multiusuário.

## Estados visíveis

Desconectado, conectando, aguardando aprovação, conectado, ocupado, indisponível, revogado e erro de sincronização devem ser distintos e honestos.
