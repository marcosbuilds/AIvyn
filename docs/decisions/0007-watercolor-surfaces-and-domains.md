# 0007 — Superfícies por subdomínio e linguagem aquarelada

Status: partially superseded by 0014 for identity ownership and account-host routing; retained for visual direction
Owner: Marcos<br>
Date: 2026-12-10

## Contexto

O produto deixou de ser uma experiência dependente do PC. A entrada pública,
o cadastro e a aplicação autenticada precisam ter responsabilidades separadas,
sem transformar cada subdomínio em um produto isolado. As novas referências de
marca também definem uma linguagem de aquarela, papel e pigmento.

## Decisão

Para o estado atual da identidade, esta decisão foi substituída pela 0014:
`account.itsaivyn.com` pertence ao serviço itsaivyn independente e não deve ser
servido pelo projeto AIvyn. As regras visuais e de help continuam válidas.

- `itsaivyn.com` apresenta o produto e encaminha para as superfícies corretas.
- Regra histórica, substituída pela 0014: `account.itsaivyn.com` foi pensado
  como cadastro do AIvyn; agora pertence ao serviço itsaivyn independente.
- `app.itsaivyn.com` concentra o seletor de contas, login e workspace autenticado.
- `help.itsaivyn.com` é uma superfície pública de ajuda, inicialmente enxuta.
- `mail.itsaivyn.com` continua reservado para um futuro atalho da caixa de entrada;
  não afirmar que a caixa postal já foi provisionada.
- O símbolo circular conectado continua sendo o ícone de Vyn/aivyn. Desde o kit
  de marca AIvyn v1 (14/12/2026), a wordmark oficial é apenas `AIvyn`; o mascote
  Vyn em forma de V é um ativo separado, sem boca.
- As interfaces usam Black como canvas, Bone para leitura, Oxide como acento e
  lavagens de papel/aquarela apenas como superfícies materiais.

## Consequências

- Links entre superfícies devem apontar para o host canônico quando o usuário
  estiver em `itsaivyn.com`; em preview/local, devem continuar funcionando por
  rotas internas.
- Cada superfície pode ser publicada separadamente, mas compartilha assets e
  contratos sem compartilhar cookies entre subdomínios por padrão.
- O manifest e o favicon usam o símbolo da IA, não o mascote.
- A direção aquarelada não autoriza gradientes neon, roxo, brilho metálico ou
  redesenho CSS das logos recebidas.

## Verificação

- Inspecionar `/, /account/, /app/ e /help/` em 1440, 1024, 768, 390 e 320 CSS px.
- Confirmar que o cadastro e o login exibem apenas `@itsaivyn.com`.
- Confirmar que o app abre sem sessão de PC e que o seletor de contas funciona
  com contas salvas localmente.
- Confirmar que o símbolo aparece no favicon/manifest e que a wordmark e o
  mascote são ativos separados.
