# Memória pessoal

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
