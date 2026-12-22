# Entrega e ambientes

## Componentes

- `frontend/` contém a experiência estática publicada como site e PWA.
- `backend/` contém a API e o gateway.
- `app/` reúne os clientes de plataforma e ferramentas locais.
- `shared/` contém contratos usados entre componentes.

## Limites da publicação

O código identifica os componentes e os destinos de deploy previstos, mas não confirma a versão atualmente publicada. O estado de máquina, bancos locais, logs, caches, modelos, ambientes virtuais, chaves e certificados não fazem parte dos artefatos públicos.
