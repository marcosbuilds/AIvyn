# Modelo de segurança

## Ativos a proteger

- Identidade, sessões e dados de conta.
- Memória pessoal, conversas e arquivos.
- Tokens OAuth, cookies, senhas e chaves de agentes.
- Acesso aos computadores e dispositivos.
- Histórico de tarefas e evidências.
- Endereços e mensagens de e-mail.

## Principais ameaças

- Acesso cruzado entre usuários.
- Roubo ou reutilização de sessão.
- Agente associado ao usuário ou dispositivo errado.
- Prompt injection em páginas, documentos e mensagens.
- Execução de ação fora da allowlist.
- Vazamento de segredo em logs, memória ou prompts.
- Abuso de API, força bruta e sequestro de conta.
- Comprometimento de perfil do navegador.
- Operação externa não autorizada.
- Falsa declaração de sucesso.

## Controles necessários

- Autenticação forte e sessões revogáveis.
- Autorização server-side em cada operação.
- Isolamento por tenant/user em banco, cache, fila e armazenamento.
- Separação de identidades de usuário, agente e conector.
- Cofre de segredos e escopos mínimos.
- Allowlist de ferramentas e validação de argumentos.
- Tratamento de conteúdo externo como dado não confiável, nunca instrução privilegiada.
- Aprovação contextual para operações de alto impacto.
- Auditoria e evidências sem segredos.
- Rate limiting, proteção contra replay e limites de payload.
- Backup, restauração e teste de recuperação.

## Princípio

Modelo de IA não decide sozinho autorização. A decisão de permissão deve ser aplicada por código determinístico no backend/executor.

## Gate de lançamento

Revisão de ameaça, testes de autorização negativa, teste de isolamento entre usuários, pentest proporcional ao risco, revisão de dependências e plano de resposta a incidentes.
