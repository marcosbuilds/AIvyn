# Estado local

Esta pasta reúne tudo que pertence à máquina de desenvolvimento e não ao
produto versionado: caches, modelos, runtimes, logs, bancos, prévias e
arquivos históricos preservados durante a organização do workspace.

Nada daqui deve ser enviado para Netlify, ACLClouds, Git ou pacotes de cliente.
O código utiliza `AIVYN_LOCAL_DIR` para apontar para outro local quando
necessário.

## Categorias

| Pasta | Conteúdo |
|---|---|
| `archives/` | versões antigas e materiais preservados para consulta |
| `audio_work/`, `generated_audio/` | áudio de trabalho e áudio gerado |
| `brain-coordination/`, `experiments/` | protocolos executados, cópias de trabalho e resultados de pesquisa |
| `build-check/`, `build-validation/`, `build-windows-review/`, `windows-ui-validation/` | saídas de compilação e validação visual |
| `cache/` | caches reconstruíveis de ferramentas e modelos de embedding |
| `data/` | datasets e benchmarks baixados ou preparados localmente |
| `exports/` | exportações locais para inspeção |
| `logs/` | registros de comandos e verificações |
| `models/` | pesos de modelos baixados ou treinados |
| `previews/` | capturas e prévias de interface |
| `runtime/`, `toolchains/` | binários, ambientes e dependências instaladas localmente |
| `staging/`, `tmp/` | arquivos temporários; revisar antes de qualquer remoção |

## Dados e resultados

Não classifique um dado como sintético ou real apenas pelo nome da pasta.
Cada estudo deve registrar a origem, transformação, licença ou autorização,
escopo de uso e se contém dados pessoais. Mantenha datasets brutos separados
dos derivados e resultados; não copie dados pessoais para relatórios ou Git.
Preserve rastros usados para reproduzir um resultado até confirmar que existe
uma cópia válida ou que podem ser reconstruídos.

`app/windows/local/` também é estado de validação da máquina e está excluído do
Git; resultados duráveis de pesquisa devem ficar sob `local/experiments/` ou
`local/brain-coordination/`, com um README do estudo apontando seus arquivos.
