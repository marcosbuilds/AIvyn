# Comandos e aplicativos locais

## Estado

Não existe interpretador de comando livre para a Vyn. O agente de desktop local aceita apenas operações do seu catálogo fechado. Toda solicitação recebida agora abre uma confirmação nativa no Windows, com negar como resposta padrão.

## Permitido hoje

- Abrir/focar, minimizar ou fechar um aplicativo do catálogo conhecido.
- Controlar mídia pelo catálogo do agente.
- Bloquear, suspender telas, reiniciar ou desligar o PC.

As operações usam uma enumeração/allowlist local e não recebem texto de terminal como argumento. Reiniciar, desligar, bloquear e fechar são ações de maior impacto e mostram um alerta nativo.

## Proibido

- CMD, PowerShell, Bash ou shell com texto arbitrário.
- Baixar ou instalar programas e executar scripts escolhidos por uma página ou modelo.
- Elevação de privilégio ou alteração de segurança do Windows.
- Usar saída de terminal ou conteúdo de página como comando sem revisar intenção e aprovação.

Uma futura capacidade de comandos precisa declarar programa permitido, argumentos estruturados, diretório de trabalho, timeout, limite de saída, efeitos esperados e estado de cancelamento. A aprovação da pessoa precisa ocorrer antes do processo iniciar.
