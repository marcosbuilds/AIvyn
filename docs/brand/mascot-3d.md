# Mascote: fonte 3D arquivada e presença ativa em PNG/SVG

## Estado atual

O mascote 3D não faz parte das superfícies ativas nem dos pacotes de
publicação. A presença usada em home, conta, login e app é o PNG transparente
`frontend/assets/aivyn-mascot.png`; a fonte vetorial fornecida pelo produto está
em `frontend/assets/mascot/aivyn-mascote.svg`.

## Estado do arquivo recebido

O arquivo de origem está em `Downloads/AIvyn.glb` e foi copiado para
`frontend/assets/mascot/AIvyn.glb`. Ele tem aproximadamente 146 MB, uma malha,
um material e nenhum rig, bone, skin, morph target ou animação nomeada.

Os GLBs abaixo são referências locais históricas para eventual trabalho de
modelagem; não são carregados pelo HTML, pelo service worker ou pelo pacote
leve. O bloqueio de seleção e arraste no PNG é apenas uma dissuasão: qualquer
asset entregue ao navegador pode ser copiado ou capturado.

## Histórico de exportação web

As variantes que existiam no workspace eram:

- `AIvyn-web.glb`: desktop, texturas comprimidas e malha otimizada, cerca de
  14,4 MB;
- `AIvyn-mobile.glb`: menos polígonos, texturas menores e a mesma escala,
  cerca de 11,7 MB.

Preferir Draco ou Meshopt para a geometria e WebP/KTX2 para texturas. O desktop
está dentro do alvo prático de 15 MB. O mobile ainda precisa de uma
exportação mais leve para chegar perto de 5 MB; não reduzir a qualidade por
CSS substitui essa etapa.

## Possível trabalho futuro de animação

O export deve conter bones ou controles para cabeça, olhos/pálpebras, orelhas,
braços/mãos, cauda e corpo. Para expressões, incluir shape keys para `blink`,
`squint`, `smile` e uma expressão neutra. Nomear os clips:

`idle`, `blink`, `head_turn`, `ear_wiggle`, `wave` e `wind_soft`.

O `mascot.js` atual usa o PNG e uma camada leve de movimento CSS/ponteiro,
respeitando `prefers-reduced-motion`. Uma animação real por partes só deve ser
retomada se houver um export vetorial/rig autorizado e verificável. Não embutir
efeitos sonoros no GLB. Sons
devem ficar em arquivos pequenos, separados e licenciados, sincronizados com
os eventos de movimento.

## Regras de produto

- O mascote é personagem e presença de marca; o símbolo circular continua sendo
  o ícone da AIvyn e da IA.
- Não esconder conteúdo nem a ação principal atrás de um canvas 3D.
- Respeitar `prefers-reduced-motion` e manter interação sem áudio.
- Desligar o carregamento do modelo fora da área visível e registrar erro sem
  quebrar o login, o cadastro ou o app.
- Cadastro, ajuda e recuperação usam o PNG apenas quando há espaço próprio; em
  mobile o slot pode ser omitido para preservar leitura e ação.
- O acompanhamento do ponteiro e os sinais de foco/senha do PNG são efeitos de
  apresentação. Piscar e olhos fechados com semântica própria só serão
  considerados concluídos quando o SVG tiver partes identificáveis ou houver um
  export animável verificável no navegador.
