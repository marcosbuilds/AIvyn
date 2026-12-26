# Plano de ecossistemas aivyn

**Estado:** proposta sem cronograma aprovado. As fases são trabalho futuro e
não comprovam integração; compare com o [estado atual](../architecture/current-state.md).

## Direção

O produto é `aivyn` — `AI that helps you Visualize Your Mind.` O próximo ciclo
deve consolidar uma jornada curta e confiável antes de abrir novas superfícies:
criar conta, entrar, encontrar o PC, aguardar aprovação e usar a capacidade
autorizada.

## Fases propostas

### 1. Fechar a fundação de conta e conexão

- publicar o backend atual no ACLClouds;
- aceitar `api.itsaivyn.com` na origem e validar CORS/TLS/WebSocket;
- testar cadastro, login, logout, sessão expirada e erro de indisponibilidade;
- manter estados honestos: carregando, procurando o PC, aguardando aprovação,
  conectado, indisponível e tentando novamente;
- registrar migração/backup do SQLite antes de qualquer mudança de persistência.

### 2. Completar o primeiro ecossistema autenticado

- `/app/`: início, atividade, dispositivos, memória e configurações;
- recuperação de conta sem prometer entrega de e-mail antes de existir um
  provedor real;
- perfil inicial editável, com revisão de dados e controles de sessão;
- tela de conexão do PC com aprovação sempre decidida pelo PC;
- observabilidade mínima: health check, logs rotacionados e eventos de erro sem
  dados sensíveis.

### 3. Criar os contratos de continuidade

- identidade do usuário, dispositivo e sessão separados;
- memória pessoal sempre filtrada pelo proprietário no backend;
- preferências de memória explícitas e reversíveis;
- importação de continuidade curada, sem transformar documentos de instrução em
  fatos do usuário;
- versionar contratos compartilhados em `shared/` antes de novas integrações.

### 4. Abrir superfícies auxiliares

- `help.itsaivyn.com`: guias curtos para conta, conexão e privacidade;
- `status.itsaivyn.com`: só depois de existir uma fonte operacional real;
- `download.itsaivyn.com`: instalador assinado, checksum, canal e rollback;
- `mail.itsaivyn.com`: somente após SMTP, recebimento, DKIM, DMARC, antispam,
  retenção e bounces testados.

### 5. Integrações futuras

- primeiro adapters por API oficial/OAuth, com escopos separados;
- cada integração precisa de contrato de autorização, refresh, revogação,
  limites e tratamento de falha;
- e-mail, calendário, arquivos e automações entram como módulos independentes,
  sem transformar o núcleo de conta em um painel genérico;
- ações externas começam como rascunho ou prévia e exigem aprovação quando
  representarem o usuário.

## Critério para iniciar a próxima interface

Uma interface só entra no próximo ciclo quando houver: tarefa do usuário
definida, fonte de dados real, estados de carregamento/erro/vazio, contrato de
permissão, breakpoint compacto, teste de teclado e um caminho de rollback.

## Decisões ainda abertas

- onde ficará a persistência de produção após o período de continuidade do
  ACLClouds;
- se o rewrite de Host será feito na borda Cloudflare ou no proxy do ACLClouds;
- provedor de e-mail transacional e política de recuperação;
- canal de distribuição assinado do agente Windows.
