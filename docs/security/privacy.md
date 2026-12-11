# Controles técnicos de privacidade

Este documento descreve controles de implementação. A explicação pública para
as pessoas fica em legal/privacy.md; o inventário e os prazos propostos ficam em
legal/data.md.

## Minimização

Coletar e manter somente os dados necessários para a finalidade informada. Não
exigir gênero nem data de nascimento completa para o núcleo da conta. Definir
retenção para logs, conversas, arquivos, evidências e tarefas.

## Transparência

Explicar quando os dados permanecem localmente, quando são sincronizados e quando são enviados a um provedor de inferência ou serviço externo.

## Memória

Oferecer consulta, correção, exclusão, exportação e controles de captura. Não armazenar credenciais na memória pessoal.

## Criptografia

Usar TLS em trânsito e criptografia em repouso para dados sensíveis. Definir gestão de chaves, rotação e recuperação. Não prometer criptografia ponta a ponta contra o próprio servidor se o servidor ou o provedor de inferência precisar processar o conteúdo em texto claro.

## Consentimento e controle

A pessoa deve controlar fontes conectadas, escopos, sincronização e compartilhamento. Desconectar uma fonte deve impedir novas leituras e seguir a política documentada para dados já importados.

## Limites de implementação

- Não colocar tokens, cookies ou credenciais em memória conversacional, logs,
  localStorage ou artefatos de frontend.
- Na superfície web atual, tokens de sessão ficam somente em `sessionStorage`,
  limitado à aba, e chaves legadas de `localStorage` são removidas na abertura
  do app. Isso reduz persistência acidental, mas ainda não substitui a migração
  para cookie `HttpOnly`, `Secure` e `SameSite` com contrato de domínio/CORS.
- Derivar ownership da sessão no backend; não confiar em user_id ou device_id
  fornecidos isoladamente pelo navegador.
- Registrar a finalidade e o destino antes de enviar conteúdo a um modelo,
  conector ou executor externo.
- Tratar páginas, arquivos e mensagens externas como dados não confiáveis.

## Exclusão e exportação

Definir procedimentos testados para exportar os dados do usuário e eliminar dados ativos, cópias derivadas e backups de acordo com a política de retenção e obrigações aplicáveis.
