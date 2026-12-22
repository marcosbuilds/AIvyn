# VynCore: plano do primeiro modelo

## Decisão de arquitetura

O nome do componente treinável será **VynCore**. Ele é um modelo de decisão de memória, não um modelo conversacional: recebe turnos anteriores de um único falante, a mensagem atual e uma memória candidata, e estima se a memória pertence à persona daquele falante. A mensagem atual é entrada explícita; o histórico anterior é congelado antes dela. Não escreve memória, não autoriza ferramentas, não produz resposta ao usuário e não recebe identificador de conta.

O conhecimento pessoal continuará em armazenamento externo, isolado por dono. Os pesos compartilhados só podem aprender padrões gerais de seleção a partir de corpus público ou de dados cujo uso para treinamento tenha consentimento e proveniência verificáveis. O modelo compartilhado não será atualizado com conversas de clientes.

## Plano e critérios de saída

1. **Auditoria e limites:** manter o pacote `brain/` como laboratório; não conectar ao backend. Não ler bancos locais privados nem enviar conteúdo privado para provedores.
2. **Dados:** usar o Multi-Session Chat (MSC), corpus público de conversas humanas de pesquisa, com licença reportada como MIT na documentação acadêmica. Registrar URL, versão, SHA-256, divisões oficiais e contagens. O conjunto representa inglês e conversas de duas pessoas com personas atribuídas; não representa usuários AIvyn.
3. **Tarefa estreita:** aprender atribuição/seleção de fatos de persona a partir do histórico anterior do falante e da mensagem atual. Usar sessões 2–3; a divisão oficial `train` serve apenas para ajuste, `valid` para seleção/limiar e `test` fica bloqueada até congelar três execuções do candidato. Cada negativo tem de pertencer ao outro falante e ter sido observado em turno anterior. As conversas, não pares de frases, definem a unidade de separação.
4. **Modelo:** encoder multilíngue MiniLM congelado como extrator de representação; treinar em Python/NumPy um cabeçote logístico compacto sobre vetores de contexto, candidato e relação entre eles. Esta etapa treina o cabeçote de decisão, não faz fine-tuning do encoder nem treina um LLM.
5. **Baselines e avaliação:** comparar com similaridade cosseno, ajustar limiares somente em validação e medir no teste F1, precisão, recall, AUROC e AUPRC em três seeds. Estimar intervalo de confiança por bootstrap agrupado por conversa. Relatar latência e tamanho do artefato. Não chamar métrica em MSC de validação de produção.
6. **Artefato portátil:** exportar o cabeçote para ONNX e testar paridade numérica entre NumPy e ONNX Runtime. O encoder e o tokenizador ficam artefatos separados, com revisão de licença e checksums próprios. ONNX não inclui autorização, armazenamento, política nem orquestração de agentes.
7. **Portão de versão:** o experimento recebe apenas um ID de execução/build até que haja ganho reproduzível. Só atribuir `0.0-alpha.0` se as três seeds superarem o baseline no holdout, cada ganho tiver IC de 95% agrupado por conversa acima de zero e a validação ficar no máximo 0,01 de F1 abaixo do baseline, sem falha de paridade, vazamento temporal ou sobreposição de conversas. O cabeçote é sem estado e não recebe ID de dono; isso não prova o isolamento da futura camada de armazenamento/serving. Cada compilação recebe hash próprio e não altera a versão do modelo. `alpha` significa experimental, não estável.
8. **Próximo portão científico:** antes de qualquer integração, exigir um conjunto novo em português, duplamente anotado por humanos, com fatos apoiados/não apoiados, correções, mudanças de preferência, abstenção e esquecimento; avaliar isolamento por dono e segurança com tentativas de contaminação. Integração exige contrato separado e aprovação explícita.

## Critérios para parar

- Se o modelo não demonstrar ganho sobre o baseline no teste congelado, não publicar uma versão; registrar o resultado negativo e redesenhar a tarefa ou os dados.
- Se o desempenho só melhorar em validação, tratar como seleção excessiva e não versionar.
- Se o ganho existir apenas em MSC/inglês, restringir a alegação a esse domínio.
- Nunca usar `longmemeval_s_cleaned.json` para treinamento: ele permanece benchmark externo de recuperação e raciocínio de memória.

## Referências de dados e implementação

- Xu, Szlam & Weston, *Beyond Goldfish Memory: Long-Term Open-Domain Conversation*, ACL 2022: https://aclanthology.org/2022.acl-long.356/
- Página oficial do MSC: https://parl.ai/projects/msc/
- Empacotamento/versão e SHA-256 do download MSC v0.1: https://raw.githubusercontent.com/facebookresearch/ParlAI/main/parlai/tasks/msc/build.py
- Evidência acadêmica sobre a licença MIT do MSC distribuído via ParlAI: https://aclanthology.org/anthology-files/queue/pdf/acl/2022.acl-long.356.pdf
- PyTorch e ONNX Runtime não são necessários para executar o cabeçote; ONNX Runtime já está disponível no ambiente de serving local. A exportação é um grafo tensorial, não o Brain inteiro.
