# 0005 — Navegador isolado

**Estado:** proposta técnica<br>
**Data:** 2026-12-08

## Decisão proposta

Avaliar um navegador dedicado ou ambiente Chromium gerenciado com perfis isolados. Não anexar o executor ao perfil pessoal padrão do navegador do usuário.

## Consequências

- Sessões e cookies separados.
- Cofre de credenciais independente da memória.
- Permissões por site e ação.
- APIs oficiais como primeira opção.
- Operações web limitadas pelos termos e mecanismos do serviço.
- Necessidade de atualizações seguras, sandboxing, auditoria e interrupção.

## Em aberto

Distribuição local ou remota, suporte a extensões, política de sincronização, armazenamento de perfis e tecnologia final.
