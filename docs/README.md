# aivyn — documentação do produto

**Versão:** 0.2  
**Data:** 2026-12-11  
**Status:** base consolidada; textos legais ainda dependem de revisão jurídica e da validação dos serviços reais.

Esta pasta é a fonte de verdade do produto, da experiência, da arquitetura, da segurança, da operação e da marca. Ela separa o que o produto pretende fazer, o que já existe, o que está apenas proposto e o que ainda precisa de prova.

## Nome e direção

**aivyn é uma plataforma de inteligência pessoal.** Vyn acompanha a pessoa entre dispositivos, aplicações e serviços, mantém continuidade autorizada e pode executar tarefas dentro das permissões concedidas.

A forma visível e técnica do produto é **aivyn**, sempre em minúsculas. **Vyn** é a inteligência principal. A frase de marca é **AI that helps you Visualize Your Mind.**

O computador, o navegador dedicado e os serviços externos ampliam capacidades; nenhum deles é requisito para criar a conta ou começar uma conversa.

## Mapa da documentação

| Diretório | Guarda |
|---|---|
| brand | Identidade, logos, paleta, mascote e motion |
| design | Prompts de assets e contrato visual das superfícies |
| product | Intenção, princípios, capacidades, experiência e roadmap |
| architecture | Contas, memória, dispositivos, execução e componentes |
| security | Modelo de ameaça, permissões e controles técnicos de privacidade |
| legal | Rascunhos públicos de termos, privacidade e inventário de dados |
| experience | Navegação e onboarding |
| operations | Domínios, deploy, persistência e confiabilidade |
| decisions | Decisões vigentes e questões que ainda precisam de resposta |

Todos os diretórios usam uma única palavra em inglês. Não existe mais uma pasta de decisões legadas: decisões substituídas saíram da documentação ativa e não devem ser reintroduzidas sem uma nova decisão.

## Como ler

- **Implementado:** há código ou comportamento observável no workspace.
- **Definido:** direção aprovada, ainda podendo exigir implementação.
- **Proposto:** recomendação que precisa de validação.
- **Aberto:** depende de experimento, contrato externo ou decisão explícita.
- **Rascunho legal:** texto de trabalho; não publicar sem entidade responsável, contatos e revisão jurídica.

Uma capacidade descrita como objetivo não é prova de que ela já está disponível. O estado observado fica em architecture/current-state.md e as alterações de direção ficam em decisions/.

## Princípios fundamentais

1. Vyn é a inteligência e a relação principal com a pessoa.
2. A experiência funciona sem Windows e sem PC conectado.
3. Identidade, memória autorizada e tarefas têm proprietário explícito.
4. Conectar uma conta não concede autorização ilimitada.
5. A resposta do modelo nunca é prova suficiente de execução.
6. A interface mostra estados, limites, aprovações e evidências sem expor raciocínio privado.
7. Memória é controlável: consultar, corrigir, exportar, pausar e excluir.
8. Coletar o mínimo de dados necessário para uma finalidade explicada.
9. Menor privilégio, separação de segredos e isolamento entre usuários são requisitos de produto.
10. A marca usa Black, Bone e Oxide; aquarela é material de superfície, não uma nova paleta de produto.

## Estado atual resumido

O workspace contém frontend estático, backend FastAPI/gateway, agente Windows e contratos compartilhados. Há cadastro e sessão de conta, pareamento de dispositivos e uma superfície limitada de controle desktop. Isso ainda não comprova caixa postal, memória sincronizada avançada, navegador dedicado de produção, controle remoto visual completo, publicação atualizada ou prontidão para beta.

Antes de um lançamento público, atualizar o estado observado, repetir os testes, revisar o modelo de ameaça, confirmar os contratos de hospedagem e transformar os rascunhos legais em textos aprovados.

## Regra de mudança

Ao mudar uma decisão relevante:

1. atualizar a fonte canônica;
2. registrar a decisão em decisions/;
3. remover a redação duplicada ou contraditória;
4. indicar se o comportamento já foi implementado;
5. repetir a verificação da superfície afetada.

Nunca documentar credenciais, tokens, códigos de pareamento, cookies, chaves privadas ou dados pessoais reais.
