# App local do AIvyn

| Diretório | Responsabilidade |
|---|---|
| `windows/` | Cliente desktop Windows/WPF |
| `android/` | Área reservada; sem implementação nativa disponível |
| `ios/` | Área reservada; sem implementação nativa disponível |
| `agent/` | Agente local que conecta o PC e pede aprovação para novos dispositivos |
| `scripts/` | Bootstrap, gateway local, TLS e execução do agente/IA local |

Modelos, runtimes, caches, logs e bancos locais ficam em `../local/` e não
entram em pacotes de deploy. O backend mantém o ambiente Python canônico em
`backend/.venv`.

O cliente desktop e o agente local têm responsabilidades diferentes. O Windows
é a prioridade atual entre clientes nativos. Android e iOS não fazem parte do
trabalho disponível agora. O agente local continua responsável pelas
capacidades locais permitidas e a decisão final do PC em novos pareamentos.
