# Superfícies do frontend AIvyn

## Organização e fluxo de cada página

O frontend estático usa `frontend/` como raiz de publicação. Cada rota tem uma
função própria; não se deve copiar o cartão de login para áreas que têm outra
intenção.

| Rota no checkout | Host/entrada | Responsabilidade |
|---|---|---|
| `frontend/index.html` | `itsaivyn.com` | Apresentar o AIvyn e abrir o app |
| `frontend/app/` | `app.itsaivyn.com` ou `/app/` | Entrada do AIvyn e workspace autenticado |
| `frontend/account/` | `/account/` em preview | Ponte curta para o serviço itsaivyn; sem cadastro ou senha |
| `frontend/account/recovery/` | `/account/recovery/` em preview | Ponte para gerenciamento de acesso no serviço itsaivyn |
| Serviço itsaivyn | `account.itsaivyn.com` | Identidade, escolha de conta, cadastro e recuperação, em projeto separado |
| `frontend/help/` | `help.itsaivyn.com` | Ajuda pública e primeiros passos |
| `frontend/privacy/` | `itsaivyn.com/privacy/` | Política pública de privacidade em revisão |
| `frontend/terms/` | `itsaivyn.com/terms/` | Termos públicos de uso em revisão |

## Regras

- `itsaivyn.com` é o serviço de identidade independente. O AIvyn é seu cliente;
  não publica nem administra suas credenciais.
- **Continuar com itsaivyn** chama o início OAuth no backend. O serviço
  independente mostra contas lembradas, login, cadastro e recuperação.
- `/account/` neste projeto é uma ponte de desenvolvimento e não pode voltar a
  apresentar cadastro. O hostname `account.itsaivyn.com` não deve ser
  encaminhado pelo `route.js` do AIvyn.
- O preview local pode mostrar uma identidade de teste para validar a API local.
  O backend valida a conta e emite a sessão como cookie protegido. Não guardar
  senha ou token em `localStorage` ou `sessionStorage`.
- O contrato local OIDC, callback, escopos e claims fica na documentação do
  serviço itsaivyn. Client de produção, domínio e publicação precisam de
  configuração própria antes de liberar a entrada pública.
- Ao retornar ao `/` com sessão AIvyn válida, o site consulta `/api/auth/me` e
  encaminha a pessoa para o app. O retorno à apresentação pública fica
  disponível depois do logout.
- O app mantém estados próprios para conversa, histórico, atividade, contas,
  memória, dispositivos e configurações. Se uma API não existe, a página mostra
  indisponibilidade real, não conteúdo de exemplo.
- O PC não é requisito para entrar no app. O computador mantém a decisão final
  sobre aprovar um novo dispositivo.
- A direção visual usa Black, Bone e dois acentos. Ações e campos mantêm cantos
  opostos arredondados. Cada rota pode usar uma composição diferente.
- `privacy` e `terms` são páginas de leitura. Enquanto os textos legais não
  tiverem entidade responsável, contato e revisão aprovados, mostrar a
  limitação claramente.
- Não compartilhar cookies entre subdomínios automaticamente. A sessão AIvyn
  deve ser validada e emitida pelo backend do AIvyn.

## Movimento e acessibilidade

- Navegações entre documentos podem usar View Transitions curtas e discretas.
- Trocas internas do workspace animam a entrada da nova área sem atrasar a
  interação.
- `prefers-reduced-motion` desativa animações.
- O link de salto ao conteúdo fica fora da tela no uso normal e aparece quando
  recebe foco de teclado (`:focus-visible`).
- Verificar as rotas em desktop e larguras compactas, com teclado, foco e
  console sem erros.

## Publicação

`frontend/` é a raiz estática de Netlify conforme `agents.md`. Guias Cloudflare
registram topologia anterior; não alteram o deploy nem autorizam que o AIvyn
assuma o hostname do serviço de identidade.
