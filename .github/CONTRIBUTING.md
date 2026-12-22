# Contribuindo com o aivyn

Mantenha cada mudança focada em uma responsabilidade e descreva somente comportamentos presentes no código.

## Branches e commits

- `main` é a linha estável e recebe mudanças por Pull Request.
- Use as branches de responsabilidade `work/backend`, `work/web`, `work/windows` ou `work/docs`.
- Use mensagens específicas no formato `tipo(área): alteração`.
- Não inclua credenciais, bancos locais, logs, caches, modelos, dados de treino ou registros locais de licença no Git.

## Verificação

- Backend: em `backend/`, execute `python -m pytest -q` com o ambiente virtual do projeto ativo.
- Cliente Windows: na raiz do repositório, execute `dotnet build app\windows\Aivyn.Windows.csproj`.
- Web: confira as larguras desktop e compacta.
- O Brain tem repositório próprio; não inclua arquivos de pesquisa dele em mudanças do AIvyn.

## Pull Requests

Explique a mudança, liste as verificações realmente executadas e registre limitações restantes. Mantenha cada PR em uma responsabilidade e aguarde a revisão antes do merge.