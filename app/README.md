# App local do AIvyn

| Diretório | Responsabilidade |
|---|---|
| `windows/` | Cliente desktop WPF e sua primeira tela de login |
| `desktop_agent/` | Agente local que conecta o PC e pede aprovação para novos dispositivos |
| `scripts/` | Bootstrap, gateway local, TLS e execução do agente/IA local |
| `models/` | Modelos locais; não entram em pacotes de deploy |
| `runtime/` | Binários e perfis locais; não entram em pacotes de deploy |

O cliente desktop não substitui o agente. O primeiro somente apresenta o acesso
e a sessão do app; o segundo continua responsável por capacidades locais e pela
decisão final do PC em novos pareamentos.
