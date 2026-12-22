# Estado atual do repositório

Este resumo descreve o código desta linha pública. Não é uma auditoria independente nem confirma o estado de um ambiente publicado.

## Componentes

- `frontend/` contém o site estático e a PWA.
- `backend/` contém a API e o gateway.
- `app/` contém clientes e ferramentas locais.
- `shared/` contém contratos compartilhados.
- O Brain é mantido no repositório separado [AIvyn-Brain](https://github.com/marcosbuilds/AIvyn-Brain). Ele não faz parte deste código público nem da linha de produção descrita aqui.

## Limites de leitura

Um fluxo presente no código pode depender de configuração ou serviço externo. A documentação não trata um protótipo como disponibilidade confirmada e não expõe dados locais, pesos de modelos ou registros de licença.

O conteúdo de `local/`, bancos, caches, logs, credenciais e ambientes virtuais não pertence a commits nem a pacotes de deploy.
