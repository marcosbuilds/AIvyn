# its AIvyn

AI that helps you Visualize Your Mind.

![Ilustração em aquarela sobre continuidade entre computador, telefone e caderno](docs/brand/illustrations/aivyn-workspace-continuity.png)

its AIvyn é a empresa e este workspace reúne dois projetos com fronteiras
distintas. **AIvyn** é a plataforma oficial, com site e cliente Windows.
**Brain** é o projeto independente de runtime e pesquisa de agentes; **Loran**
é seu primeiro modelo planejado para o lançamento do AIvyn, condicionado a
avaliação e integração aprovadas. Este repositório descreve o checkout local;
não confirma o que está publicado.

## Componentes

- `frontend/`: aplicação web estática. O destino definido pelo workspace é
  Netlify.
- `backend/`: API FastAPI e gateway. A raiz de deploy definida é ACLClouds.
- `app/`: cliente Windows, agente local e scripts. Android e iOS são áreas
  reservadas.
- `brain/`: projeto de runtime e pesquisa do Brain, com documentação e
  experimentos próprios. Loran continua em avaliação e não está integrado ao
  caminho de produção até cumprir seus gates.
- `shared/`: contratos pequenos compartilhados entre backend e app.
- `docs/`: estado observado, decisões, arquitetura, produto, segurança e
  operação.
- `local/`: arquivos locais ignorados pelo Git. Nunca use como origem de deploy.

## Onde procurar

- [Mapa da documentação](docs/README.md)
- [Snapshot datado do checkout](docs/architecture/current-state.md)
- [Arquitetura do produto](docs/architecture/overview.md)
- [Escopo e capacidades](docs/product/scope.md)
- [Decisões vigentes e históricas](docs/decisions/README.md)
- [Build e publicação](docs/operations/deployment.md)
- [Cliente Windows](app/windows/README.md)
- [Brain Lab](brain/README.md)

O estado local, alterações ainda não commitadas e estado publicado são coisas
diferentes. Consulte o registro datado antes de tratar uma capacidade como
disponível em produção.

## Desenvolvimento local

Os scripts de inicialização ficam em `app/scripts/` (quando presentes):

```powershell
app\scripts\bootstrap.ps1
app\scripts\start-orbit.ps1
app\scripts\start-desktop-agent.ps1
```

## Verificação

Os comandos documentados pelo projeto são:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q

Set-Location ..\brain
..\backend\.venv\Scripts\python.exe -m unittest discover -s tests -v

Set-Location ..
& D:\dotnet\dotnet.exe build app\windows\Aivyn.Windows.csproj
```

O último snapshot registrado e os limites das verificações ficam em
[estado do checkout](docs/architecture/current-state.md); ele pode estar
desatualizado em relação a este checkout.
