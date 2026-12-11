# Superfícies do frontend aivyn

## Organização atual

O frontend estático continua com `frontend/` como raiz de publicação, mas cada
superfície fica em seu próprio diretório para manter responsabilidades claras:

| Diretório | Host/entrada | Responsabilidade |
|---|---|---|
| `frontend/index.html` | `itsaivyn.com` | Apresentação pública e entrada para conta/app |
| `frontend/account/` | `account.itsaivyn.com` ou `/account/` | Criação e perfil inicial da conta aivyn |
| `frontend/app/` | `app.itsaivyn.com` ou `/app/` | Método itsaivyn, seletor de contas, login e aplicação autenticada |
| `frontend/account/recovery/` | `account.itsaivyn.com/recovery/` | Entrada dedicada para recuperação, sem afirmar entrega de e-mail antes do provedor |
| `frontend/help/` | `help.itsaivyn.com` | Ajuda pública inicial e primeiros passos |
| `frontend/privacy/` | `itsaivyn.com/privacy/` | Política pública de privacidade em revisão |
| `frontend/terms/` | `itsaivyn.com/terms/` | Termos públicos de uso em revisão |
| `frontend/assets/` | compartilhado | Logo, mascote e ícones aprovados |

## Regras

- `account` é uma superfície dedicada de criação de conta, não uma identidade
  alternativa ao app.
- `app` é a casa autenticada e concentra conversa, atividade, contas,
  memória, dispositivos e configurações.
- O seletor de contas pode lembrar identificadores neste navegador, mas nunca
  substitui uma sessão autenticada pelo backend.
- O PC não aparece como pré-requisito para acessar o app.
- A home e o login usam uma ação principal por tela. Textos auxiliares podem ser reduzidos no mobile sem esconder validações ou estados.
- A linguagem visual compartilhada usa cantos opostos arredondados em painéis,
  ações e campos. `select`, data e checkbox devem preservar essa geometria; o
  foco continua visível em Oxide, sem outline branco padrão.
- `help` já possui uma superfície estática inicial; `status`, `download` e
  `mail` continuam reservados até terem conteúdo, contrato e configuração próprios.
- `privacy` e `terms` são páginas públicas de leitura. Enquanto os rascunhos
  legais não tiverem entidade, contato e revisão aprovados, a página deve
  mostrar essa limitação e não fingir ser um texto jurídico final.
- Não compartilhar cookies entre subdomínios automaticamente; a API recebe a
  sessão explicitamente e cada superfície deve manter seus limites de origem.

## Verificação

As superfícies devem ser verificadas separadamente em desktop e compactos. A
landing pública, o cadastro e o login não podem depender do WebSocket do PC.
O pareamento só começa na área de dispositivos e precisa manter os estados
`encontrando`, `aguardando aprovação`, `conectado`, `indisponível` e `erro`.

## Publicação e mascote

- A origem de publicação desta etapa é `frontend/`; o Worker Cloudflare precisa
  receber esse estado, não o ZIP antigo de `frontend/deploys/2026-12-08`.
- A home usa o PNG transparente do mascote no header e no CTA. O palco da
  direita usa o PNG circular da IA; não há carregamento de modelo 3D nas
  superfícies ativas.
- A régua “pedido · contexto · ação” usa o símbolo circular oficial
  `aivyn-ai-icon.png`. O antigo `mark.svg`, que trazia a marca visual do Orbit,
  foi removido e não deve reaparecer em páginas ou pacotes.
- Os arquivos GLB antigos permanecem apenas como material local de referência e
  não entram no HTML, no service worker ou no pacote de publicação. O mascote
  ativo é `frontend/assets/aivyn-mascot.png`, com `aivyn-mascote.svg` disponível
  como fonte vetorial para futuras animações por partes. Os PNGs de marca que
  não são o mascote continuam podendo servir como ícone, favicon ou OG image.
- O PNG do mascote entra no pacote público somente para o botão pequeno de login.
  Seleção, arraste e interação direta ficam desativados como dissuasão; um asset
  entregue ao navegador não pode ser tecnicamente impedido de ser copiado ou
  capturado.
- A aplicação deve mostrar a mensagem de erro do contrato `{ detail, error,
  request_id }` sem expor stack trace ou detalhes de provedor.
