# Entrega e ambientes

## Raízes de deploy

- `frontend/` é o pacote estático publicado no Netlify. Não inclua segredos de servidor.
- `backend/` é a raiz de deploy ACLClouds; `main.py` é o ponto de entrada.
- `app/` é distribuído separadamente.
- `shared/` contém contratos pequenos usados entre componentes.

Arquivos de máquina, bancos locais, logs, caches, modelos e ambientes virtuais não pertencem aos pacotes de deploy. Artefatos gerados ficam em `backend/deploys/<data>/` ou `frontend/deploys/<data>/`.

## Verificação

Consulte o estado do branch e o workflow de build antes de promover uma versão. Esta documentação não confirma um deploy nem substitui uma verificação do ambiente de destino.

Mantenha segredos nos ambientes protegidos do serviço de deploy ou do CI. `.env`, certificados, tokens e chaves não entram em commits.
