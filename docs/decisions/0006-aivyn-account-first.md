# 0006 — Conta aivyn como identidade obrigatória

Status: superseded by 0014 for identity ownership and production authentication; retained as history
Owner: Marcos
Date: 2026-12-10

## Decision

No primeiro produto aivyn, o login usa exclusivamente um endereço no domínio
`itsaivyn.com` e uma senha. Não serão aceitos Google, GitHub, Apple, magic
links ou outros provedores de identidade nesta etapa.

O PC Windows continua opcional. Uma conta pode conversar com Vyn, preservar
memória e usar as capacidades disponíveis sem parear um computador. O agente
Windows será uma capacidade adicional vinculada à conta, com aprovação explícita
do PC e roteamento por proprietário e dispositivo.

## Consequences

- A identidade da conta e a caixa postal aivyn são conceitos diferentes, mesmo
  que o identificador de login use o domínio aivyn.
- O backend precisa validar o domínio, armazenar senhas com hash resistente,
  revogar sessões e testar isolamento entre usuários.
- A criação de conta deve ter estados explícitos de validação, erro e sessão;
  não deve afirmar que uma caixa postal foi provisionada enquanto o provedor de
  e-mail não existir.
- Integrações externas, modelos e o PC entram depois da primeira conversa e
  ficam sujeitos a permissões granulares.

## First vertical slice

1. Cadastro, login, logout e sessão de conta. O cadastro coleta o identificador,
   a senha e o nome escolhido; o nome de usuário é o local-part do endereço
   `@itsaivyn.com`. Gênero não faz parte do núcleo e data de nascimento
   completa só entra em fluxo separado quando houver finalidade aprovada.
2. Primeira conversa sem PC.
3. Memória com `user_id` obrigatório no caminho autenticado.
4. Dispositivos listados por proprietário.
5. Pareamento opcional e aprovação preservada.

## Verification

- Testar domínio inválido, senha inválida, duplicidade, sessão expirada e
  revogada.
- Testar que dois usuários não conseguem ler a memória ou os dispositivos um
  do outro.
- Testar que uma ação desktop não seleciona o primeiro agente global.
- Inspecionar a aplicação em 1440, 1024, 768, 390 e 320 CSS px.
- Validar disponibilidade de nome de usuário e bloquear nomes reservados como `support`, `helper`, `platforms`, `login` e `recovery`.
