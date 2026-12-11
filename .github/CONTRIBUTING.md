# Contribuindo com o aivyn

O aivyn é uma plataforma de inteligência pessoal que mantém continuidade entre web, Windows e serviços autorizados.

## Fluxo de trabalho

- `main` é a linha estável e recebe mudanças somente por Pull Request.
- Use uma branch curta a partir de `main`: `work/windows`, `work/web`, `work/backend` ou `work/docs`.
- Faça commits pequenos, com uma intenção clara.
- Abra o PR com contexto, evidência de verificação e riscos conhecidos.
- Nunca adicione senhas, tokens, chaves, banco local, logs, modelos ou caches.

## Ambiente

1. Copie `.env.example` para `.env` apenas no seu ambiente local.
2. Preencha valores privados fora do GitHub.
3. Para o backend, use `app\\.venv\\Scripts\\python.exe -m pytest -q` a partir de `backend/`.
4. Para o agente Windows, use o SDK .NET 8 e o projeto `app/windows/Aivyn.Windows.csproj`.
5. Para o frontend, sirva `frontend/` como site estático e verifique as rotas em largura desktop e compacta.

## Pull Requests

- Explique o problema e a solução.
- Liste testes executados e resultados.
- Inclua capturas somente quando uma mudança visual exigir comparação.
- Marque dependências externas, migrações ou mudanças de configuração.
- Aguarde a revisão e o CI antes do merge.
