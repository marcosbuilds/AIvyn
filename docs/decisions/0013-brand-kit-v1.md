# 0013 — Kit de marca AIvyn v1

**Estado:** aceito  
**Responsável:** Marcos  
**Data:** 2026-12-14

## Contexto

O kit `AIvyn-kit-de-marca-v1.zip` atualiza a assinatura nominal e o personagem
da marca. O usuário confirmou que o símbolo circular de rede neural permanece
igual e pediu que os assets antigos fossem retirados das superfícies ativas e
que os arquivos fossem organizados.

## Decisão

- Usar a wordmark oficial `AIvyn` sem mascote, círculo ou slogan, na variante
  clara/escura adequada ao fundo.
- Preservar sem redesenho o símbolo circular já existente.
- Usar o mascote Vyn em forma de V, sem boca, como arte independente.
- Preservar os arquivos fonte recebidos em `docs/brand/assets/` e organizar
  os ativos web em `frontend/assets/brand/{symbol,wordmark,mascot}/`.
- Aplicar a paleta do kit: Black `#050505`, Bone `#F4EBDD`, Charcoal `#252421`,
  Oxide `#B96B4E`, Oxide para fundo escuro `#D48A6D` e azul-petróleo auxiliar
  `#4B7B87`.
- Prosa e identificadores continuam usando `aivyn`; `AIvyn` é a grafia do
  desenho de wordmark recebido.

## Consequências e limites

- Não combinar wordmark, símbolo e mascote em uma composição nova.
- A web usa o SVG oficial e WebP transparente; o Windows usa o PNG sem boca.
- Logos anteriores e modelos 3D legados não são ativos de interface. Alguns
  arquivos históricos ainda podem existir localmente; sua retirada física fica
  pendente se a ferramenta de arquivo bloquear a remoção. Assets ignorados pelo
  Git não fazem parte de um deploy baseado no repositório.
- O kit não altera identidade, permissões, arquitetura nem decisões do
  planejamento `planejamento.zip`.

## Verificação

- Conferir que as superfícies públicas e autenticadas usam os novos caminhos.
- Confirmar que favicon e manifest continuam usando o símbolo circular antigo.
- Revisar desktop e largura compacta após a mudança visual.
