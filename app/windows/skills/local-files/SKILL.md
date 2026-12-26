# Arquivos locais

## Estado

O host Windows permite escolher arquivos nativamente, ler localmente uma lista fechada de formatos de texto e extrair ZIP para uma pasta nova no projeto ativo ou workspace da conversa. A integração atual vem da interface de anexos; o modelo remoto não tem uma ferramenta geral para pesquisar o disco.

## Regras

- Use IDs de arquivo temporários do host; não peça nem envie caminhos locais à página.
- Não abra pastas fora do projeto ou workspace sem uma escolha explícita no seletor do Windows.
- Leia apenas extensão reconhecida e limite de prévia imposto pelo host. Não leia senhas, chaves, tokens ou caminhos sensíveis sem confirmação nativa.
- A autorização para ler no PC não autoriza compartilhar o conteúdo com o serviço de IA.
- Mostre o trecho exato e o destino remoto antes do envio. Compartilhe o mínimo necessário; não inclua nomes ou caminhos de arquivos por conveniência.
- Extraia ZIP apenas em diretório novo, sem sobrescrever. Respeite limites de quantidade, tamanho, profundidade e rejeição de links/caminhos fora da pasta.
- Não exclua, mova, renomeie ou substitua arquivos sem uma operação específica e aprovação adequada.
- Em falha, reporte o estado. Não repita uma operação de escrita se o resultado for desconhecido.

## Capacidades ainda ausentes

Busca geral de pastas, leitura em lote ampla, edição/criação arbitrária, comandos de shell e execução de código não estão expostos ao modelo. Não simule essas funções nem diga que um arquivo foi encontrado ou alterado sem resultado do host.
