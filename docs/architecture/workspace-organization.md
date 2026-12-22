# Organização do repositório

Cada diretório de primeiro nível tem uma responsabilidade:

- `backend/`: API e gateway, implantados separadamente.
- `frontend/`: experiência web estática.
- `app/`: clientes de plataforma, agente local e scripts.
- `shared/`: contratos usados por mais de uma superfície.
- `docs/`: documentação do comportamento público e da marca.
- `local/`: estado de máquina ignorado pelo Git.

O Brain tem repositório próprio. Seus dados de treino, modelos, experimentos e identificadores locais não pertencem ao histórico público do AIvyn.

Não crie uma segunda cópia de código ou de assets ao lado da fonte canônica. Arquivos gerados e específicos da máquina ficam em `local/`.
