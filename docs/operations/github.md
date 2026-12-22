# GitHub e histórico

## Branches

- `main`: linha estável.
- `work/backend`: API e gateway.
- `work/web`: site e PWA.
- `work/windows`: cliente Windows.
- `work/docs`: documentação e marca.

Abra Pull Requests de cada branch de trabalho para `main`. Mantenha cada PR dentro de uma responsabilidade e descreva comportamento, arquivos principais e verificações executadas.

## Commits

Use mensagens específicas, no formato `tipo(área): alteração`, por exemplo:

- `fix(web): preserve login return state`
- `fix(windows): restore saved account state`
- `docs: align deployment guide with current roots`

Não use nomes de checkpoint, mensagens genéricas ou um commit que misture código, pesquisa e dados locais.

## Segurança do histórico

Antes de publicar, confira a lista exata de arquivos staged e o diff do commit. Segredos, estado de máquina, bases de dados, logs, pesos de modelo e identificadores de licença locais ficam fora do Git.
