# Snapshot do checkout

**Última inspeção registrada:** 24/12/2026. Este snapshot ainda não foi
revalidado após o checkpoint global de 27/12/2026 e não deve ser usado como
inventário atual sem conferir o código.
**Escopo original:** checkout local daquela inspeção, incluindo alterações
ainda não commitadas na ocasião.
**Não confirma:** estado atual, publicação, operação em produção ou auditoria
independente.

## Adendo: conferências focais de 27/12/2026

Esta leitura verificou dois pontos específicos; não atualiza o restante do
snapshot.

- **Entrada Windows:** [`MainWindow.xaml`](../../app/windows/MainWindow.xaml)
  mostra “Continuar com AIvyn” e não contém formulário local de e-mail e senha.
  [`MainWindow.xaml.cs`](../../app/windows/MainWindow.xaml.cs) abre o site no
  navegador, troca o código de retorno, valida a sessão na API e então a
  protege para uso local. A divergência de interface registrada abaixo não
  aparece no código atual inspecionado. Isso não comprova build, jornada ponta
  a ponta ou configuração de produção.
- **Versão do runtime Brain:** [`runtime/rust/README.md`](https://github.com/marcosbuilds/brain/blob/main/runtime/rust/README.md)
  e [`runtime/rust/model.json`](https://github.com/marcosbuilds/brain/blob/main/runtime/rust/model.json) identificam
  `0.1.8` como versão do runtime Rust; o manifesto diz explicitamente que esse
  runtime não é Loran. A referência a “Loran 0.1.2” no snapshot de 24/12 é
  histórica e não deve ser lida como versão atual do modelo. Os arquivos do
  Brain consultados tinham alterações locais pendentes, então esta nota
  descreve o checkout observado, não uma versão integrada.

Este registro separa implementação local, integração entre componentes e estado
publicado. A versão disponível nos provedores não foi verificada nesta revisão.

## Componentes presentes

- `frontend/`: aplicação web estática com áreas pública, autenticada e de ajuda.
  A Biblioteca grava arquivos no IndexedDB do navegador; não sincroniza esse
  conteúdo com o backend.
- `backend/`: API FastAPI, gateway WebSocket, autenticação, dispositivos,
  conversas, memória e integrações de modelo. A persistência local usa SQLite.
- `app/windows/`: cliente WPF com WebView2, sessão local protegida por DPAPI,
  navegador manual com perfil separado e suporte local a projetos e workspaces.
- `app/agent/`: agente Python pareado com o gateway. As ações locais usam uma
  lista fechada e pedem confirmação no PC.
- `app/android/` e `app/ios/`: diretórios reservados, sem clientes nativos
  implementados.
- `brain/vynbrain/`: runtime Python experimental canônico do laboratório. Não é
  importado pelo backend nem pelos clientes.
- `brain/runtime/`: protótipo Rust de pesquisa, incluindo Loran 0.1.2 e um
  protocolo experimental de sessão. Continua separado de `vynbrain/` e da
  produção.
- `shared/`: contratos compartilhados de baixo acoplamento.

## Implementado no checkout local

O conjunto inspecionado inclui alterações não commitadas. Elas adicionam ou
ampliam os seguintes fluxos locais:

- O WebView Windows mantém projetos escolhidos pela pessoa e cria um workspace
  por conversa. O host pode selecionar arquivos, ler formatos de texto
  permitidos e extrair ZIPs em uma nova pasta delimitada.
- O envio de texto extraído exige revisão e ação explícita. O backend recebe o
  trecho aprovado como mensagem, mas não os bytes do arquivo. A API aceita
  metadados limitados de anexo; o cliente de chat inspecionado não os inclui na
  requisição atual. Nomes, tipos, tamanhos e marcadores dos anexos são guardados
  no `localStorage` do WebView2; não foi encontrada rotina específica de
  limpeza nem um controle correspondente na interface.
- A Biblioteca web mantém itens e arquivos no armazenamento local do navegador.
- O backend expõe uso por conta em janelas de cinco horas e sete dias, reserva
  orçamento por turno e permite ramificar uma conversa existente.
- O agente local solicita confirmação no PC antes de executar uma ação de sua
  allowlist. Isso não transforma o navegador do Windows em ferramenta chamada
  pelo modelo.

Esses pontos descrevem o checkout desta revisão. Ainda precisam de integração,
revisão e publicação próprias antes de serem tratados como funções disponíveis
em produção.

## Fronteiras e limites observados

- O fluxo itsaivyn tem contrato OAuth/OIDC local e retorno desktop com código
  de uso único. Client de produção, configuração de domínio, publicação e
  jornada real no provedor não foram confirmados.
- Há uma divergência de identidade no cliente Windows: a janela WPF ainda
  apresenta login por e-mail e o caminho continua compilado em `Release`, com
  Turnstile obrigatório. A decisão 0014 define itsaivyn como entrada de
  identidade do produto. Resolver essa divergência antes de declarar a entrada
  Windows alinhada ou publicada; não houve mudança da decisão nesta revisão.
- O backend persiste conversas e dados locais em SQLite. Migração para
  PostgreSQL, volume persistente e ensaio de backup/restauração continuam como
  gates antes de uso com contas reais.
- A Biblioteca do frontend e os workspaces do Windows são locais. Não existe
  sincronização geral de arquivos entre dispositivos.
- O cliente Windows navega manualmente em WebView2. O modelo não consome o
  contrato do navegador nem tem acesso geral ao disco, terminal ou aplicativos
  locais.
- O agente de desktop aceita ações allowlisted e exige confirmação local. Não
  oferece shell arbitrário.
- O Brain Lab e Loran não estão integrados ao backend de produção. A métrica
  do benchmark Loran descreve recuperação em inglês, não qualidade de resposta
  nem desempenho em português.
- Caixa postal, inbox, conectores de e-mail, controle remoto visual completo e
  clientes nativos Android/iOS seguem fora do produto implementado.

## Verificações desta revisão

| Verificação local | Resultado |
|---|---|
| Backend: `python -m pytest -q` em `backend/` | 54 testes passaram; 3 avisos de depreciação |
| Brain Python: `unittest discover -s tests -v` | 262 testes passaram |
| Baseline Brain v0.4: suíte isolada | 38 testes passaram |
| Build Windows: `dotnet build app/windows/Aivyn.Windows.csproj` | Compilação concluída, 0 avisos e 0 erros |
| Sintaxe JavaScript | 4 arquivos verificados com `node --check` |

Os contadores acima correspondem aos comandos executados em 24/12/2026. O
registro E32 ainda cita 310 testes em uma rodada de 22/12; esse total não foi
reproduzido pelo comando atual e seu escopo não foi reconciliado.

Não foram feitos testes ponta a ponta com provedor publicado. O plano Windows
registra uma inspeção visual maximizada e ainda lista verificações compactas e
controles pendentes. O build e as suítes locais não comprovam isolamento
completo, prontidão de deploy ou comportamento em produção.

## Propostas e próximos gates

Trate estes itens como trabalho futuro até que exista contrato, implementação e
evidência para o fluxo correspondente:

1. Configurar e verificar o OIDC de produção, domínios e políticas operacionais.
2. Migrar persistência, retenção e backup antes de publicar dados de contas reais.
3. Unificar permissões locais num broker nativo para arquivos, navegador e
   ações desktop. Os modos de acesso a arquivos ainda não são um broker geral.
4. Avaliar integração do Brain somente com contrato explícito, isolamento e
   testes de qualidade próprios.
5. Projetar inbox, conectores externos, distribuição do app e clientes móveis.

## Fontes de detalhe

- [Limite de dados do workspace local](local-workspace-data-boundary.md)
- [Plano de computer-use para Windows](windows-computer-use-and-ui-plan.md)
- [Fronteira atual de integração com Brain](brain-integration.md)
- [Mapa atual do workspace](workspace-organization.md)
- [Deploy e ambientes](../operations/deployment.md)
