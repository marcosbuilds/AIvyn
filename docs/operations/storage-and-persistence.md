# Armazenamento e persistência

## Decisão provisória

O SQLite atual continua adequado para desenvolvimento, testes e cache local.
Não deve ser a base de contas, sessões, ownership, memória sincronizada ou
caixa postal em produção.

O protótipo local agora também grava conversas no banco SQLite do gateway e
memórias pessoais no SQLite local de memória. O histórico de chat permanece até
exclusão explícita pela pessoa; memórias só são usadas após confirmação
individual. Esse comportamento não torna o SQLite local uma base operacional de
produção nem implementa expurgo de backups.

Para produção, a base principal deve ser PostgreSQL. O Supabase pode fornecer
PostgreSQL, backups e storage, mas é uma dependência externa e só deve entrar
com credenciais fora do frontend, RLS testado e plano de exportação. Se a
prioridade for manter tudo no ACLClouds, usar PostgreSQL gerenciado ou instalado
no próprio servidor somente depois de confirmar volume persistente, backup
automatizado, restore ensaiado, monitoramento e atualização segura.

O SSD do ACLClouds serve para o sistema, logs rotacionados, filas temporárias e
cache. Não guardar modelos, anexos ou a caixa postal em um SQLite no disco do
container sem volume persistente. Arquivos grandes devem ir para object storage
com URLs temporárias e registro de ownership na base.

## Isolamento obrigatório

Toda tabela de conta, sessão, memória, dispositivo, conector, mensagem e arquivo
deve carregar `user_id` ou `account_id`. Consultas nunca podem aceitar apenas um
ID fornecido pelo navegador; o backend deriva o proprietário da sessão e filtra
por ele. No Supabase, repetir a regra em RLS. No ACLClouds, repetir a regra no
service layer e em testes negativos.

Guardar apenas o mínimo necessário, criptografar backups, separar chaves por
ambiente, registrar auditoria de acesso e oferecer exclusão/exportação por
conta. Tokens de provedores de IA devem ficar criptografados e nunca no
`localStorage` nem no ZIP do frontend.

## Migração em etapas

1. Definir schema PostgreSQL e migrações para contas, sessões, dispositivos,
   memória, conectores e mensagens.
2. Implementar repositórios com ownership explícito e validar isolamento.
3. Fazer export/import de uma conta de teste e validar restore em ambiente
   separado.
4. Migrar somente dados aprovados; manter SQLite apenas em desenvolvimento.
5. Só depois ativar memória sincronizada e caixa de entrada para contas reais.
