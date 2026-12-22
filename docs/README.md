# aivyn — documentação do produto

**Versão:** 0.2  
**Data:** 2026-12-22

**Status:** base alinhada ao workspace e à matriz de direção; textos legais ainda dependem de revisão jurídica e validação dos serviços reais.

Esta pasta é a fonte de verdade do produto, da experiência, da arquitetura, da segurança, da operação e da marca. Ela separa o que o produto pretende fazer, o que já existe, o que está apenas proposto e o que ainda precisa de prova.

## Nome e direção

**aivyn é uma plataforma de inteligência pessoal.** Vyn acompanha a pessoa entre dispositivos, aplicações e serviços, mantém continuidade autorizada e pode executar tarefas dentro das permissões concedidas.

Em textos e identificadores, o nome técnico do produto é **aivyn**. O wordmark gráfico oficial fornecido no kit v1 é **AIvyn**; não converter o desenho em texto corrido. **Vyn** é a inteligência principal. A frase de marca é **AI that helps you Visualize Your Mind.**

O computador, o navegador dedicado e os serviços externos ampliam capacidades; nenhum deles é requisito para criar a conta ou começar uma conversa.

## Mapa da documentação

| Diretório | Guarda |
|---|---|
| [brand](brand/identity.md) | Identidade, logos, paleta, mascote, motion e ilustrações editoriais |
| [design](design/contract.md) | Prompts de assets e contrato visual das superfícies |
| [product](product/vision.md) | Intenção, princípios, capacidades, experiência e roadmap |
| [architecture](architecture/overview.md) | Contas, memória, dispositivos, execução e componentes |
| [security](security/model.md) | Modelo de ameaça, permissões e controles técnicos de privacidade |
| [legal](legal/README.md) | Rascunhos públicos de termos, privacidade e inventário de dados |
| [experience](experience/navigation.md) | Navegação e onboarding |
| [operations](operations/deployment.md) | Domínios, deploy, persistência e confiabilidade |
| [decisions](decisions/README.md) | Decisões vigentes e questões que ainda precisam de resposta |

Todos os diretórios usam uma única palavra em inglês. Decisões substituídas podem permanecer neste registro para explicar a evolução do produto, mas devem estar marcadas como históricas e vinculadas à decisão vigente. Elas não são instruções atuais.

## Como ler

- **Implementado:** há código ou comportamento observável no workspace.
- **Definido:** direção aprovada, ainda podendo exigir implementação.
- **Proposto:** recomendação que precisa de validação.
- **Aberto:** depende de experimento, contrato externo ou decisão explícita.
- **Rascunho legal:** texto de trabalho; não publicar sem entidade responsável, contatos e revisão jurídica.

Uma capacidade descrita como objetivo não é prova de que ela já está disponível. O estado observado fica em architecture/current-state.md e as alterações de direção ficam em decisions/.

A matriz de planejamento classifica conteúdo como confirmado,
proposta ou hipótese. Propostas e hipóteses não viram tarefas de implementação
sem confirmação explícita. O resumo de fronteiras está em
`architecture/planning-alignment.md`.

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
10. A marca usa Black, Bone e os acentos Oxide e azul-petróleo de apoio; aquarela é material de superfície.

## Estado atual resumido

O workspace contém frontend estático, backend FastAPI/gateway, agente Windows e contratos compartilhados. A entrada AIvyn usa localmente o serviço independente itsaivyn via OIDC Authorization Code + PKCE; o provedor escolhe contas, mantém sessões lembradas e é dono do cadastro e recuperação. A publicação e a prontidão para produção ainda dependem de domínios/client, e-mail verificado, SMTP, migrações e revisão de segurança. O login nativo AIvyn permanece separado e disponível no preview; o login publicado usa Turnstile validado no backend. O histórico é gerido no backend, a memória pessoal pede confirmação e há pareamento de dispositivos com aprovação no PC. A marca v1 mantém o símbolo circular PNG e separa wordmark AIvyn e mascote Vyn sem boca. A persistência local em SQLite ainda não comprova prontidão para produção. Caixa postal, notificações persistentes e conectores de e-mail não estão implementados.

O cliente Windows também oferece navegação manual em um perfil WebView2 separado. O agente de navegação do Brain roda apenas no laboratório isolado e ainda não consome esse contrato nem integra o produto de produção.

Antes de um lançamento público, atualizar o estado observado, repetir os testes, revisar o modelo de ameaça, confirmar os contratos de hospedagem e transformar os rascunhos legais em textos aprovados.

## Regra de mudança

Ao mudar uma decisão relevante:

1. atualizar a fonte canônica;
2. registrar a decisão em decisions/;
3. remover a redação duplicada ou contraditória;
4. indicar se o comportamento já foi implementado;
5. repetir a verificação da superfície afetada.

Nunca documentar credenciais, tokens, códigos de pareamento, cookies, chaves privadas ou dados pessoais reais.
