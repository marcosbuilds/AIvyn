# 0012 — Escritas HTTP sem failover automático

Status: accepted<br>
Owner: Marcos<br>
Date: 2026-12-13<br>
Supersedes: trecho de fallback da decisão 0009

## Contexto

A decisão 0009 permitia trocar de origem API em respostas `404`, `405` e `5xx`.
Isso pode repetir cadastro, logout, conversa ou ação desktop depois de uma
resposta ambígua; também pode ler ou gravar em bancos diferentes se as origens
não compartilharem o mesmo estado.

## Decisão

- Nenhum cliente repete automaticamente uma escrita HTTP em outra origem.
- O app web envia escritas e leituras autenticadas somente ao primeiro host
  canônico configurado.
- Uma origem alternativa só pode ser usada para uma consulta pública de leitura
  explicitamente allowlistada, sem autenticação e sem efeito colateral. O
  frontend atual não tem essa consulta e usa apenas o host canônico.
- O cliente desktop mantém a origem primária para login, troca de código de
  sessão e validação de sessão. Uma falha é apresentada para nova tentativa
  explícita pela pessoa.
- A idempotência de `POST /api/ai/chat` evita executar novamente uma ação da
  mesma mensagem caso a pessoa precise verificar um resultado ambíguo.

## Consequências

Uma disponibilidade pública futura poderá usar fallback de leitura se o
endpoint for explicitamente allowlistado. Se o host canônico estiver
indisponível, autenticação e operações privadas falham de forma clara em vez de
mudar de base. O estado real dos hosts externos precisa ser confirmado antes
de publicação.

## Relação com deploy

`agents.md` define o destino atual do frontend estático como Netlify e o backend
como ACLClouds. As anotações Cloudflare preservadas em `docs/operations/` são
históricas e não devem ser interpretadas como autorização para publicar no
Worker.
