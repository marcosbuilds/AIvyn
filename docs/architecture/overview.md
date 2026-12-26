# Arquitetura

O AIvyn é composto por três superfícies: web, backend e clientes locais. Cada uma tem uma responsabilidade clara e comunica com as outras por contratos explícitos.

## Fronteiras

- O backend autentica operações e determina o proprietário dos dados.
- A interface apresenta o estado recebido do backend; não é fonte de autorização.
- O PC decide se aprova a conexão de um novo dispositivo.
- Chat e status da memória aparecem em áreas distintas. A tela de Memória mostra a contagem retornada pela API.
- O Brain é mantido no repositório separado [brain](https://github.com/marcosbuilds/brain) e não é parte desta linha pública de produção.

A presença de uma pasta ou módulo não confirma disponibilidade em produção.
