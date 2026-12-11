# Inventário de dados e retenção

**Status:** proposta técnica para sustentar privacidade, segurança e implementação.

| Dado | Obrigatório no núcleo | Finalidade | Retenção proposta | Controle |
|---|---:|---|---|---|
| identificador da conta | sim | login e ownership | enquanto a conta existir, sujeito a obrigação legal | acesso, correção e exclusão |
| senha | sim, em forma de hash | autenticação | enquanto necessária à conta | troca e revogação |
| nome escolhido | não | personalização | enquanto a conta existir | correção e exclusão |
| data de nascimento completa | não | somente finalidade legal documentada | mínima e separada | acesso, correção e exclusão |
| gênero | não | não há finalidade do núcleo | não coletar | não aplicável |
| sessão e dispositivo | sim para segurança | autenticação, pareamento e revogação | curta, com eventos de segurança separados | encerrar e revogar |
| mensagens e tarefas | quando a pessoa usa o recurso | executar e mostrar histórico | configurável por produto; temporário quando possível | apagar e exportar |
| memória | somente quando autorizada | continuidade | até exclusão, expiração ou revogação | consultar, pausar, corrigir e apagar |
| arquivos e evidências | quando enviados ou gerados | cumprir a tarefa e provar resultado | vinculada à tarefa e à política escolhida | apagar e exportar |
| tokens e cookies externos | quando uma conexão existe | autenticar o conector | até revogação ou expiração | cofre, rotação e revogação |
| logs técnicos | mínimo necessário | segurança e operação | prazo curto documentado por ambiente | acesso auditado |

## Regras de fluxo

1. O backend deriva o proprietário da sessão; nunca confia somente em IDs enviados pelo navegador.
2. Memória não é cofre de credenciais.
3. Logs não recebem conteúdo de conversa, tokens, cookies ou arquivos inteiros por padrão.
4. Enviar texto a um modelo ou serviço externo exige finalidade, minimização e autorização.
5. Dados locais, sincronizados, temporários e externos devem ser distinguíveis na UI.
6. Cópias derivadas, índices, caches e backups entram no plano de exclusão.

Os prazos são propostas e precisam ser ajustados a risco, contrato, legislação e capacidade operacional real antes da publicação.
