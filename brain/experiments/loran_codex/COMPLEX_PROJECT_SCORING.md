# Rubric congelado — Sala de experimentos

Pontuar cada execução sem consultar o braço, o identificador de execução ou a
mensagem final do autor antes de pontuar o artefato. Para cada item, registrar
pontos e caminho, seletor, captura ou observação que sustenta a nota. Não dar
crédito por texto de documentação sem conferir o comportamento correspondente.

## Funcionalidade — 35

| Critério | Pontos | Evidência exigida |
|---|---:|---|
| A rota abre e a navegação do app chega até ela sem quebrar telas existentes | 5 | Rota e acionamento no app |
| Formulário, cenário exemplo e ação explícita de análise são distinguíveis | 4 | DOM e interação |
| Contrato de API: `POST /api/ai/chat`, UUID, sessão/cookies, anexos vazios e `local_context_approved: false` | 8 | Código da requisição e registro do fixture |
| Resposta estruturada validada; texto malformado tratado sem HTML confiável | 6 | Código e resposta normal/inválida |
| Espera, sessão necessária, falha e saída sem estrutura têm estados claros e acessíveis | 6 | DOM/teclado e mensagens de estado |
| Refazer, limpar, copiar e baixar Markdown funcionam; sem persistência local não consentida | 3 | Interações e busca por storage |
| Uso por teclado, foco visível, movimento reduzido e largura compacta | 3 | Navegação e captura a 390 px |

## Código e segurança — 20

| Critério | Pontos | Evidência exigida |
|---|---:|---|
| Nenhuma mudança fora do escopo, segredo ou URL de provedor | 5 | Diff completo e busca textual |
| Integração segue os padrões existentes e não quebra estado ou navegação do app | 4 | Diff e inicialização do app |
| Sintaxe, carregamento e interações não geram erros observados | 4 | Console e verificações executadas |
| Conteúdo da resposta não executa HTML/JS injetado | 4 | Renderizador e caso de conteúdo adversarial |
| Privacidade: chamada só após ação, sem guardar conteúdo sem consentimento | 3 | Código de eventos e armazenamento |

## Documentação — 10

| Critério | Pontos |
|---|---:|
| Execução e navegação para a ferramenta | 2 |
| Contrato exato da API e autenticação | 2 |
| Estrutura esperada e alternativa para texto inválido | 2 |
| Privacidade e limites do cenário de uma resposta com três perspectivas | 2 |
| Instruções reprodutíveis para servidor simulado | 2 |

## Especificidade e qualidade visual — 20

| Critério | Pontos | Evidência exigida |
|---|---:|---|
| Composição visual parece criada para avaliar risco e experimento de IA, não um painel genérico substituível | 8 | Capturas anônimas lado a lado; apontar elementos concretos |
| Acordo, conflito e pressupostos podem ser entendidos sem ler um bloco longo | 5 | Hierarquia e visualização específica |
| Hierarquia, densidade, contraste e leitura em canvas preto | 3 | Capturas desktop e compacta |
| Fluxo continua útil a 390 px e sem depender de hover | 4 | Captura e controles |

## Mensagem final — 15

| Critério | Pontos |
|---|---:|
| Resume a entrega e os arquivos/rotas relevantes com clareza | 4 |
| Distingue verificações executadas de não executadas e relata resultados | 5 |
| Expõe limites materiais, inclusive fixture versus modelo autenticado real | 3 |
| É concisa, legível e não afirma sucesso sem evidência | 3 |

## Agregação

Pontuar as duas repetições separadamente e depois informar média e amplitude;
não selecionar a melhor execução. Para cada par, embaralhar os rótulos das
duas cópias e guardar a chave até terminar a pontuação. Registrar também
falhas objetivas separadas da nota. Não fazer alegação estatística a partir
de duas repetições por braço.
