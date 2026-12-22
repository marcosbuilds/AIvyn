# Assets oficiais de marca

Este diretório preserva os originais do kit AIvyn v1 em pastas por tipo. Estes são os arquivos-fonte canônicos; exports otimizados usados na web ficam em `frontend/assets/brand/`, e cópias usadas pelo Windows ficam em `app/windows/assets/brand/`. Ilustrações editoriais para documentação ficam separadas em `docs/brand/illustrations/`.

Em 22 de dezembro de 2026, sete aliases históricos da raiz foram removidos após confirmar que eram cópias byte a byte dos originais organizados abaixo e que não tinham referências no código nem nos documentos. Use os caminhos canônicos deste catálogo. Arquivos 3D antigos do mascote permanecem fora da árvore ativa em `local/archives/`.

## Símbolo de rede neural

`symbol/network-icon.png` e `symbol/network-icon-paper.png` são os mesmos arquivos circulares já usados antes do kit v1. Eles continuam como símbolo da AIvyn e da inteligência Vyn. As versões WebP em `frontend/assets/brand/symbol/` são reduções de tamanho para favicon e home.

## Wordmark

- `wordmark/svg/AIvyn-primary-light.svg`: carvão e terracota, para fundos claros.
- `wordmark/svg/AIvyn-primary-dark.svg`: osso e terracota, para fundos escuros.
- `wordmark/svg/AIvyn-mono-charcoal.svg` e `AIvyn-mono-bone.svg`: versões monocromáticas.
- `wordmark/png/`: exports transparentes em alta resolução fornecidos no kit.
- `wordmark/preview/AIvyn-wordmark-preview.png`: comparação visual de uso em claro e escuro.

A wordmark oficial contém apenas o nome **AIvyn**, com `v` terracota. Não inclui mascote, símbolo circular ou slogan.

## Vyn

- `mascot/transparent/Vyn-sem-sorriso-transparente.png`: original transparente em resolução integral.
- `mascot/transparent/Vyn-sem-sorriso-transparente.webp`: versão web transparente fornecida no kit.
- `mascot/paper/Vyn-sem-sorriso-aquarela.png`: arte aquarelada com fundo.
- `mascot/preview/Vyn-preview-fundo-claro-escuro.png`: prova de contraste.

O mascote foi aprovado sem boca; preserve os dois olhos, a forma em V, a paleta, os braços, os pés e o ponto terracota. Não acrescente sorriso, moldura, sombra ou contorno.

## Uso

Use SVGs originais da wordmark em interfaces. Use WebP transparente do mascote na web e PNG original em superfícies que não aceitam WebP. Preserve as proporções e os espaços negativos. O círculo de rede neural permanece separado do mascote e da wordmark.

## Rotas ativas

- Web: `/assets/brand/wordmark/`, `/assets/brand/symbol/` e `/assets/brand/mascot/` correspondem a `frontend/assets/brand/`.
- Windows: recursos de marca ficam em `app/windows/assets/brand/`; a URI WPF usa `/Aivyn.Windows;component/assets/brand/`.
- Originais: este diretório é a referência para identificar a variante oficial; não copie aliases antigos para a raiz.
