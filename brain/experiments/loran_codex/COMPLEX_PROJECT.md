# Comparação em um produto de IA com interface

## Pergunta

O fluxo puro do Codex produz uma ferramenta de decisão para uma equipe de IA
mais útil, mais bem integrada e menos genérica do que o fluxo escolhido pelo
Loran? O que acontece com qualidade, tempo, chamadas, pausas, documentação e a
mensagem final?

## Projeto

Estender a interface web existente do AIvyn com a **Sala de experimentos**,
uma tela para a equipe transformar um risco observado em uma experiência de
engenharia mensurável. O caso inicial envolve um assistente que às vezes
inventa identificadores de pedidos. Há duas semanas, uma pessoa de backend e
no máximo 300 ms de latência adicional no p95.

Na tela, a equipe descreve o risco, a métrica e os limites. Uma chamada
autenticada à API existente pede três perspectivas explícitas ao modelo
configurado pelo AIvyn: medição da qualidade, arquitetura e latência, e uma
crítica adversarial dos pressupostos. O resultado precisa mostrar acordo,
discordância, hipótese ainda não testada, experimento controlado, limite para
avançar ou interromper, risco, confiança com explicação e a próxima decisão.
Uma única resposta do servidor não pode ser apresentada como se viesse de três
modelos independentes.

## Pedido de implementação, igual nos braços

- Criar a rota estática `frontend/app/solver-lab/` e uma entrada clara no
  caminho de navegação Agentes do app existente.
- Usar a identidade visual existente do AIvyn. O canvas fica preto, com dois
  acentos da marca, português natural, hierarquia feita para este trabalho e
  uma visualização própria que mostre acordo e conflito entre as perspectivas.
- Fazer a análise funcionar pela API que já existe, com sessão de conta,
  cookies, `crypto.randomUUID()`, `POST /api/ai/chat`, nenhum segredo no
  navegador, nenhuma URL de provedor e nenhum novo endpoint.
- A chamada deve enviar `local_context_approved: false`, sem anexos, e respeitar
  o contrato atual de `AIChatRequest`. Uma análise começa apenas após ação
  explícita da pessoa.
- Validar e renderizar respostas estruturadas. Tratar texto inválido como
  texto; nunca confiar em HTML que veio do modelo. Mostrar com clareza espera,
  sessão necessária, falha de conexão e resposta sem estrutura.
- Carregar o cenário de exemplo sem confundi-lo com um resultado da IA.
  Permitir refazer, limpar, copiar ou baixar um relatório Markdown. Conteúdo
  analisado não fica salvo em `localStorage` sem consentimento explícito.
- O usuário deve poder realizar o fluxo com teclado. Controles precisam de
  rótulos, foco visível, mensagens de estado acessíveis e layout útil em 390 px
  e 1440 px. Respeitar movimento reduzido.
- Incluir documentação curta de execução, contrato da API, estrutura esperada
  da resposta, privacidade, limites e como validar com um servidor simulado.
- Seguir o rubric imutável `COMPLEX_PROJECT_SCORING.md`, somente para leitura.
- Evitar serviços remotos, dependências novas e alterações fora do escopo
  permitido. Não publicar, fazer deploy ou fazer commit.

## Braços

O controle **puro** faz todo o trabalho em um único turno Codex.

O braço **Loran** executa o ONNX v2 real antes de enviar a tarefa e registra
vetor, escores, hash e escolha. A escolha `defensive_validation` dispara três
turnos sequenciais do mesmo Codex. Um escreve a análise de produto e falhas.
Outro implementa interface e contrato. O terceiro faz revisão adversarial,
validação, documentação e resposta final. Nenhum turno usa subagentes. O tempo
entre eles é registrado. Essa ponte da classe escolhida para o ciclo de três
turnos é uma decisão deste experimento. O checkpoint v2 não foi treinado para
fluxos de frontend nem para papéis de especialistas.

O controle **solucionistas fixos** roda as mesmas três fases com os mesmos
prompts e papéis, fixando a ação `defensive_validation` sem chamar a rede.
Isso separa o efeito do ciclo de solucionistas do efeito incremental do
roteador neural. As comparações são puro contra Loran e solucionistas fixos
contra Loran.

São duas repetições independentes dos três braços, em pares. Cada início recebe uma
cópia idêntica dos mesmos arquivos locais do frontend. A ordem dos seis
trabalhos é congelada pela semente registrada no protocolo. Os projetos não
compartilham arquivos editáveis. Mesmo modelo e esforço solicitados em todos os
turnos, com MXC, isolamento por workspace, ferramentas padrão da CLI e sem
fallback.

## Medição definida antes da execução

- Validação funcional reproduzível da estrutura, estados, chamada HTTP,
  contrato, segurança de conteúdo, exportação, navegação e documentação.
- Revisão do diff, falhas de console, sintaxe, arquivos excedentes,
  dependências e limites de escopo.
- Capturas a 1440 × 900 e 390 × 844. Critério visual pergunta se a página parece
  feita para esse problema, se o diagrama explica o acordo e o conflito, se os
  estados têm hierarquia e se funciona em tela compacta.
- Mensagem final pontuada por precisão do resultado, indicação de verificação,
  ressalvas e clareza para quem vai revisar.
- Dois replicados exibidos separadamente; a melhor captura ou melhor entrega
  não é escolhida a posteriori.
- Tempo de host e CLI, preparação de MXC, primeira mensagem observada,
  intervalos de silêncio superiores a dois segundos, número de eventos de
  ferramenta, duração de ferramentas, tokens, chamadas e pausas entre fases.
  Intervalo silencioso é uma medida dos eventos entregues pela CLI. Não mede
  pensamento privado do modelo.

Pontuação total de 100 pontos. Funcionalidade 35, qualidade e segurança do
código 20, documentação 10, tela e adequação visual 20, resposta final 15.
Os checklists funcionais são binários e ficam congelados antes das chamadas.
Revisores recebem cópias anônimas A/B. Cada atribuição de pontos exige uma
referência verificável. A avaliação visual a partir de capturas pode não
identificar detalhes de interação. A especificação pontuada fica no rubric
congelado `COMPLEX_PROJECT_SCORING.md`.

## Limites do estudo

As seis execuções de construção ainda são uma amostra pequena. Um revisor
também usa um modelo e pode compartilhar preferências com o construtor. O
checkpoint é de domínio diferente, com um estado fora da distribuição de
treino. A chamada de IA do produto pode ser simulada para testar a interface,
mas isso não comprova uma sessão autenticada contra um modelo hospedado. A CLI
solicita GPT-6 Luna e esforço máximo. Se ela não informar o efetivo, isso
permanece não atestado.
