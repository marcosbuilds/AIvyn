# Estado observado no projeto aivyn

**Base:** checkout local, código e documentação revisados em 2026-12-22.
**Propósito:** registrar a diferença entre o ponto de partida e a visão do produto.  
**Não é:** auditoria de segurança independente, garantia de deploy ou certificação de prontidão.

## Estrutura observada

- `frontend/`: aplicação web estática/PWA; destino Netlify conforme `agents.md`.
- `backend/`: FastAPI e gateway com WebSocket, estado SQLite e integrações de IA/memória.
- `app/`: clientes Windows/Android/iOS, agente local e scripts de operação.
- brain/: runtime Python experimental ativo em vynbrain/, laboratório e baseline preservado; runtime Rust separado continua inativo. Nenhum deles está integrado à produção.
- `local/`: estado de máquina ignorado pelo Git, separado do código.
- `shared/`: contratos compartilhados.
- `docs/decisions/`: ADRs do estágio Orbit.

`agents.md` define o backend como raiz de deploy ACLClouds e o frontend como
raiz estática Netlify. Guias Cloudflare preservados em `docs/operations/`
registram topologia e tentativas anteriores. Este estado local não comprova
qual versão está publicada nos provedores.

## Capacidades observadas

- Pareamento de dispositivo por identidade criptográfica e aprovação.
- Agente Windows conectado ao gateway.
- Superfície limitada de controle desktop por allowlist.
- Integrações iniciais de IA e memória pessoal com confirmação explícita.
- Persistência local de conversas com listagem, leitura e exclusão por conta.

## Estado atual da migração aivyn

- O backend ainda tem User, sessão, perfil e endpoints legados de login e
  cadastro diretos para o sandbox local. O fluxo OIDC de início, callback e
  troca de sessão existe atrás de configuração server-side e usa o contrato
  local do projeto independente itsaivyn. O serviço local oferece seletor de
  contas, cadastro, login e recuperação; client, domínios, e-mail verificado e
  publicação de produção ainda não foram confirmados. A decisão 0014 mantém
  itsaivyn como dono da identidade e AIvyn como cliente.
- O frontend tem superfícies pública, app autenticado e ajuda. `/account/` e
  `/account/recovery/` são páginas de encaminhamento, não formulários de
  identidade. O PC não é requisito para entrar no app.
- O cadastro direto existente usa identificador, senha, nome opcional,
  localidade e preferência de memória. Ele é legado; a UI de produção encaminha
  para itsaivyn. A conta de demonstração local vive em banco separado.
- O app guarda somente o identificador da conta salva no seletor local. As
  áreas de conversa, histórico, memória, dispositivos e configurações continuam
  sob autenticação de backend. Atividade e
  conexões externas aparecem como indisponíveis, pois não têm APIs de dados.
  A sessão local do cliente Windows é protegida por DPAPI; preferências de
  aparência/modelo ficam no perfil da aplicação e não são enviadas à API.
- Mensagens anteriores vêm do backend, que deriva o owner da sessão. O browser
  envia somente a nova mensagem, um identificador idempotente e o identificador
  da conversa. O contexto local usa as últimas 20 mensagens; o histórico da UI
  carrega páginas de 100 e mantém as demais no servidor.
- Conversas ficam em SQLite ativo até a pessoa apagá-las. Memória pessoal não é
  escrita automaticamente: registros novos exigem confirmação e registros
  antigos sem consentimento ficam fora da recuperação até revisão.
- `memory_preference="never"` bloqueia salvar e recuperar memória pessoal.
  `automatic` é compatibilidade de perfil e não autoriza gravação automática.
- O modelo NVIDIA recebe a mensagem atual sem histórico nem memória pessoal; o
  modelo local pode receber histórico e memórias confirmadas. Essa fronteira
  descreve o roteador local; retenção do provedor externo não foi auditada.
- Turnos na mesma conversa são serializados por lock em memória do processo
  para ler o contexto após o turno anterior. Isso não coordena múltiplos workers;
  SQLite e execução local continuam protótipo.
- Ações do PC sem confirmação em tempo são salvas como `unknown`; a tela não as
  apresenta como concluídas nem as reenvia ao consultar o status.
- O kit AIvyn v1 separa wordmark, símbolo circular e mascote: a wordmark `AIvyn`
  usa SVGs oficiais, o símbolo circular anterior permanece intacto, e Vyn é o
  personagem em V sem boca. Os arquivos web ficam em `frontend/assets/brand/`.
- As superfícies ativas usam o WebP transparente do Vyn e o símbolo circular
  para favicon e identidade da IA. O HTML e o service worker não referenciam
  modelos 3D. Arquivos 3D antigos foram preservados em
  `local/archives/mascot/web/` e não fazem parte do preview.

## Lacunas para a próxima etapa

- A caixa postal `@itsaivyn.com` ainda não está provisionada; o endereço de login não deve ser apresentado como caixa postal funcional.
- Verificação de propriedade do domínio, recuperação de conta, MFA/passkeys e
  rotação operacional de segredos ainda precisam de endurecimento antes de beta
  público. O login já possui uma limitação básica de tentativas por origem
  observada diretamente pelo serviço.
- A memória atual continua sendo recuperação local leve por FTS/vetores
  determinísticos; isso não comprova memória semântica avançada.
- A persistência de conversa/memória usa SQLite local de desenvolvimento. Não
  publicar até migrar para PostgreSQL, confirmar volume persistente e aprovar e
  testar backup, restauração e exclusão de cópias.
- Excluir conversa remove as mensagens ativas, mas não uma memória pessoal
  confirmada separadamente. Excluir memória remove o registro e seu índice FTS.
  Backups de produção e conteúdo já transmitido a modelo externo estão fora do
  escopo da exclusão local e ainda precisam de política.
- O controle de PC pelo app depende de conexão do agente, aprovação no PC e
  device selecionado; não é controle remoto visual completo.
- `status`, `download`, `mail` e integrações de modelos externos continuam
  planejados, não implementados como serviços de produção.
- O cliente Windows tem navegação manual em um perfil WebView2 separado. A automação do Brain opera só no laboratório isolado, não consome o contrato do Windows e não está integrada ao produto de produção.
- O workspace de navegador Windows salva localmente histórico recente e abas
  restauráveis em `%LOCALAPPDATA%\Aivyn\Browser\workspace-state.json`. A lista
  recente pode ser limpa; até oito abas e dados de sites permanecem no perfil
  local. Esse estado não é sincronizado com o backend.
- Visualização remota completa, mouse e teclado pelo celular não estão comprovados pela superfície atual de ações.
- Caixa postal `@itsaivyn.com`, sincronização multi-dispositivo de memória e controle completo de contas externas não estão implementados no snapshot analisado.
- Os efeitos de movimento atuais são uma camada provisória de apresentação: a
  Web Audio só toca depois de interação do navegador, e o respeito a
  `prefers-reduced-motion` permanece obrigatório.

## Nota sobre memória atual

O armazenamento usa SQLite, FTS5 quando disponível e vetores determinísticos compactos baseados em tokens. O próprio código descreve essa abordagem como recuperação leve local, não como embedding semântico produzido por provedor. Não apresentar essa implementação como memória semântica avançada.

## Nota sobre verificação

Em 22/12/2026, passaram 49 testes do backend (com três avisos de depreciação de dependências/framework), 310 testes do Brain, a compilação Release do cliente Windows e as verificações de sintaxe JavaScript do frontend. Nenhuma versão foi publicada. Esta rodada não fez inspeção visual da aplicação; a prontidão de deploy, o isolamento negativo multiusuário e a persistência de produção continuam sem comprovação.

## Próximas ações técnicas recomendadas

1. Endurecer recuperação, verificação de domínio, rate limits e sessão antes do beta.
2. Criar testes negativos de isolamento e de seleção de device no fluxo de chat.
3. Fazer threat model para sessão, memória, agente, navegador e conectores.
4. Implementar a primeira tarefa útil da conversa sem depender de IA local instalada.
5. Manter o controle desktop atual como capability opcional, evoluindo sem abrir shell arbitrário.
