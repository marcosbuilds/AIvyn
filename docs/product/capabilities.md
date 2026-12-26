# Capacidades presentes e propostas

Este documento distingue o que aparece no checkout atual do que continua sendo
direção de produto. A lista inclui alterações ainda não commitadas e não
confirma disponibilidade em uma versão publicada.

## Presente no checkout

| Superfície | O que o código oferece | Limite atual |
|---|---|---|
| Web | Conversa, histórico, memória, dispositivos, uso de plano, ramificação de conversa e Biblioteca local | Biblioteca fica no navegador; arquivos não sincronizam pelo backend |
| Windows | Cliente WPF, WebView2, navegação manual, projetos locais, leitura de texto selecionado e extração ZIP | O modelo não chama o navegador nem recebe acesso geral a arquivos |
| Agente local | Pareamento e ações de desktop de uma lista fechada, com confirmação no PC | Sem shell arbitrário, visão remota completa ou controle geral de mouse e teclado |
| Brain Lab | Runtime Python experimental, terminal de laboratório e protótipos separados | Sem integração de produção com backend, app ou frontend |
| Android e iOS | Diretórios reservados | Nenhum cliente nativo implementado |

As funções do Windows e as alterações recentes do backend estão presentes no
checkout revisado. Consulte [estado atual](../architecture/current-state.md)
para comandos, resultados e limitações de verificação.

## Ainda proposto ou não integrado

- OIDC configurado e verificado no ambiente de produção
- Persistência de produção com PostgreSQL, backup e restauração testados
- Broker local que unifique arquivos, navegador e ações do computador
- Automação de navegador chamada pelo modelo, com aprovação e evidência por ação
- Acesso remoto visual e controle completo por celular
- Inbox, caixa postal e conectores para e-mail, calendário ou outros serviços
- Clientes nativos móveis e distribuição assinada do Windows
- Integração do Brain, condicionada a contrato, isolamento e avaliação próprios

Uma conta ou integração conectada não concede permissão universal. Leitura,
alteração, publicação e exclusão precisam de escopos e confirmações próprios.
O produto não contorna CAPTCHA, MFA, limites ou controles de serviços externos.

## Gate para a experiência principal

Antes de apresentar uma capacidade como pronta, registre a fonte de dados, o
contrato de permissão, estados de carregamento e falha, acessibilidade,
comportamento compacto e evidência de sucesso. Inclua revogação ou rollback
quando a ação produzir efeitos persistentes.
