# Experiência principal

**Estado:** princípios e fluxos pretendidos para a experiência. Não confirma
que cada área ou plataforma esteja implementada; consulte o [estado do checkout](../architecture/current-state.md).

## Casa da Vyn

`app.itsaivyn.com` é a experiência autenticada principal. O usuário deve encontrar Vyn sem navegar por um conjunto de produtos separados.

O login do AIvyn usa o serviço de identidade itsaivyn, mantido em projeto
separado. **Continuar com itsaivyn** leva a pessoa ao serviço para escolher uma
conta existente, trocar de conta ou criar uma. O AIvyn não cria identidade nem
coleta senha itsaivyn. A rota local `/account/` serve somente de encaminhamento.

O AIvyn mantém sua própria sessão de produto no backend depois que o provedor
confirma a identidade. No preview local, uma conta de teste isolada existe para
validar o app; ela não representa o fluxo de produção nem possui privilégios
administrativos.

## Áreas principais

- **Início:** conversa com Vyn e solicitações recentes.
- **Atividade:** tarefas em andamento, resultados, falhas e histórico verificável.
- **Contas:** serviços externos conectados, permissões e revogação.
- **Memória:** informações que Vyn retém, origem, contexto, atualização e controles.
- **Dispositivos:** celulares e computadores vinculados, estado e capacidades disponíveis.
- **Arquivos:** documentos e materiais que o usuário disponibiliza.
- **Configurações:** identidade, privacidade, sessões, preferências e segurança.
- **Conta:** perfil, dados pessoais declarados, sessões e segurança de acesso.

A caixa de entrada pode ser uma área da aplicação quando o serviço de e-mail estiver disponível. O navegador dedicado é uma ferramenta de execução, não necessariamente uma seção de navegação permanente.

## Interface

- Fundo preto dominante.
- Poucos elementos persistentes na tela.
- Composição consistente entre desktop e mobile.
- Campo de mensagem limpo, com seleção de ferramentas e contexto de forma discreta.
- Painel de atividade acessível quando Vyn está trabalhando.
- Estado do dispositivo apresentado sem exagerar status ou capacidades.
- Confirmações proporcionais ao risco da ação.

## Transparência de execução

Quando Vyn estiver trabalhando, o usuário pode ver: objetivo entendido, plano resumido, recursos que serão utilizados, permissões necessárias, progresso, evidência final e pendências. Não expor raciocínio privado do modelo; mostrar explicações operacionais e evidências observáveis.
