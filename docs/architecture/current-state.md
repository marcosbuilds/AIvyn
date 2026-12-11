# Estado observado no projeto Orbit/aivyn

**Base:** pacote `Orbit-for-analysis-2026-12-08.zip`, cópia de revisão e alterações locais verificadas até 2026-12-11.
**Propósito:** registrar a diferença entre o ponto de partida e a visão do produto.  
**Não é:** auditoria de segurança independente, garantia de deploy ou certificação de prontidão.

## Estrutura observada

- `frontend/`: aplicação web estática/PWA, com configuração de publicação Netlify no pacote analisado.
- `backend/`: FastAPI e gateway com WebSocket, estado SQLite e integrações de IA/memória.
- `app/`: agente Windows e scripts locais.
- `shared/`: contratos compartilhados.
- `docs/decisions/`: ADRs do estágio Orbit.

O README do pacote informa frontend estático no Netlify e backend/gateway no ACLClouds. Confirmar o estado operacional diretamente nos provedores antes de qualquer decisão de deploy.

## Capacidades observadas

- Pareamento de dispositivo por identidade criptográfica e aprovação.
- Agente Windows conectado ao gateway.
- Superfície limitada de controle desktop por allowlist.
- Integrações iniciais de IA e memória.
- Testes unitários e de fluxo para partes do backend.

## Estado atual da migração aivyn

- A identidade multiusuário inicial já tem User, sessão de conta, perfil,
  validação exclusiva de `@itsaivyn.com`, ownership de dispositivos e memória
  por `user_id` no caminho autenticado.
- O frontend está organizado em superfícies independentes: público, conta, app
  autenticado e ajuda. O PC não é requisito para cadastro ou entrada no app.
- O cadastro web e o endpoint de signup usam somente identificador, senha, nome
  opcional, localidade e preferência de memória; gênero e data de nascimento
  completa não fazem parte do núcleo.
- O app já apresenta seletor de contas salvas no navegador, login aivyn e áreas
  iniciais de conversa, atividade, contas, memória, dispositivos e configurações.
- A direção visual vigente usa os assets recebidos: símbolo circular para a IA,
  logo horizontal para a marca e mascote isolado como presença editorial, com
  superfícies em papel/aquarela.
- As superfícies ativas usam o mascote PNG com proporção preservada e uma camada
  leve de acompanhamento do ponteiro/sinal de senha; o HTML não inicializa mais
  o `model-viewer`. O SVG fornecido foi preservado em
  `frontend/assets/mascot/aivyn-mascote.svg` para uma futura animação por partes.
  Os GLBs históricos continuam locais, mas não entram em deploys ou no pacote
  leve de análise.

## Lacunas para a próxima etapa

- A caixa postal `@itsaivyn.com` ainda não está provisionada; o endereço de login não deve ser apresentado como caixa postal funcional.
- Verificação de propriedade do domínio, recuperação de conta, MFA/passkeys e
  rotação operacional de segredos ainda precisam de endurecimento antes de beta
  público. O login já possui uma limitação básica de tentativas por origem
  observada diretamente pelo serviço.
- A memória atual continua sendo recuperação local leve por FTS/vetores
  determinísticos; isso não comprova memória semântica avançada.
- O controle de PC pelo app depende de conexão do agente, aprovação no PC e
  device selecionado; não é controle remoto visual completo.
- `status`, `download`, `mail` e integrações de modelos externos continuam
  planejados, não implementados como serviços de produção.
- O navegador dedicado, perfis isolados e automação verificável não estão implementados como produto de produção.
- Visualização remota completa, mouse e teclado pelo celular não estão comprovados pela superfície atual de ações.
- Caixa postal `@itsaivyn.com`, sincronização multi-dispositivo de memória e controle completo de contas externas não estão implementados no snapshot analisado.
- Os efeitos de movimento atuais são uma camada provisória de apresentação: a
  Web Audio só toca depois de interação do navegador, e o respeito a
  `prefers-reduced-motion` permanece obrigatório.

## Nota sobre memória atual

O armazenamento usa SQLite, FTS5 quando disponível e vetores determinísticos compactos baseados em tokens. O próprio código descreve essa abordagem como recuperação leve local, não como embedding semântico produzido por provedor. Não apresentar essa implementação como memória semântica avançada.

## Nota sobre testes

Na última execução local registrada nesta tarefa, a suíte tinha 36 testes
aprovados. Reproduzir o número no ambiente de desenvolvimento antes de usá-lo
como evidência atual. A suíte continua não comprovando prontidão de produção,
entrega de e-mail ou todas as propriedades do controle remoto.

## Próximas ações técnicas recomendadas

1. Endurecer recuperação, verificação de domínio, rate limits e sessão antes do beta.
2. Criar testes negativos de isolamento e de seleção de device no fluxo de chat.
3. Fazer threat model para sessão, memória, agente, navegador e conectores.
4. Implementar a primeira tarefa útil da conversa sem depender de IA local instalada.
5. Manter o controle desktop atual como capability opcional, evoluindo sem abrir shell arbitrário.
