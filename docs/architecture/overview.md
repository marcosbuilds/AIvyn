# Visão de arquitetura

**Estado:** arquitetura lógica desejada, não mapa de capacidades presentes. A
implementação e as lacunas verificadas estão em
[estado atual](current-state.md).

## Princípio

Uma experiência unificada, com separação clara entre identidade, memória, coordenação, conectores e executores.

## Componentes lógicos

1. **Experiência:** web e mobile; apresenta Vyn, atividade, memória, contas e dispositivos.
2. **Identidade:** o serviço itsaivyn autentica; o backend AIvyn valida a
   identidade externa, emite sessões próprias e aplica políticas de acesso.
   Cadastro, credenciais e recuperação ficam no provedor independente.
3. **Coordenação:** interpreta tarefas, prepara planos e seleciona capacidades.
4. **Memória:** persiste dados autorizados por usuário e fornece recuperação contextual.
5. **Conectores:** APIs de serviços externos e integrações oficiais.
6. **Executores:** navegador dedicado, agentes desktop e ferramentas determinísticas.
7. **Verificação:** valida efeitos reais, reúne evidências e registra estado.
8. **Auditoria:** rastreia ações, permissões, aprovações, falhas e revogações.

## Separações obrigatórias

- Conta de usuário não é o mesmo que dispositivo.
- Sessão web não é o mesmo que sessão de agente.
- Memória não é cofre de credenciais.
- Modelo de IA não é autoridade de autorização.
- Pedido de execução não é prova de execução.
- Navegador automatizado não deve compartilhar o perfil pessoal padrão sem uma decisão explícita e segura — a recomendação é não compartilhar.

## Propriedades desejadas

- Multiusuário com isolamento forte.
- Múltiplos dispositivos por conta.
- Múltiplos executores, com roteamento por proprietário e dispositivo.
- Suporte a modelos substituíveis.
- Tarefas idempotentes quando possível, com estado persistente.
- Observabilidade sem registrar segredos.
- Capacidade de revogar acessos e interromper tarefas.

## Tecnologias

A documentação não fixa uma stack definitiva para a nova arquitetura. O repositório analisado contém FastAPI, SQLite, frontend estático e agente Windows. Qualquer migração de banco, backend, protocolo ou framework deve ser respaldada por requisitos e provas de conceito.
