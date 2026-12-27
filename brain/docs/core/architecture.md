# Arquitetura cognitiva

**Escopo:** esta página descreve subsistemas e hipóteses do runtime Brain em pesquisa; não define o objetivo completo do produto. Brain é o runtime e o ambiente para treinar, avaliar e entregar modelos. Loran é seu primeiro modelo e coordena agentes especialistas. Os componentes de memória, regras e recuperação descritos aqui são capacidades candidatas do runtime; só fazem parte da solução final se ajudarem Loran e os agentes a melhorar qualidade ou velocidade em tarefas reais.

**Hipótese**, exceto invariantes em decisions.md. VCA (Vyn Cognitive Architecture) é nome de trabalho, não um modelo treinado nem uma reprodução biológica. Os rótulos v0.x abaixo identificam fases históricas de implementação e não versões de Loran.

## Diferencial a testar: computação orientada à lacuna

RAG retorna documentos parecidos. Um agente tradicional pode ler, refletir e consultar novamente. Nossa hipótese combina (1) pistas pequenas, (2) agenda explícita de requisitos de evidência, (3) execução limitada de especialistas, (4) passagem de referências verificáveis, (5) consolidação e invalidação temporal. Não alegamos que componentes isolados sejam novos. O objetivo é obter mais respostas corretas por dólar e menor exposição de dados.

```
Entrada autorizada -> percepção -> candidatos -> revisão/commit -> repositório
                                                                |
Solicitação -> atenção -> agenda de lacunas -> memória/index/grafo
                               |                   |
                               +-> operações -> evidências
                                       ^          |
                                       +-- verificar lacunas
                                                  |
                                     pacote mínimo -> Vyn
                                                  |
                                     resultados observáveis -> manutenção
```

Quatro planos independentes: memória (fatos, origem e relações), execução (agenda, operações, limites), regulação (autorização, orçamento, consistência), projeção (Brain View). Nenhum cliente escreve políticas. Nenhum agente recebe credenciais de outros serviços. O armazenamento é canônico, índices são reconstruíveis, visualização é derivada.

## Protótipo Rust separado

brain/runtime/ contém um protótipo de pesquisa independente em Rust. Ele não define a arquitetura ativa, não é consumido pelo terminal experimental e não está conectado ao backend. A implementação Python de referência permanece em brain/braincore/.

## Caminhos

**Leitura**: autenticar no gateway futuro, determinar proprietário e finalidade, delimitar escopos, construir agenda, recuperar pistas, expandir somente relações autorizadas e úteis, materializar evidências, avaliar lacunas, verificar novamente versões/política, compor. Se não houver evidência, responder sem memória ou reconhecer ausência.

**Escrita**: evento autorizado -> deduplicação -> extração de candidatos -> classificação -> detecção de segredo -> política de confirmação -> commit transacional -> índices/visualização. Os especialistas propõem, o serviço de commit valida. Nunca usar texto gerado como verdade sem fonte. Job de ingestão não tem acesso a outras contas.

**Manutenção**: trabalhos pequenos, idempotentes, limitados por orçamento diário, disparados por eventos; consolidação não apaga fonte. Revogação incrementa versão de política e cancela trabalhos dependentes; revalidar antes do envio e commit. Em produção, usar filas duráveis e outbox transacional; não implementado.

## Separação de estados

Sessão efêmera: objetivos, requisitos, referências, candidatos, artefatos e resultados. Conhecimento durável: fatos e fontes autorizadas, versões, relações, instruções confirmadas. Telemetria: ações, duração, IDs permitidos, contadores e estados; não armazenar cadeia de pensamento. Identidade: fornecida por camada externa, não faz parte do Brain.

## Escala

Começar em processo único e SQLite. O protótipo varre registros permitidos, portanto cresce aproximadamente com o corpus e não é arquitetura de produção. Depois testar PostgreSQL com filtros/índice textual e pgvector, índices por partição, vizinhança limitada e fila. Banco de grafos separado só com vantagem medida. Contrato lógico deve sobreviver à troca de infraestrutura.

## Tempo como infraestrutura transversal (v0.2–v0.4)

[Temporal Runtime](time.md) atravessa os quatro planos existentes, não cria outra autoridade de memória. Clock fornece o referencial ao gateway; Calendar e Diary consultam ou propõem registros versionados; Temporal Context materializa referências sob demanda. Agenda cognitiva recebe lacunas temporais apenas quando necessárias. A preparação por gatilhos é hipótese e respeita B12/B15; fallback síncrono obrigatório. O cache não substitui o serviço de commit/autorização.

Na implementação atual, ClockSnapshot, revisões locais de evento/diário, TemporalSnapshot de referências e cache efêmero estão em `brain/braincore/temporal.py`. A agenda antiga permanece em `brain/experiments/baselines/v04/brain/agenda.py`; a política simbólica está em `brain/braincore/policy.py`. São protótipos locais com chamador confiável e fixtures sintéticos. O módulo temporal não está conectado ao BrainGate. Coverage/sync real, revalidação pelo gateway, cache persistente e preparação em background continuam pendentes.

## Substrato associativo v0.6 (experimento)

O caminho de memória estruturada implementado em `brain/braincore/graph.py` usa tabelas
SQLite de nós e arestas. Cada aresta tem proprietário, sujeito, predicado
tipado, objeto, confiança, instante observado, janela de validade, estado e
referência opaca da evidência. O caminho não grava frases de conversa, resumos
em Markdown ou texto livre nos nós. A fonte original permanece fora do grafo;
uma camada autorizada poderá resolver a referência se uma resposta precisar
de citação ou revalidação.

O fluxo experimental ativo é `mensagem atual -> parser/encoder -> conceitos e
candidatos -> recuperação limitada por proprietário/tempo/relação -> plano de
solução -> equipe determinística -> triplas JSON + relatórios -> adaptador do
modelo leitor`. Os glossários são descrições curtas da ontologia, não histórico
de usuário. Uma ambiguidade pode ativar mais de um conceito; nenhuma dessas
ativações, isoladamente, é fato.

O perfil persistente é uma rede de preferências, metas e restrições por
proprietário. Fatos e preferências persistentes permanecem `candidate`; o grafo
exige confirmação explícita antes de promovê-los. A exceção B36 aprende apenas
estilo de resposta de baixo risco após correções distintas repetidas e em uma
tabela owner-scoped sem prosa. O estado emocional atual é separado de
preferência estável e recebe validade curta. Correções
fecham a validade anterior, preservando a consulta histórica. Isso segue o
contrato atual de consentimento da memória pessoal. `ConversationIngestor` já
converte o turno efêmero em candidatos tipados com hash de origem e versão do
parser; o vocabulário de regras permanece limitado e não resolve entidades,
eventos e datas em diálogo livre com qualidade medida.

## Memória universal, memória pessoal e equipe local (v0.9)

`UniversalMemory` usa um banco SQLite dedicado, separado do grafo pessoal. Seu
manifesto fechado contém três nós tipados e duas relações: identidade de
apresentação `Vyn` e trabalho no projeto `AIvyn`. O dono `universal.vyn` é
reservado; a API do grafo rejeita escritas nesse espaço e gatilhos SQLite
bloqueiam insert/update/delete após a instalação. Cada leitura revalida o
manifesto e o conjunto exato de fatos. `BrainGate` rejeita usar a mesma
instância de banco para os dois espaços e não aceita o dono universal como
proprietário de uma sessão.

O leitor recebe JSON com `universal_read_only` e `personal_owner_scoped` em
campos separados. A política comportamental universal fica em manifesto
versionado independente; não é grafo de fatos nem recebe escrita do usuário.
O histórico não é serializado para o grafo. A entrada atual
é examinada por `ConversationIngestor`; referências persistidas contêm hash,
hora, parser e proprietário, sem a frase original. Preferências ficam como
candidatas e estados emocionais têm validade curta. Memória pessoal não é
copiada para a parte universal.

`BrainTeam` executa oito papéis locais determinísticos antes da composição:
proteção/prioridade, afeto, razão/tarefa, seleção de competência, recuperação
universal, recuperação pessoal, memória candidata e verificação. Os papéis
locais recebem campos estruturados; o texto do pedido segue ao compositor
depois do gate. Um caminho E29 separado pode chamar, sob demanda, três
especialistas NVIDIA com entradas temporárias e saídas fechadas por allowlists.
Ele não roda no `BrainGate`, não grava memória e não autoriza ferramentas. Os
oito papéis locais não são oito modelos ou processos autônomos.

As competências ficam em `braincore/skills.py`, associadas por IDs exatos de
tarefas locais. O roteador remoto só escolhe entre competências já ativadas
pelo Brain ou `none`. O revisor de plano só pode devolver fatos, checagens,
slots e áreas presentes no turno; o crítico só pode usar códigos e referências
permitidos. Vyn continua no adaptador NVIDIA já usado pelo backend, com
`nvidia/nemotron-3-ultra-550b-a55b`; roteador usa Decision 8B em SystemOne e
revisor/crítico usam Lightning 30B em Chat Completions. Cada credencial usa
uma variável diferente. E29 exige execução explícita e envia apenas fixture
sintético; ainda não há contrato de integração com backend.

No braço universal, o adaptador acrescenta a regra de apresentação e valida a
saída para bloquear rótulos explícitos como IA/chatbot e alegações de identidade
humana. O detector é baseado em padrões e não cobre toda paráfrase semântica;
ele é um controle local inicial, não uma garantia de segurança universal.

Essas mudanças fazem o armazenamento compartilhado ser um grafo com escopo
fechado, não uma coleção de arquivos de conversa. Ainda não implementam
consolidação longitudinal automática, ingestão aberta completa ou ganho
comprovado por volume de dados. Uma preferência pessoal segue dependendo de
evidência e confirmação; mais dados podem aumentar custo de ingestão e consulta,
e os limites de busca precisam ser medidos.

“Reptiliano, límbico e neocórtex” serão usados somente como metáfora de três
funções que cooperam: prioridade/proteção (risco, urgência, privacidade),
estado afetivo e metas/razão executiva. Não serão três cérebros artificiais
independentes. A hipótese das camadas anatômicas triúnicas é rejeitada pela
neurociência contemporânea; redes funcionais descritas como sobrepostas e
dinâmicas dão uma analogia de software mais segura.

O runtime Python ativo está em `brain/braincore/`. O antigo `core.py`, Store,
recuperação associativa textual, agenda e VCL ficam em
`brain/experiments/baselines/v04/`; não são importados pelo runtime atual.
E16/E17 seguem executáveis como comparação. Nenhum banco histórico local foi
migrado. `braincore/temporal.py` mantém registros de fonte de agenda/diário em
repositório separado e não está ligado ao `BrainGate`.
