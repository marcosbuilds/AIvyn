# aivyn

AI that helps you Visualize Your Mind.

![Ilustração em aquarela sobre continuidade entre computador, telefone e caderno](docs/brand/illustrations/aivyn-workspace-continuity.png)

aivyn conecta experiências autorizadas entre dispositivos. A aprovação de um novo dispositivo sempre fica com a pessoa no PC.

## Projetos

- **AIvyn**: este repositório reúne a aplicação e o código do produto. O código está sob [Apache-2.0](LICENSE); veja [LICENSING.md](LICENSING.md) para o escopo.
- **Vyn Brain**: [AIvyn-Brain](https://github.com/marcosbuilds/AIvyn-Brain) é um projeto separado, mantido por [@itsmarcos](https://github.com/itsmarcos). O repositório está privado durante treinamento e avaliação. Esta linha pública do AIvyn não inclui nem integra o Brain em produção.

## Organização

- `backend/`: API e gateway; raiz de deploy ACLClouds.
- `frontend/`: site e PWA estáticos; raiz de deploy Netlify.
- `app/`: clientes de plataforma, agente local e scripts.
- `shared/`: contratos pequenos compartilhados entre clientes e backend.
- `docs/`: arquitetura atual, fluxos de uso e identidade visual.
- `local/`: estado local ignorado pelo Git. Não inclua dados de máquina em commits ou artefatos de deploy.

## Desenvolvimento

Backend (com o ambiente virtual do projeto ativo):

```powershell
Set-Location backend
python -m pytest -q
```

Cliente Windows:

```powershell
dotnet build app\windows\Aivyn.Windows.csproj
```

A presença de código neste repositório não confirma o estado publicado de um serviço. Confira o commit e o ambiente de destino antes de descrever um deploy.

## Licença e termos

O código usa Apache-2.0. Os termos de uso do produto são separados dessa licença. Não inclua neste repositório registros de licença locais, identificadores por máquina, credenciais, bancos ou arquivos de treino.
