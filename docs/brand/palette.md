# Paleta oficial de trabalho

A direção visual usa canvas preto no app autenticado e papel Bone na home pública
conforme a referência aprovada em 2026-12-14. A marca continua usando dois
acentos institucionais; os tons de papel e tinta são materiais de composição,
não novos acentos de produto.

| Nome | HEX | Papel |
|---|---|---|
| **Black** | `#050505` | Fundo principal, profundidade e base da identidade |
| **Charcoal** | `#252421` | Tinta e wordmark para composições claras |
| **Bone** | `#F4EBDD` | Tipografia principal, símbolo e contraste |
| **Oxide** | `#B96B4E` | Acento principal; no logo sobre fundo escuro usa-se `#D48A6D` |
| **Azul-petróleo de apoio** | `#4B7B87` | Segundo acento; uso auxiliar e discreto |
| **Watercolor paper** | `#F1E4CF` | Superfícies editoriais e versões de logo com fundo |
| **Watercolor ink** | `#5A3A25` | Contorno e texto das artes aquareladas |
| **Watercolor wash** | `#A9A8A1` | Lavagem fria secundária, sempre com baixa opacidade |

## Regras de uso

1. Black deve dominar a interface e as composições da marca.
2. Bone é a cor principal de leitura e dos elementos claros do logo.
3. Oxide deve ser raro e intencional. Não transformar todos os botões, links ou indicadores em cobre.
4. Não introduzir roxo, azul elétrico, ciano, verde-limão, dourado ou gradientes coloridos como cores da marca.
5. Superfícies secundárias podem usar papel, textura e lavagens aquareladas das referências fornecidas. Isso não transforma esses tons materiais em acentos de marca.
6. Estados de erro, sucesso e aviso precisam continuar acessíveis e não podem depender apenas da cor. A aplicação poderá usar semântica visual auxiliar quando necessário, sem alterar a paleta institucional.
7. Não usar brilho neon, reflexos metálicos ou efeitos que enfraqueçam a leitura em tamanhos pequenos.

## Tokens sugeridos

```css
:root {
  --aivyn-black: #050505;
  --aivyn-charcoal: #252421;
  --aivyn-bone: #F4EBDD;
  --aivyn-oxide: #B96B4E;
  --aivyn-oxide-dark: #D48A6D;
  --aivyn-teal: #4B7B87;

  --background: var(--aivyn-black);
  --foreground: var(--aivyn-bone);
  --accent: var(--aivyn-oxide);
  --border-subtle: rgb(244 235 221 / 14%);
  --surface-raised: rgb(244 235 221 / 5%);
  --text-muted: rgb(244 235 221 / 66%);
}
```

As proporções 85% Black, 13% Bone e 2% Oxide são apenas uma referência de composição, não uma regra rígida de cada tela.

## Compatibilidade com os arquivos enviados

O kit AIvyn v1 fixa as cores da wordmark e do mascote. A paleta de produto mantém o canvas preto e dois acentos; o azul-petróleo é o segundo acento auxiliar. Superfícies de papel são material editorial. Wordmark e mascote são usados em arquivos separados; o símbolo circular continua o mesmo. Consulte `brand/assets/README.md` para os nomes e usos vigentes.

## Critérios de validação

- Contraste de texto testado em cada superfície.
- Símbolo legível em preto e branco.
- Oxide continua discreto em desktop e mobile.
- Não depender de gradientes para distinguir o mascote; usar o recorte e a textura aquarelada recebidos.
- Testar aparência em fundo preto puro e em telas OLED.
