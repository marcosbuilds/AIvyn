# Roadmap proposto

A sequência abaixo é uma proposta de dependências. Não representa cronograma fechado nem compromisso de entrega.

## Etapa 1 — Fundamento multiusuário

- Contas, autenticação, recuperação e sessões.
- Relacionamento entre usuário e dispositivos.
- Isolamento de dados por usuário em todos os endpoints e tarefas.
- Web/mobile utilizáveis sem desktop.
- Telemetria, auditoria e testes de autorização.

**Saída esperada:** uma pessoa cria uma conta, usa Vyn, encerra a sessão e retoma de outro dispositivo sem acesso cruzado a dados.

## Etapa 2 — Continuidade e memória

- Memória por usuário e escopos de sincronização.
- Origem, data, confiança, contexto e exclusão.
- Histórico e estado de tarefas.
- Recuperação contextual e avaliação de precisão.

**Saída esperada:** Vyn retoma um trabalho com contexto correto e consegue explicar de onde veio uma informação.

## Etapa 3 — Execução desktop e controle móvel

- Múltiplos agentes Windows por conta.
- Seleção explícita do dispositivo-alvo.
- Ações locais allowlisted e permissões granulares.
- Visualização ao vivo, mouse, teclado e transferência segura quando implementados.
- Canal seguro iniciado pelo agente, revogação e interrupção.

**Saída esperada:** o usuário solicita no celular uma ação permitida no PC vinculado e recebe evidência real do resultado.

## Etapa 4 — Navegador dedicado

- Distribuição controlada baseada em Chromium ou tecnologia validada.
- Perfis isolados e armazenamento protegido de sessões.
- Automação via API oficial quando possível e navegador quando permitido.
- Aprovação para operações sensíveis e trilha de auditoria.

O cliente Windows já oferece navegação manual em perfil WebView2 separado. O agente de navegador do Brain permanece experimental e isolado; a integração automatizada prevista nesta etapa continua aberta.

**Saída esperada:** Vyn executa fluxos web autorizados em perfil isolado sem acessar indiscriminadamente o navegador pessoal.

## Etapa 5 — Integrações e comunicação

- Contas externas por OAuth/API oficial.
- Caixa postal `@itsaivyn.com` por provedor apropriado.
- Integração contextual com mensagens, arquivos e agenda.
- Políticas de envio e ações externas.

Para e-mail, o primeiro corte é: receber no domínio aivyn; importar Gmail,
iCloud e outros provedores somente por autorização oficial; apresentar tudo em
uma caixa; e enviar somente por `@itsaivyn.com`. Rascunho, envio, resposta,
exclusão e regras começam separados e auditáveis.

**Saída esperada:** Vyn consegue conectar dados e executar fluxos suportados entre serviços.

## Etapa 6 — Especialistas e automações complexas

- Competências especializadas acionadas sob demanda.
- Verificadores independentes.
- Planejamento multi-etapa e recuperação.
- Avaliações de qualidade, custo, latência e confiabilidade.

**Saída esperada:** trabalhos complexos são concluídos com controle e evidências sem introduzir uma “fábrica de agentes” desnecessária.

## Regra de avanço

Não avançar uma etapa apenas porque a interface está pronta. Exigir critérios de segurança, testes de regressão, observabilidade e validação com tarefas reais.
