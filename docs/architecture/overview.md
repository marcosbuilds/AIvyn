# Arquitetura

O AIvyn é composto por três superfícies: web, backend e clientes locais. Cada uma tem uma responsabilidade clara e comunica com as outras por contratos explícitos.

## Fronteiras

- O backend autentica operações e determina o proprietário dos dados.
- A interface apresenta o estado recebido do backend; não é fonte de autorização.
- O PC decide se aprova a conexão de um novo dispositivo.
- Conversas e memória pessoal são áreas distintas, com controles próprios.
- O Brain é mantido no repositório separado [AIvyn-Brain](https://github.com/marcosbuilds/AIvyn-Brain) e não é parte desta linha pública de produção.

A presença de uma pasta ou módulo não confirma disponibilidade em produção.
