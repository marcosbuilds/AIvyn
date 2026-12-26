# aivyn

AI that helps you Visualize Your Mind.

![Ilustração em aquarela sobre continuidade entre computador, telefone e caderno](docs/brand/illustrations/aivyn-workspace-continuity.png)

Este repositório publica o código do aivyn para estudo e inspeção da implementação. A aprovação de um novo dispositivo sempre fica com a pessoa no PC.

## Projetos

- **AIvyn**: este repositório reúne a aplicação e o código do produto. O código está sob [Apache-2.0](LICENSE); veja [LICENSING.md](LICENSING.md) para o escopo.
- **Brain**: [brain](https://github.com/marcosbuilds/brain) é um projeto público e separado, mantido por [@itsmarcos](https://github.com/itsmarcos). Ele segue em pesquisa e avaliação; esta linha pública do AIvyn não o integra em produção.

## Organização

- `backend/`: API e gateway; raiz de deploy ACLClouds.
- `frontend/`: site e PWA estáticos; raiz de deploy Netlify.
- `app/`: clientes de plataforma, agente local e scripts.
- `shared/`: contratos pequenos compartilhados entre clientes e backend.
- `docs/`: arquitetura atual, fluxos de uso e identidade visual.
- `local/`: estado de máquina ignorado pelo Git e mantido fora dos commits e artefatos de deploy.

## Verificação local

Backend (com o ambiente virtual do projeto ativo):

```powershell
Set-Location backend
python -m pytest -q
```

Cliente Windows:

```powershell
dotnet build app\windows\Aivyn.Windows.csproj
```

Os comandos abaixo verificam apenas esta cópia do código. Eles não confirmam o estado de um serviço publicado.

## Licença e termos

O código usa Apache-2.0. Os termos de uso do produto são separados dessa licença. Registros de licença locais, identificadores por máquina, credenciais, bancos e arquivos de treino não fazem parte do conteúdo publicado.
