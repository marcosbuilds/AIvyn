# Primeiro acesso

## Objetivo

A pessoa deve compreender o valor do AIvyn antes de conectar um computador,
importar arquivos ou conceder acesso a serviços externos.

## Fluxo

1. Acessar `itsaivyn.com` e entender em poucas linhas o que Vyn faz.
2. Abrir o AIvyn sem precisar de PC.
3. Escolher **Continuar com itsaivyn**. O serviço de identidade oferece as
   opções de conta existente, troca de conta e criação.
4. Retornar ao AIvyn depois da autenticação autorizada pelo serviço.
5. Conhecer Vyn em uma conversa curta e experimentar uma tarefa sem integração.
6. Visualizar como histórico e memória funcionam, incluindo como apagar dados.
7. Só depois, conectar serviços ou dispositivos de forma opcional.

## Regras

- Credenciais, criação e recuperação da identidade pertencem ao projeto
  itsaivyn. O AIvyn não coleta senha itsaivyn.
- Não tratar o cadastro direto do backend AIvyn como o fluxo OAuth de produção.
  Esse legado ainda está no código e a migração depende do contrato do provedor.
- Não pedir acesso amplo a contas logo no primeiro acesso.
- Explicar cada permissão no contexto em que será usada.
- Permitir pular conexões e retornar depois.
- Não fabricar memórias sobre o usuário.
- Não pedir gênero ou data de nascimento completa sem uma finalidade separada e
  explicada.
- Mostrar como consultar e apagar uma memória.
- O primeiro resultado útil deve ser alcançável sem configuração complexa.

## Critério de sucesso

Uma pessoa sem agente desktop consegue entrar por itsaivyn, iniciar uma
conversa, entender a memória e retomar uma interação em outro dispositivo.
