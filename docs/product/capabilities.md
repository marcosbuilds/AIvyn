# Capacidades e ambientes

| Ambiente | Capacidades pretendidas | Dependências e limites |
|---|---|---|
| Mobile | Conversar, solicitar tarefas, receber atualizações, aprovar ações e controlar o PC | Políticas do sistema operacional para execução em segundo plano e notificações |
| Web | Acesso principal à Vyn, memória, arquivos, atividade, contas e configurações | Conexão com a plataforma e sessão autenticada |
| Desktop | Ações locais, arquivos e aplicativos autorizados, visualização e controle remoto | Agente instalado, dispositivo ligado, pareado e online |
| Navegador dedicado | Perfis isolados, sessões, navegação e fluxos web permitidos | Navegador gerenciado, permissões por site e compatibilidade dos serviços |
| Serviços conectados | Operações por APIs oficiais e escopos concedidos | OAuth/credenciais protegidas, escopos, quotas e termos de cada fornecedor |
| Mail | Receber, enviar, pesquisar e relacionar mensagens ao contexto | Provedor de caixa postal, entrega, antispam, reputação e conformidade |

No checkout atual, navegação manual existe no app Windows. Automação pelo Brain segue no laboratório e não satisfaz ainda a capacidade de produção.

## Capacidades não equivalem a permissões universais

Uma conta conectada pode permitir leitura sem permitir envio, publicação, exclusão ou alteração. As permissões precisam ser granulares e visíveis.

Criação automatizada de contas em serviços terceiros só pode acontecer quando os termos e mecanismos oficiais permitirem. CAPTCHA, MFA, bloqueios, limites e outras proteções não devem ser contornados.

## Critério de lançamento

Cada capacidade deve ter: requisitos, permissões, riscos, comportamento em falha, evidências de sucesso e testes automatizados ou manuais documentados.
