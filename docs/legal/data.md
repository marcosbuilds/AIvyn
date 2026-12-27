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
| conversas | quando a pessoa conversa | responder e permitir continuidade | no protótipo local, no backend até a pessoa apagar a conversa | consultar no histórico e apagar |
| tarefas | quando a pessoa usa o recurso | executar e mostrar andamento | ainda precisa de decisão e implementação por capacidade | controle a definir |
| memória pessoal | somente após confirmação explícita | continuidade escolhida pela pessoa | até a pessoa apagar cada memória | consultar, confirmar pendências e apagar |
| arquivos e evidências | quando enviados ou gerados | cumprir a tarefa e provar resultado | vinculada à tarefa e à política escolhida | apagar e exportar |
| tokens e cookies externos | quando uma conexão existe | autenticar o conector | até revogação ou expiração | cofre, rotação e revogação |
| logs técnicos | mínimo necessário | segurança e operação | prazo curto documentado por ambiente | acesso auditado |
| histórico e abas locais do navegador Windows | ao usar o navegador integrado | continuar sites visitados e restaurar abas | histórico até limpar ou sair do limite de 40 entradas; abas até serem fechadas; cookies e dados de sites seguem no perfil WebView2 | limpar histórico e fechar abas individualmente; limpeza dos dados de sites ainda não disponível |

## Regras de fluxo

1. O backend deriva o proprietário da sessão; nunca confia somente em IDs enviados pelo navegador.
2. Memória não é cofre de credenciais.
3. Logs não recebem conteúdo de conversa, tokens, cookies ou arquivos inteiros por padrão.
4. Enviar texto a um modelo ou serviço externo exige finalidade, minimização e autorização.
5. Dados locais, sincronizados, temporários e externos devem ser distinguíveis na UI.
6. Cópias derivadas, índices, caches e backups entram no plano de exclusão.

O prazo das conversas acima registra a decisão de produto de 2026-12-13 e o
comportamento implementado no ambiente local; não comprova retenção de
produção. A exclusão atual remove dados ativos do SQLite, mas não cobre cópias
em backups, replicação, dados já enviados à NVIDIA durante uma solicitação, ou
registros operacionais ainda sem prazo definido. Esses limites precisam ser
resolvidos antes da publicação. Os demais prazos continuam propostos e precisam
ser ajustados a risco, contrato, legislação e capacidade operacional real.

## Arquivos no cliente Windows

Os arquivos escolhidos e extraídos permanecem no PC. Nome, tipo, tamanho e
marcadores dos anexos ficam no `localStorage` do WebView2, sem envio atual à
API; não há limpeza específica por conversa, então a retenção local precisa de
definição. Um trecho de texto só vai ao histórico da conversa e ao provedor
configurado após revisão e confirmação. Bytes originais, caminhos locais e
conteúdo de ZIP não são enviados por esse fluxo. Consulte o [limite de dados do
workspace](../architecture/local-workspace-data-boundary.md).
