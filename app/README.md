# App local do AIvyn

| Diretório | Responsabilidade |
|---|---|
| `windows/` | Cliente desktop Windows/WPF |
| `android/` | Cliente Android (estrutura reservada) |
| `ios/` | Cliente iOS (estrutura reservada) |
| `agent/` | Agente local que conecta o PC e pede aprovação para novos dispositivos |
| `scripts/` | Bootstrap, gateway local, TLS e execução do agente/IA local |

Modelos, runtimes, caches, logs e bancos locais ficam em `../local/` e não
entram em pacotes de deploy. O backend mantém o ambiente Python canônico em
`backend/.venv`.

O cliente desktop não substitui o agente. O primeiro somente apresenta o acesso
e a sessão do app; o segundo continua responsável por capacidades locais e pela
decisão final do PC em novos pareamentos.
