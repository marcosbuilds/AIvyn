# Escopo do produto

**Status:** direção do produto. A implementação disponível no checkout está
separada em [estado atual](../architecture/current-state.md).

## O que aivyn pretende ser

aivyn é uma inteligência pessoal que ajuda a pessoa a entender o que quer fazer, organizar o próximo passo, executar capacidades autorizadas e preservar continuidade entre contextos.

O ciclo do produto é:

**entender → planejar → autorizar → executar → verificar → comunicar → preservar**

O valor está na continuidade verificável, não em responder mais uma pergunta isolada.

## Primeiros trabalhos do produto

1. Conversar e organizar uma solicitação sem exigir um PC.
2. Mostrar o plano e pedir aprovação quando uma ação tiver impacto.
3. Usar memória somente quando a pessoa permitir e conseguir controlá-la.
4. Encontrar um dispositivo pertencente à conta e esperar a aprovação feita no próprio PC.
5. Explicar o que foi concluído, o que falhou e qual evidência existe.

## Fora do primeiro escopo

- autonomia ilimitada;
- acesso silencioso a contas externas;
- leitura ou envio de e-mail sem integração e escopo explícitos;
- navegador usando o perfil pessoal padrão;
- contorno de CAPTCHA, MFA, limites ou termos de serviços;
- armazenamento indiscriminado de conversas, arquivos ou credenciais;
- promessa de caixa postal só porque o login usa @itsaivyn.com;
- exposição de uma equipe de agentes ou marcas internas para a pessoa gerenciar.

## Público e linguagem

A primeira experiência é para pessoas que querem continuar um trabalho entre celular, web e computador, mas não querem administrar uma arquitetura de agentes. A linguagem deve ser humana, curta e concreta. A interface deve demonstrar um pedido avançando para um próximo passo, com poucos títulos, poucos botões e estados honestos.

## Critério de prontidão

Uma capacidade só pode entrar na experiência principal quando tiver fonte de dados real, permissões definidas, estados de carregamento/vazio/erro, comportamento compacto, acessibilidade básica, evidência de sucesso e caminho de revogação ou rollback.
