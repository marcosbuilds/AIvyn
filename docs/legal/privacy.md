# Política de privacidade — rascunho

**Status:** texto de trabalho para revisão jurídica.<br>
**Produto:** aivyn.<br>
**Última revisão:** 2026-12-24.

## Em uma frase

aivyn trata os dados necessários para criar e proteger uma conta, responder às solicitações da pessoa, manter a continuidade que ela autorizou e executar tarefas dentro das permissões concedidas.

## Quem trata os dados

Antes da publicação, este documento deve identificar a entidade controladora, o canal de privacidade, o encarregado quando aplicável e os países ou regiões envolvidos. Não inserir nome, endereço ou e-mail inventados.

## Dados que podem existir

| Categoria | Exemplos | Por que existe |
|---|---|---|
| Conta | identificador @itsaivyn.com, nome escolhido, credencial protegida | autenticar, manter a conta e personalizar a interface |
| Segurança | sessão, dispositivo, IP e eventos de abuso minimizados | proteger acesso, detectar fraude e revogar sessões |
| Conteúdo | mensagens, arquivos, tarefas e resultados enviados pela pessoa | realizar a solicitação e apresentar o resultado |
| Memória | fatos ou preferências que a pessoa confirmou ou autorizou guardar | manter continuidade entre tarefas e dispositivos |
| Conexões | serviço, escopos, estado de autorização e identificador externo | executar uma capacidade solicitada |
| Operação | logs técnicos, IDs de correlação e métricas sem conteúdo desnecessário | manter disponibilidade, corrigir falhas e investigar incidentes |

Gênero não é necessário para a função principal e não deve ser exigido. Data de nascimento completa também não deve ser coletada por padrão; só pode entrar em um fluxo separado se existir uma finalidade legal ou de segurança documentada, com o mínimo de precisão e retenção possível.

## Como usamos os dados

- para criar, manter e proteger a conta;
- para responder a uma solicitação iniciada pela pessoa;
- para recuperar somente a memória e os arquivos autorizados;
- para executar uma ação depois de verificar permissões e, quando necessário, obter aprovação;
- para diagnosticar falhas, abuso e incidentes com logs minimizados;
- para cumprir obrigações legais válidas.

Não usar conteúdo privado para treinar modelos gerais por padrão. Qualquer mudança precisa de base jurídica, explicação clara e controle separado. Não vender dados pessoais.

## Onde os dados podem passar

Dados podem permanecer no dispositivo, ser sincronizados com o backend ou ser enviados a um provedor de inferência, conector ou executor somente quando a tarefa exigir e a autorização existir. Cada fluxo deve indicar essa passagem antes da ação relevante. Um serviço conectado pode ter sua própria política e seus próprios termos.

Conectar um serviço não autoriza leitura, envio, publicação, exclusão ou alteração de tudo. Escopos são separados e revogáveis.

## Conversas, memória e exclusão

No protótipo local, as conversas são armazenadas no backend até a pessoa apagar
cada conversa. A memória pessoal é separada do histórico e só recebe um registro
após confirmação explícita; entradas legadas sem confirmação não são usadas nas
respostas. Apagar conversa não apaga uma memória pessoal confirmada separada.

No cliente Windows, o navegador manual mantém localmente até 40 endereços
recentes e até oito abas abertas no perfil do usuário. A ação `Limpar histórico`
apaga somente a lista recente; abas salvas, cookies e outros dados dos sites
permanecem no perfil WebView2 até serem removidos. Os endereços ficam em texto
legível no perfil local; esse estado de navegação não é enviado ao backend.

Arquivos escolhidos ou extraídos pelo cliente Windows permanecem no
computador. O app pode ler localmente formatos de texto permitidos, mas só o
trecho revisado e confirmado entra na mensagem, que fica no histórico ativo da
conversa e pode ser enviada ao provedor de IA configurado. A interface guarda
nome, tipo, tamanho e marcadores dos anexos no `localStorage` do WebView2; não
os envia à API e ainda não oferece limpeza específica por conversa. O prazo
desses metadados locais não foi definido. Veja o [limite de dados do
workspace](../architecture/local-workspace-data-boundary.md).

A consulta e a exclusão de conversas/memórias estão disponíveis no app local.
Exportação, pausa da captura, expurgo de cópias de backup e prazo de logs ainda
não estão implementados nem definidos para produção. Desconectar uma fonte deve
impedir novas leituras e identificar dados já importados, quando esse recurso
existir.

Excluir a conta deve iniciar a remoção de dados ativos, derivados, índices, evidências e cópias de backup conforme a retenção necessária. A interface deve informar o que ainda precisa ser mantido por obrigação legal ou segurança.

## Segurança

O projeto exige controles proporcionais ao risco, como TLS, criptografia em
repouso, separação de credenciais, sessões revogáveis, menor privilégio,
isolamento por conta, aprovação contextual e auditoria sem segredos. A
persistência SQLite atual não cifra o banco em repouso e não está aprovada para
produção. Nenhuma arquitetura deve ser descrita como criptografia ponta a ponta
contra o próprio servidor sem que isso seja tecnicamente verdadeiro.

Se houver um incidente com risco ou dano relevante, avaliar comunicação às pessoas afetadas e à autoridade competente conforme a legislação e os prazos aplicáveis.

## Direitos e contato

A pessoa pode solicitar confirmação, acesso, correção, informação sobre compartilhamento, portabilidade, eliminação, oposição ou revisão do tratamento quando esses direitos forem aplicáveis. O canal definitivo e o prazo de atendimento devem ser preenchidos antes da publicação.

## Alterações

Mudanças materiais devem explicar o que mudou, a partir de quando e quais escolhas a pessoa possui. A data da última atualização deve ficar visível.
