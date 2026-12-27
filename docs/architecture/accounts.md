# Contas e identidade

## Responsabilidades

- **Serviço itsaivyn:** identidade externa, credenciais, cadastro, escolha de
  conta, fatores de autenticação e recuperação.
- **AIvyn:** usuário interno, perfil e preferências próprias do produto,
  sessões de app, conversas, memória, conexões e dispositivos.
- **Backend AIvyn:** valida a resposta do serviço itsaivyn e determina o
  `user_id` interno. O navegador não escolhe proprietário nem valida identidade.
- **Frontend AIvyn:** inicia o fluxo de entrada e mostra o estado do retorno. Não
  coleta senha itsaivyn nem é fonte de dados de conta.

O vínculo entre a identidade externa e o usuário interno precisa usar o
identificador estável definido no contrato do provedor, não o endereço de
e-mail como chave implícita.

## Regras

1. A entrada de produção usa o serviço de identidade itsaivyn; cadastro e
   recuperação pertencem a esse serviço.
2. O backend AIvyn valida emissor, destinatário, expiração, assinatura e demais
   requisitos definidos no contrato OAuth antes de emitir uma sessão própria.
   Não aceitar claims ou `user_id` enviados sem validação pelo cliente.
3. Tokens e segredos do cliente confidencial ficam no servidor. A sessão do
   navegador é emitida como cookie `HttpOnly`, `Secure` e `SameSite`; o bearer
   não trafega na URL nem é gravado em `localStorage` ou `sessionStorage`.
4. No preview local, o backend isolado continua sendo a fonte da existência e
   do estado da conta de teste. A interface não persiste a credencial da conta.
5. Sessões de usuário e autenticação de agentes usam credenciais e escopos
   distintos. Cada dispositivo pertence a um usuário ou vínculo explícito.
6. Não compartilhar cookies entre subdomínios sem análise e decisão de
   segurança. A sessão AIvyn é emitida pelo backend AIvyn.
7. Caixa postal, endereço de login e identidade são conceitos diferentes. Não
   prometer recebimento de e-mail por existir um identificador itsaivyn.
8. O fluxo desktop atual troca uma sessão AIvyn por um código de uso único no
   retorno loopback. Esse mecanismo não é, por si só, a integração OAuth com o
   serviço itsaivyn; precisa ser ligado ao contrato do provedor.

## Implementação local e limites

O backend deste checkout mantém `POST /api/auth/login` e
`POST /api/auth/signup` para contas nativas AIvyn. Ele também contém o início,
callback e troca de sessão OAuth atrás de configuração server-side, ligado ao
contrato OIDC local do projeto independente. Client, domínios e publicação de
produção continuam pendentes; login nativo AIvyn e itsaivyn continuam separados.

O projeto independente itsaivyn agora oferece, em desenvolvimento, um seletor
de contas lembradas, login por e-mail e senha, cadastro em três etapas e
recuperação por token. A entrada OIDC do AIvyn retoma o mesmo `state` depois da
escolha de conta. Isso descreve o código local, não uma implantação: domínio,
client confidencial, SMTP, verificação de e-mail, migração de produção, termos
aprovados e validação real ainda precisam ser concluídos antes de uso público.

O AIvyn mantém as rotas de conta nativa separadas da identidade itsaivyn. No
frontend web, a opção de login direto aparece somente no preview local. O
cliente Windows, porém, mantém e-mail/senha visível também em `Release`; esse
caminho exige Turnstile validado pelo backend e diverge da decisão 0014. A
configuração de Turnstile não transforma essa exposição em aprovação de produto
ou confirmação de publicação.

## Requisitos de integração

- Contrato publicado com início, callback, escopos, claims e logout.
- Fluxo OAuth com proteção de `state` e PKCE quando suportados pelo provedor.
- Validação de identidade e criação/vínculo do usuário no backend AIvyn.
- Expiração, revogação, logout e retorno seguro ao app e ao cliente Windows.
- Proteção contra abuso e testes de isolamento entre usuários.
- Nenhuma senha ou token de provedor no bundle estático, no armazenamento
  legível pelo JavaScript ou em logs.
