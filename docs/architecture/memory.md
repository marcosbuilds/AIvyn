# Memória pessoal

**Estado:** o primeiro bloco registra implementação local observada em
13/12/2026. As categorias e controles seguintes são conceitos de produto, não
garantia de capacidade; confira o [estado atual](current-state.md).

## Comportamento implementado em 2026-12-13

- O histórico da conversa é armazenado pelo backend, com proprietário derivado
  da sessão. O navegador apresenta uma cópia de leitura e não envia turnos
  anteriores como fonte de contexto.
- Conversas permanecem no banco ativo do servidor até a pessoa apagá-las na
  área **Histórico**. A exclusão apaga a conversa e suas mensagens desse banco.
- Memória pessoal é separada do histórico. O chat não grava mensagens
  automaticamente na memória, mesmo quando o perfil legado contém
  `memory_preference="automatic"`.
- Uma mensagem pode ser salva pela ação **Salvar na memória**. O backend busca
  a mensagem original pelo identificador e grava a memória com data de
  confirmação; não confia no conteúdo reenviado pelo navegador.
- Registros de memória criados pelo comportamento antigo continuam pendentes,
  não entram na recuperação do modelo e podem ser confirmados ou apagados na
  área **Memória**. Registros sem proprietário de conta verificável não são
  mostrados nem recuperados em contas pessoais.
- `memory_preference="never"` bloqueia novas confirmações e impede a memória
  pessoal de entrar no contexto do modelo. `ask` e `automatic` exigem ação
  explícita por registro.
- Memórias confirmadas podem entrar somente no contexto do modelo local
  configurado. A integração NVIDIA continua recebendo apenas a instrução do
  sistema e a mensagem atual, sem histórico ou memória pessoal.
- Apagar uma conversa não apaga uma memória pessoal confirmada a partir dela;
  essa memória é independente e deve ser apagada na área **Memória**.
- O endpoint e a interface paginam as memórias em grupos de 50 para permitir
  revisar e apagar itens antigos; isso não limita a retenção no banco ativo.

Este fluxo usa SQLite no ambiente local. Ainda não há política implementada de
backups, restauração ou exclusão de cópias de produção. Não publicar esse estado
como garantia operacional até existir banco persistente e rotina de backup e
restore aprovada.

## Objetivo

Permitir que Vyn mantenha continuidade entre dispositivos sem transformar todo dado recebido em memória permanente.

## Tipos conceituais

- **Ativa:** contexto da conversa ou tarefa atual.
- **Pessoal:** preferências e informações estáveis escolhidas ou confirmadas pelo usuário.
- **Episódica:** acontecimentos e interações que podem ser úteis no futuro.
- **Conhecimento:** informações provenientes de documentos e fontes conectadas.
- **Projeto:** objetivos, decisões, documentos, progresso e pendências.
- **Execução:** estado, plano, evidências e resultado de tarefas.

Esses tipos são categorias de produto; não exigem tabelas físicas idênticas a esses nomes.

## Metadados mínimos

Cada registro persistente deve carregar, quando aplicável: usuário proprietário, origem, data de criação, data da fonte, atualização, confiança, contexto, finalidade, escopo de compartilhamento e política de retenção.

## Escopos

- Compartilhado na conta: disponível nos dispositivos autorizados.
- Local: permanece no dispositivo, salvo exportação/concessão explícita.
- Temporário: expira ou é descartado ao terminar a tarefa.
- Externo: proveniente de serviços conectados, respeitando permissões e política da fonte.

## Controles do usuário

Consultar, corrigir, excluir, exportar, pausar captura, limpar contexto temporário e revogar fontes conectadas.

## Limites de segurança

- Não armazenar senhas, tokens, cookies, códigos MFA ou chaves privadas na memória conversacional.
- Segredos de conexão devem usar cofre próprio.
- Redação de segredo é defesa adicional, não substituto de segregação e controle de acesso.
- Não enviar memória a um fornecedor de modelo sem base de autorização, minimização e transparência.
- Criptografia em repouso não equivale a criptografia ponta a ponta contra o servidor ou provedor de inferência.

## Recuperação

A busca deve considerar relevância, temporalidade, origem, confiança e escopo. Não tratar vetores determinísticos de tokens como embeddings semânticos de alta qualidade. Avaliar precisão e alucinação de memória com datasets de teste e feedback do usuário.
