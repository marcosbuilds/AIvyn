# Contas e sessões

A conta representa uma pessoa na plataforma. Dispositivos, sessões e conexões são recursos separados e não devem escolher o proprietário de uma operação por conta própria.

## Regras

- O backend valida a sessão e deriva dela o proprietário dos dados.
- O frontend não envia um identificador de usuário como prova de identidade.
- Senhas e credenciais de serviços não pertencem ao bundle estático, aos logs ou à memória de conversa.
- Um dispositivo precisa estar associado à conta correta e pode ser revogado.
- A saída da conta encerra o acesso da sessão no cliente.

O fluxo visível deve indicar quando está carregando, aguardando uma decisão, conectado ou indisponível. Esta página descreve fronteiras do produto, não um relatório de segurança nem o estado de um ambiente publicado.
