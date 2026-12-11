# Paleta oficial de trabalho

A direção visual atual combina o canvas preto com superfícies de papel e lavagens de aquarela. A marca continua usando dois acentos institucionais; os tons de papel e tinta são materiais de composição, não novos acentos de produto.

| Nome | HEX | Papel |
|---|---|---|
| **Black** | `#050505` | Fundo principal, profundidade e base da identidade |
| **Bone** | `#E6E2D9` | Tipografia principal, símbolo e contraste |
| **Oxide** | `#B87954` | Acento de marca, detalhes e estados de destaque muito seletivos |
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
  --aivyn-bone: #E6E2D9;
  --aivyn-oxide: #B87954;

  --background: var(--aivyn-black);
  --foreground: var(--aivyn-bone);
  --accent: var(--aivyn-oxide);
  --border-subtle: rgb(230 226 217 / 14%);
  --surface-raised: rgb(230 226 217 / 5%);
  --text-muted: rgb(230 226 217 / 66%);
}
```

As proporções 85% Black, 13% Bone e 2% Oxide são apenas uma referência de composição, não uma regra rígida de cada tela.

## Compatibilidade com os arquivos enviados

As novas logos e suas versões com papel estão preservadas em `brand/assets/`. O frontend usa os mesmos PNGs em `frontend/assets/`; não redesenhar o símbolo por CSS nem misturar o mascote com o ícone circular.

## Critérios de validação

- Contraste de texto testado em cada superfície.
- Símbolo legível em preto e branco.
- Oxide continua discreto em desktop e mobile.
- Não depender de gradientes para distinguir o mascote; usar o recorte e a textura aquarelada recebidos.
- Testar aparência em fundo preto puro e em telas OLED.
