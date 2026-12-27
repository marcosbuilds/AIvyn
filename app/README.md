# App AIvyn

| Pasta | Responsabilidade |
|---|---|
| `windows/` | Cliente desktop WPF |
| `agent/` | Agente local que conecta o PC e mantém a aprovação final de novos dispositivos no PC |
| `scripts/` | Bootstrap, gateway local, TLS e execução do agente/IA local |

Android e iOS não têm clientes disponíveis. Os READMEs antigos dessas áreas
foram preservados em `../docs/archive/mobile/`.

Modelos, runtimes, caches, logs e bancos ficam em `local/` na raiz do
repositório, fora dos pacotes de deploy. O ambiente Python do backend do
produto fica em `local/venvs/aivyn-backend/`.

O cliente desktop e o agente local têm responsabilidades diferentes. O Windows
é a prioridade atual entre clientes nativos. O agente local executa apenas as
capacidades permitidas e o PC decide sobre novos pareamentos.
