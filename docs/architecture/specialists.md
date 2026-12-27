# Especialistas internos

**Estado:** taxonomia e contrato conceituais. Os papéis experimentais do Brain
não estão integrados ao produto; o estado observado está em
[integração do Brain](brain-integration.md).

## Papel

Vyn é a inteligência principal. Especialistas são competências internas acionadas sob demanda para tarefas que se beneficiem de conhecimento, ferramentas ou validação específica.

## Áreas iniciais possíveis

- Navegação e web.
- Sistemas e desktop.
- Comunicação.
- Pesquisa e análise.
- Arquivos e documentos.
- Organização e agenda.

A lista é uma taxonomia de capacidades, não uma lista obrigatória de agentes independentes.

## Contrato de delegação

Cada trabalho delegado recebe: objetivo, contexto mínimo, permissões, ferramentas permitidas, formato de saída, critérios de conclusão, timeout e necessidade de verificação.

## Coordenação

- Não chamar múltiplos modelos para operações triviais.
- Evitar agentes conversando livremente sem resultado definido.
- Manter estado e histórico de trabalho.
- Ter verificação independente em operações relevantes.
- Permitir troca de modelo sem perda da identidade da Vyn.
- Medir melhoria real de qualidade, custo e latência.

## Interface

Não apresentar uma equipe de avatares como se o usuário precisasse gerenciar cada agente. Vyn continua responsável pela relação e pela resposta final.
