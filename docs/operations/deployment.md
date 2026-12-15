# Deploy e ambientes

## Destinos definidos pelo workspace

`agents.md` é a instrução operacional vigente:

- `frontend/` é o pacote estático para Netlify. Não deve conter segredos de
  servidor.
- `backend/` é a raiz ACLClouds; `backend/main.py` é o ponto de entrada.
- `app/` é a fonte dos clientes e do agente local. Estado de máquina fica em
  `local/`; não incluir caches, modelos, logs ou ambiente virtual em pacotes de
  deploy.
- `shared/` contém somente contratos pequenos e com poucas dependências.
- Artefatos de deploy ficam em `frontend/deploys/<data>/` e
  `backend/deploys/<data>/`.

Os documentos de Cloudflare preservados no repositório registram uma topologia
e tentativas anteriores. Não são instruções ativas de publicação nem mudam o
destino Netlify declarado no `agents.md`.

## Estado desta implementação

As mudanças locais de conversa e memória foram feitas para o sandbox. O banco
principal continua SQLite e as conversas/memórias usam SQLite local. Não enviar
essa implementação a ACLClouds para contas reais antes de migrar a persistência
de produção para PostgreSQL, confirmar volume persistente e aprovar/testar
backup, restauração, ownership e exclusão de cópias.

Nenhum deploy foi realizado nesta rodada. O estado efetivamente publicado deve
ser verificado no provedor antes de uma promoção.

## Desenvolvimento local

O preview isolado usa a página em `http://127.0.0.1:4178/app/` e backend em
`http://127.0.0.1:4179`. O script
`backend/scripts/start_local_login_sandbox.ps1` grava banco e logs em
`local/data/local-test/`, que é ignorado pelo Git. Não copie essa pasta para um
pacote de deploy.

## Preparação para publicação futura

1. Atualizar o artefato estático a partir de `frontend/`, sem `backend/`,
   credenciais ou dados locais.
2. Empacotar `backend/` sem banco, logs, `.venv`, tokens, certificados ou chaves.
3. Migrar dados e schema para PostgreSQL gerenciado com ownership validado.
4. Definir prazo operacional de logs, backups, restore e exclusão de dados.
5. Validar API canônica, CORS, WebSocket, CSP, sessão e rotas do frontend.
6. Conferir o conteúdo publicado e ter rollback identificado por commit.

## Histórico Cloudflare / ACLClouds

Em 11 e 12 de dezembro de 2026 foram registrados um Worker `aivyn`, Routes de
superfície e um alias `api.itsaivyn.com` que ainda falhava no aceite de Host.
Essas observações são históricas e podem ter mudado. Consulte
`cloudflare-deploy.md`, `cloudflare-and-mail.md` e a decisão 0009 apenas para
entender a transição anterior. A decisão 0012 desativa fallback automático de
escritas e leituras autenticadas.
