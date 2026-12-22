# Navegador dedicado

## Estado observado

O cliente Windows possui um workspace de navegador manual em app/windows/, com abas, navegação e perfil WebView2 separado do perfil autenticado do AIvyn. O Brain Lab também tem um agente experimental de navegação com ferramentas observadas e pausas para ação humana. Esses dois caminhos não estão integrados; a automação do Brain não faz parte do produto de produção. O contrato atual do painel Windows está em [windows-browser-workspace.md](windows-browser-workspace.md).

## Objetivo

Oferecer um ambiente web que Vyn possa utilizar com autorização, perfis persistentes e fronteiras de segurança claras.

## Direção proposta

Avaliar uma distribuição controlada baseada em Chromium ou uma solução suportada equivalente. Não iniciar com automação anexada ao perfil pessoal padrão do usuário.

## Requisitos

- Perfis separados por pessoa e/ou ambiente de trabalho.
- Sessões e cookies protegidos pelo sistema operacional.
- Separação entre memória conversacional e credenciais.
- Permissões por domínio e por tipo de ação.
- APIs oficiais como primeira opção.
- Automação de navegador somente onde for permitida.
- Captura de evidência suficiente para comprovar o estado final.
- Histórico de operações, botão de interrupção e revogação.
- Atualização segura do navegador e isolamento entre perfis.

## Limites

- Não contornar CAPTCHA, MFA, bloqueios, limites ou controles antiabuso.
- Não automatizar cadastro/ações quando os termos do serviço não permitirem.
- Não fingir que automação visual equivale a uma integração oficial.
- Não extrair ou reutilizar sessão/cookies do navegador pessoal.
- Não declarar operação concluída sem verificação.

## Integrações

Quando uma API oficial oferece a operação necessária, preferi-la ao controle visual do site. OAuth deve solicitar o menor conjunto de escopos possível e exibir o que será concedido.

## Decisões em aberto

Distribuição local ou ambiente remoto, sincronização de perfis, política de atualização, suporte a extensões, armazenamento de sessão, compatibilidade por sistema operacional e custo operacional.
