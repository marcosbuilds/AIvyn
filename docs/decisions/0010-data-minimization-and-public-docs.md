# 0010 — Minimização de dados e documentação pública

**Estado:** direção acordada para o produto; implementação pendente onde o código ainda divergir.  
**Data:** 2026-12-11  
**Responsável:** Marcos

## Contexto

O fluxo anterior tratava data de nascimento e gênero como campos obrigatórios, enquanto a função principal de aivyn é conversar, organizar, preservar continuidade autorizada e executar capacidades. A documentação também misturava política pública, controles técnicos e decisões históricas.

## Decisão

- O núcleo da conta precisa somente de um identificador de acesso, credencial protegida e dados opcionais de personalização.
- Gênero não é necessário para o núcleo e não deve ser coletado.
- Data de nascimento completa não é requisito do núcleo. Se uma regra de idade ou obrigação legal exigir esse dado, usar a menor precisão e retenção possíveis em um fluxo separado, com finalidade explícita.
- Conteúdo, memória, arquivos, conexões e telemetria devem ter finalidade, ownership, retenção e controles próprios.
- Termos e privacidade públicos ficam em legal/. Segurança e privacidade técnicos ficam em security/.
- O estado implementado precisa ser marcado quando ainda divergir desse alvo; não esconder a divergência em linguagem de marketing.

## Consequências

O cadastro e o backend atuais precisam ser revisados antes de um beta para remover obrigatoriedades que não têm finalidade documentada. A política pública não deve afirmar provedor, caixa postal, retenção, exclusão imediata, criptografia ou treinamento sem contrato e teste correspondentes.

## Verificação

- revisar schema, validação, UI e testes do cadastro;
- confirmar que nenhum segredo vai para memória, localStorage, logs ou pacote público;
- testar exportação/exclusão e isolamento entre contas;
- revisar a política com a entidade controladora e profissional jurídico;
- manter o inventário de dados atualizado com cada nova capacidade.
