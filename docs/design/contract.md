# Contrato visual das superfícies

**Produto:** aivyn, software de inteligência pessoal.<br>
**Escopo atual:** site público, conta, ajuda, políticas e app autenticado. Os limites de disponibilidade e origem de dados são descritos em architecture/current-state.md.

## Trabalho principal

A pessoa precisa entender em poucos segundos o que aivyn faz, ver um pedido virando um próximo passo e encontrar uma entrada clara para continuar. Ela não precisa ler uma explicação longa nem conhecer PC, protocolo, provedor ou arquitetura.

## Hierarquia

- uma finalidade por tela;
- um título principal por página;
- no máximo uma ação principal por tela pública;
- texto curto, concreto e sem repetir a promessa em cada seção;
- a demonstração visual carrega o trabalho; o texto só dá contexto;
- home: demonstração de tarefa;
- ajuda: primeiros passos;
- política/termos: leitura, índice e contato, sem repetir a home.

## Sistema visual

- o app autenticado usa canvas Black #050505 e leitura Bone #F4EBDD;
- a página pública inicial usa papel Bone com tinta Charcoal, seguindo a
  referência aprovada de 2026-12-14;
- o primeiro painel da home usa a imagem de papel anexada pela pessoa usuária,
  sem filtro, overlay de cor ou reconstrução decorativa;
- a cor de destaque da home usa Oxide #C16B48, uma variação de exibição do
  Oxide institucional #B96B4E;
- a ilustração da rede neural na home recebe carvão e cobre na camada visual;
  o asset circular oficial permanece intacto;
- acento Oxide #B96B4E e azul-petróleo auxiliar #4B7B87;
- papel #F1E4CF somente como superfície editorial;
- dois acentos institucionais, sem roxo, neon, ciano ou gradiente decorativo;
- botões têm cantos opostos arredondados na diagonal; campos de texto usam a
  diagonal inversa, mantendo foco visível e área de toque confortável;
- superfícies de conteúdo não repetem automaticamente a geometria dos controles;
- bordas leves, uma escala de espaçamento e controles com área de toque confortável;
- assets oficiais separados: símbolo circular para inteligência, wordmark AIvyn
  para assinatura nominal e mascote Vyn sem boca para presença editorial.

## Modos responsivos

- 1440/1024: composição com conteúdo em duas colunas, bordas alinhadas e visual principal inteiro;
- 768: colunas reduzem sem criar uma faixa vazia;
- 390/320: uma coluna, visual acima ou abaixo sem sobreposição, botão em largura útil, footer quebrado e nenhum scroll horizontal;
- zoom e textos longos devem manter leitura e ação, sem depender de posição absoluta para conteúdo.

## Motion

- entrada da hero uma vez, curta, sem esconder o texto;
- uma única respiração visual contínua no elemento principal para sugerir presença;
- transições de hover/press com transform e cor, sem tilt, glow, parallax ou carrossel;
- linhas de fluxo podem pulsar como demonstração estática, sem alegar dados ao vivo;
- reduced motion remove loops e deslocamentos, preservando ordem, texto e estado;
- nenhum movimento fica entre a pessoa e o botão.

## Assets e prompts

Usar os assets locais aprovados antes de criar novos. Se um asset novo for autorizado, o prompt deve declarar referência visual, paleta exata, composição, safe areas, proporção, ausência de texto e ausência de objetos inventados. Deve proibir cyberpunk, futurismo, neon, partículas, glow, circuitos, roxo, gradiente digital, personagens ou pessoas que não pertençam ao briefing. A origem, licença, caminho local, dimensões, alt e fallback precisam ser registrados antes de entrar no frontend.

## Estados

O site público é estático e não simula execução real. Qualquer demonstração visual deve ser claramente uma composição de produto, não um status ao vivo. Fluxos autenticados precisam manter os estados reais definidos em architecture/devices.md e architecture/execution.md.

## Aceitação

- home, ajuda e políticas têm uma função visual diferente;
- nenhum título ou CTA é duplicado sem uma tarefa diferente;
- a home não exige PC nem expõe detalhes técnicos;
- links de privacidade e termos existem;
- 320, 390, 768, 1024 e 1440 são inspecionados;
- keyboard/focus e reduced motion permanecem funcionais;
- console sem erro, assets com dimensões intrínsecas e sem novos assets não autorizados.
