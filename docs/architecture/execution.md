# Execução de tarefas

**Estado:** contrato de comportamento pretendido. O agente atual cobre apenas
um conjunto limitado de ações locais; consulte
[capacidades](../product/capabilities.md) antes de tratar os requisitos abaixo
como implementação existente.

## Ciclo obrigatório

1. Interpretar a solicitação e resolver ambiguidades relevantes.
2. Criar um plano com etapas observáveis.
3. Identificar recursos, dispositivos e permissões necessários.
4. Pedir aprovação quando a ação exigir confirmação.
5. Executar com ferramenta delimitada.
6. Verificar o efeito por fonte independente quando possível.
7. Persistir estado e evidências sem segredos.
8. Comunicar conclusão, falha, bloqueio ou incerteza.

## Classes de risco

- **Baixo:** leitura e organização sem efeitos externos relevantes.
- **Moderado:** alterações locais reversíveis ou atualizações de conteúdo.
- **Alto:** envio externo, publicação, compras, exclusões, mudanças de segurança, operações financeiras ou criação/alteração de contas.

As classes são uma orientação; uma matriz final deverá ser aprovada e testada por tipo de ferramenta.

## Requisitos técnicos

- IDs de tarefa e de cada ação.
- Timeout, cancelamento e retry com política explícita.
- Idempotência quando suportada.
- Limites de execução e concorrência.
- Logs sem conteúdo sensível desnecessário.
- Evidência tipada: resposta de API, arquivo, estado de página, evento do sistema etc.
- Tratamento de resultado parcial.
- Botão de interrupção para operações em execução.

## Linguagem de resultado

Usar “concluído” apenas quando houver evidência suficiente. Caso contrário, usar “tentado”, “parcial”, “aguardando sua aprovação”, “bloqueado” ou “não foi possível verificar”.
