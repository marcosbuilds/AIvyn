# Contas e identidade

## Modelo conceitual

- **User:** identidade pessoal principal.
- **Credential:** método de autenticação, com armazenamento e rotação seguros.
- **Session:** sessão de navegador/aplicativo, curta e revogável.
- **Device:** computador, celular ou outro dispositivo vinculado.
- **Agent:** executor instalado em um dispositivo, associado a um proprietário.
- **Connection:** autorização concedida a um serviço externo.
- **Mailbox:** caixa postal opcional vinculada à conta aivyn.
- **Account profile:** nome e preferências declaradas pelo usuário, sempre
  separadas de credenciais e memória operacional. Dados de idade, quando
  necessários, ficam em campo separado e não são requisito do núcleo.
- **Username:** local-part exclusivo do endereço `@itsaivyn.com`, validado
  contra contas existentes e nomes reservados do produto.

## Regras

1. Um usuário pode possuir vários dispositivos.
2. Um dispositivo pertence a um usuário ou a um vínculo explicitamente compartilhado, nunca por seleção global.
3. Sessões de usuário e autenticação de agentes devem usar credenciais e escopos distintos.
4. No v1, o identificador de login é obrigatoriamente um endereço
   `@itsaivyn.com`; outros provedores de identidade não são aceitos.
5. A caixa postal e o mecanismo de recuperação precisam ser tratados como
   capacidades explícitas; o backend não deve afirmar que uma caixa foi
   provisionada enquanto o provedor não estiver integrado.
6. Revogação de conta ou dispositivo deve invalidar tokens e impedir novas operações.
7. O cadastro na plataforma não deve exigir um PC.
8. O seletor de contas do app pode lembrar contas aivyn neste navegador, mas
   cada sessão continua sendo autenticada e revogável no backend.
9. O login desktop usa um código de callback de uso único, ligado à sessão web,
   ao `return_uri` loopback e ao `state`; tokens de sessão nunca trafegam na
   URL. A sessão recebida pelo Windows é protegida pela DPAPI do usuário.
10. Nome e sobrenome são dados de perfil. Gênero não é coletado pelo núcleo.
   Data de nascimento completa só entra se uma finalidade legal ou de segurança
   for aprovada e explicada.

## Requisitos antes de beta público

- Verificação de propriedade dos identificadores `@itsaivyn.com`.
- Hash seguro de senhas quando usadas, MFA/passkeys conforme estratégia.
- Proteção contra brute force e enumeração de contas.
- Recuperação com expiração e uso único.
- Lista de nomes reservados e consulta de disponibilidade sem substituir a
  validação definitiva no cadastro.
- Rotação/revogação de sessões.
- Testes de isolamento entre dois ou mais usuários.
- Registro de mudanças de segurança e notificações apropriadas.
