# Documentação do AIvyn

Esta pasta registra a direção do produto, as decisões e a arquitetura. O código
é a fonte para comportamento presente; [o snapshot](architecture/current-state.md)
registra a inspeção de 24/12 e ainda precisa de nova validação.

## Comece por aqui

| Se você quer… | Leia |
|---|---|
| Consultar o último snapshot datado | [Estado do checkout](architecture/current-state.md) |
| Entender a direção do produto | [Visão e escopo](product/scope.md) |
| Encontrar componentes e fronteiras | [Visão de arquitetura](architecture/overview.md) |
| Saber o que já foi decidido | [Registro de decisões](decisions/README.md) |
| Conferir deploy, dados e operação | [Deploy e ambientes](operations/deployment.md) |
| Ver requisitos de proteção e privacidade | [Modelo de segurança](security/model.md) |
| Consultar os fluxos da interface | [Navegação](experience/navigation.md) |
| Encontrar marca e direção visual | [Identidade da marca](brand/identity.md) |
| Ler termos e privacidade | [Rascunhos legais](legal/README.md) |

its AIvyn reúne a plataforma **AIvyn** e o projeto separado **Brain**. Brain
mantém documentação e releases próprias em seu
[repositório público](https://github.com/marcosbuilds/brain). Loran ainda
depende de gates de avaliação e integração; Brain não faz parte do caminho de
produção atual.

## Estados usados nesta documentação

| Estado | Significado |
|---|---|
| Presente no checkout | Há código ou conteúdo observável no estado local indicado |
| Integrado localmente | O código participa de um fluxo do checkout; isso não confirma publicação |
| Definido | Há uma decisão de produto ou arquitetura, ainda podendo exigir implementação |
| Proposto | Há uma recomendação, sem decisão ou implementação confirmada |
| Hipótese | A afirmação requer avaliação empírica antes de ser tratada como resultado |
| Histórico ou legado | Registro mantido para explicar uma etapa anterior; não é instrução vigente |

Quando um documento mistura estados, ele deve dizer quais trechos descrevem
implementação e quais descrevem direção futura. Nenhuma interface ou teste local
prova que a mesma versão esteja publicada.

## Organização

- `product/`: visão, escopo, capacidades e propostas de roadmap
- `architecture/`: componentes, fronteiras, contratos e estado observado
- `decisions/`: decisões aceitas, propostas e decisões substituídas
- `security/`: modelo de ameaça, autenticação, permissões e privacidade técnica
- `experience/`: fluxos e regras de interação
- `operations/`: publicação, domínios, persistência e confiabilidade
- `legal/`: rascunhos públicos e inventário técnico de dados
- `brand/` e `design/`: identidade, ativos e contratos visuais

Os guias de Cloudflare em `operations/` e decisões substituídas em
`decisions/` permanecem como histórico. Consulte a seção de status do próprio
arquivo antes de usá-los.

## Padrão editorial e evidência

- Use um título principal por arquivo, níveis de cabeçalho em ordem e títulos
  curtos em sentence case, conforme o [guia de títulos do Google](https://developers.google.com/style/headings).
- Use nomes de link que indiquem o destino e tabelas para comparar dados,
  seguindo o [guia de estilo do GitHub Docs](https://docs.github.com/en/contributing/style-guide-and-content-model/style-guide).
- Registre data, comando e escopo ao citar uma verificação local. Separe
  resultados observados de prontidão de produção.
- Para afirmações científicas, cite a fonte primária e descreva a população,
  tarefa e limites que ela realmente estudou. Marque como hipótese qualquer
  aplicação que ainda não tenha sido testada no aivyn.
- Não registre credenciais, tokens, códigos de pareamento, cookies ou dados
  pessoais reais.

O manifesto manual de hashes de 22/12/2026 foi movido para
[o arquivo histórico](archive/manifests/MANIFEST-2026-12-22.md); ele não é o
índice vigente. Os relatórios de auditoria de segurança têm um índice próprio em
[security/README.md](security/README.md) e devem ser lidos como registros
históricos datados.
