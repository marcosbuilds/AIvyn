# GitHub, ambientes e releases

## Branches

- `main`: linha estável e protegida.
- `work/windows`: agente Windows e recursos locais.
- `work/web`: frontend estático/PWA e experiência no navegador.
- `work/backend`: FastAPI, gateway, integrações e persistência.
- `work/docs`: arquitetura, produto, segurança e operação.

Toda mudança entra por Pull Request contra `main`. O CI valida backend, frontend e o agente Windows quando a plataforma disponível permitir.

## Variáveis de ambiente

O arquivo `.env.example` documenta nomes e valores de desenvolvimento sem segredos. Cada colaborador deve criar um `.env` local, que permanece ignorado. Valores de produção ficam nos ambientes protegidos do provedor de deploy ou no armazenamento de segredos do CI.

Variáveis principais:

- Backend: `ORBIT_HOST`, `ORBIT_PORT`, `ORBIT_PAIRING_TTL_SECONDS`, `ORBIT_SESSION_TTL_SECONDS`, `AIVYN_ALLOWED_ORIGINS`.
- IA local opcional: `ORBIT_LOCAL_AI_URL`, `ORBIT_LOCAL_AI_MODEL`.
- Provedor externo opcional: `ORBIT_NVIDIA_API_URL`, `ORBIT_NVIDIA_MODEL` e a chave armazenada fora do repositório.
- PC pareado: `ORBIT_AGENT_URL` e `ORBIT_AGENT_CERTIFICATE` somente no agente ou no ambiente protegido.

Nunca copie valores reais para issues, PRs, README, frontend ou arquivos de deploy.

## Deploy

O frontend é estático e tem destino Netlify a partir de `frontend/`, conforme
`agents.md`. O backend é extraído na raiz do ACLClouds e iniciado com
`python main.py`. Antes de promover, gere um artefato limpo e valide o health
check e as rotas públicas. O agente Windows é distribuído separadamente.

Os guias Cloudflare são históricos e não devem ser executados como instrução de
deploy sem uma decisão nova sobre o provedor. A persistência SQLite atual não
está aprovada para publicação de conversas ou memória de contas reais.
